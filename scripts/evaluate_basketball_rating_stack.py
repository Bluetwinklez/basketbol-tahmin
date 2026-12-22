"""Do margin ratings or recalibration improve basketball winner forecasts when stacked on the current model?

Research only. Steps, in order: select (seasons before 2025-26), commit selection.json, then confirm once.
Protocol: docs/basketball-rating-stack.md.
"""
import argparse
import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, log_expit, logit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.experiment_metrics import losses  # noqa: E402
from bbtahmin.target_picks import TOLERANCE, wilson  # noqa: E402
from scripts.evaluate_football_rating_stack import committed  # noqa: E402

LEAGUES = ("E", "NBA", "KBL", "TR_BSL", "ABA", "UKR", "JP_B1", "JP_B2", "ARG_LNB")
# Leagues whose evening games fall on the next UTC day. The others keep the UTC date of the archive.
LOCAL_TIME = {"NBA": "America/New_York", "ARG_LNB": "America/Argentina/Buenos_Aires"}
# Fixed before any result. Every candidate also has league intercepts.
CONTEXT = ("rest_home", "rest_away", "b2b_home", "b2b_away", "games7_home", "games7_away", "stage")
CANDIDATES = {
    "recalibration": ("log_odds",),
    "margin": ("log_odds", "margin"),
    "margin_home": ("log_odds", "margin", "home_edge"),
    "margin_home_context": ("log_odds", "margin", "home_edge", *CONTEXT),
}
# Round defaults, not tuned. CROSS is the pi-rating share of the other venue (Constantinou and Fenton, 2013).
MARGIN_CAP, LEARN, CROSS, CARRY = 20., .1, .7, .75
HOME_START, HOME_LEARN = 3., .01
REST_CAP, SEASON_DAYS = 7, 240
# Seasons are named by their first year: 2025 is 2025-26. 2017 is the first with an earlier cached NBA season.
FIRST_TEST, LOCK, CONFIRM = 2017, 2024, 2025
STRENGTHS = (1., 10., 100., 1000.)
NAMES = ("correct", "log_loss", "brier")
OUTPUT = ROOT / "docs/kanit/basketball_rating_stack"


class MarginRatings:
    """Home and away points rating per team, moved by the error of the expected capped margin."""

    def __init__(self):
        self.rating, self.home, self.season = defaultdict(lambda: [0., 0.]), HOME_START, None

    def start(self, season):
        """Pull every rating towards the league average once per new season."""
        if self.season not in (None, season):
            for parts in self.rating.values():
                parts[:] = [CARRY * part for part in parts]
        self.season = season

    def margin(self, home, away, neutral=False):
        """Expected margin before the league home advantage."""
        h, a = self.rating[home], self.rating[away]
        return (sum(h) - sum(a)) / 2 if neutral else h[0] - a[1]

    def home_edge(self, home, neutral=False):
        """How much better the home team is at home than away, relative to the league."""
        return 0. if neutral else self.rating[home][0] - self.rating[home][1]

    def learn(self, home, away, margin, neutral=False):
        margin = float(np.clip(margin, -MARGIN_CAP, MARGIN_CAP))
        step = LEARN * (margin - self.margin(home, away, neutral) - (0. if neutral else self.home))
        cross = step if neutral else CROSS * step
        for team, sign, main in ((home, 1, 0), (away, -1, 1)):
            self.rating[team][main] += sign * step
            self.rating[team][1 - main] += sign * cross
        if not neutral:
            self.home += HOME_LEARN * (margin - self.home)


def rating_features(games):
    """Pregame features of one league. All games of a date are read before any of them is learned."""
    ratings, played, opening, rows = MarginRatings(), defaultdict(list), {}, []
    for day, group in games.sort_values(["day", "event_id"]).groupby("day"):
        today, now = list(group.itertuples()), pd.Timestamp(day)
        for game in today:
            ratings.start(game.season)
            first = opening.setdefault(game.season, now)
            row = dict(event_id=game.event_id, margin=ratings.margin(game.home, game.away, game.neutral),
                       home_edge=ratings.home_edge(game.home, game.neutral),
                       stage=min(1., (now - first).days / SEASON_DAYS))
            for side in ("home", "away"):
                gaps = [(now - past).days for past in played[getattr(game, side)][-8:]]
                rest = min([REST_CAP, *gaps])
                row.update({f"rest_{side}": rest, f"b2b_{side}": float(rest <= 1),
                            f"games7_{side}": sum(gap <= 7 for gap in gaps)})
            rows.append(row)
        for game in today:
            ratings.learn(game.home, game.away, game.home_points - game.away_points, game.neutral)
            played[game.home].append(now)
            played[game.away].append(now)
    return pd.DataFrame(rows)


def archive(league, last_year):
    """Finished games of one league up to the season that starts in last_year."""
    if league in ("E", "NBA"):
        games = pd.read_parquet(ROOT / "data/maclar.parquet")
        games = games[games.lig == league]
    else:
        from bbtahmin import asia_model, regional_model
        games = (regional_model if league in regional_model.CODES else asia_model).load(league)
    games = games[games.ev_skor.notna() & games.dep_skor.notna()]
    games = games[games.sezon.str[:4].astype(int) <= last_year]
    return pd.DataFrame(dict(
        event_id=games.mac_id, season=games.sezon, home=games.ev, away=games.dep,
        day=games.tarih_utc.dt.tz_convert(LOCAL_TIME.get(league, "UTC")).dt.strftime("%Y-%m-%d"),
        neutral=games.tarafsiz_saha.eq(True).fillna(False).astype(bool),
        home_points=games.ev_skor.astype(int), away_points=games.dep_skor.astype(int)))


def dataset(cache, last_year):
    """Cached walk-forward forecasts up to last_year with pregame features and results."""
    parts = []
    for league in LEAGUES:
        frame = pd.read_csv(cache / f"{league}.csv", dtype={"season": str, "event_id": str},
                            usecols=["season", "event_id", "market", "pick", "probability"])
        frame = frame[(frame.market == "winner") & (frame.season.str[:4].astype(int) <= last_year)]
        base = pd.DataFrame(dict(event_id=frame.event_id, season=frame.season,
                                 base=np.where(frame["pick"] == "home", frame.probability, 1 - frame.probability)))
        known = archive(league, last_year)
        merged = base.merge(known, on=["event_id", "season"], validate="1:1").merge(
            rating_features(known), on="event_id", validate="1:1")
        if len(merged) != len(base):
            raise ValueError(f"{league}: cached games missing from the archive")
        parts.append(merged.assign(league=league))
    data = pd.concat(parts, ignore_index=True)
    return data.assign(year=data.season.str[:4].astype(int), log_odds=logit(data.base),
                       y=(data.home_points > data.away_points).astype(int))


class Stack:
    """Logistic regression on top of the base log-odds. The ridge penalty pulls towards the base forecast."""

    def __init__(self, train, columns, strength):
        self.columns = list(columns)
        values = train[self.columns].to_numpy(float)
        self.mean, self.scale = values.mean(axis=0), np.maximum(values.std(axis=0), 1e-9)
        x, offset, y = self.design(train), train.log_odds.to_numpy(), train.y.to_numpy()

        def objective(w):
            z = offset + x @ w
            value = -(y * log_expit(z) + (1 - y) * log_expit(-z)).sum() + strength / 2 * (w**2).sum()
            return value / len(x), (x.T @ (expit(z) - y) + strength * w) / len(x)
        result = minimize(objective, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B",
                          options=dict(maxiter=2000, ftol=1e-13, gtol=1e-8))
        if not result.success:
            raise RuntimeError(result.message)
        self.weights = result.x

    def design(self, frame):
        leagues = (frame.league.to_numpy()[:, None] == np.array(LEAGUES)).astype(float)
        return np.hstack([(frame[self.columns].to_numpy(float) - self.mean) / self.scale, leagues])

    def predict(self, frame):
        """Home win probability."""
        return expit(frame.log_odds.to_numpy() + self.design(frame) @ self.weights)


def forward(data, columns, strength, years):
    """Predict each season from earlier seasons, using only games before its first date."""
    index, output = [], []
    for year in years:
        test = data[data.year == year]
        train = data[(data.year < year) & (data.day < test.day.min())]
        index.extend(test.index)
        output.append(Stack(train, columns, strength).predict(test))
    return data.loc[index], np.concatenate(output)


def measures(y, p):
    """Per-game correct pick, log loss and Brier (sum over both classes, as elsewhere in the repository)."""
    return losses(y, np.column_stack([1 - np.asarray(p), p]))


def choose(data):
    """Penalty from seasons before 2024-25, then the candidate from 2024-25."""
    if (data.year >= CONFIRM).any():
        raise ValueError("Confirmation season in selection data")
    tried, locked = {}, {}
    for name, columns in CANDIDATES.items():
        tried[name] = {}
        for strength in STRENGTHS:
            rows, p = forward(data, columns, strength, range(FIRST_TEST, LOCK))
            tried[name][strength] = float(measures(rows.y, p)[:, 1].mean())
        strength = min(tried[name], key=tried[name].get)
        rows, p = forward(data, columns, strength, [LOCK])
        scores = measures(rows.y, p)
        locked[name] = dict(strength=strength, log_loss=float(scores[:, 1].mean()), correct=int(scores[:, 0].sum()))
    tuning, lock = (measures(rows.y, rows.base) for rows in
                    (data[data.year.between(FIRST_TEST, LOCK - 1)], data[data.year == LOCK]))
    return dict(spec="basketball-rating-stack-selection-v1",
                candidate=min(locked, key=lambda name: locked[name]["log_loss"]),
                games=len(data), tuning_games=len(tuning), lock_games=len(lock),
                base=dict(tuning_log_loss=float(tuning[:, 1].mean()), lock_log_loss=float(lock[:, 1].mean()),
                          lock_correct=int(lock[:, 0].sum())),
                tuning_log_loss={name: {f"{s:g}": v for s, v in row.items()} for name, row in tried.items()},
                lock_2024_25=locked)


def interval(delta, days, replicates=4000, seed=20261222):
    """Mean paired difference with a 95% bootstrap interval that resamples match dates."""
    _, codes = np.unique(np.asarray(days), return_inverse=True)
    counts = np.bincount(codes)
    sums = np.column_stack([np.bincount(codes, weights=column) for column in delta.T])
    draws = np.random.default_rng(seed).integers(0, len(counts), (replicates, len(counts)))
    samples = np.array([sums[draw].sum(axis=0) / counts[draw].sum() for draw in draws])
    low, high = np.quantile(samples, [.025, .975], axis=0)
    return {name: dict(delta=float(delta[:, j].mean()), ci95=[float(low[j]), float(high[j])])
            for j, name in enumerate(NAMES)}


def confident(p, correct, minimum=.75):
    """Picks whose probability is at least 75%, and how many were right."""
    chosen = np.maximum(p, 1 - p) >= minimum - TOLERANCE
    n, hits = int(chosen.sum()), int(correct[chosen].sum())
    return dict(n=n, hits=hits, hit_rate=hits / n if n else None, ci95=wilson(hits / n, n) if n else None)


def compare(rows, p):
    """Stack against base on identical games."""
    arms = dict(base=rows.base.to_numpy(), stack=np.asarray(p))
    scores = {name: measures(rows.y, arm) for name, arm in arms.items()}
    return dict(games=len(rows), dates=int(rows.day.nunique()),
                arms={name: dict(correct=int(s[:, 0].sum()), log_loss=float(s[:, 1].mean()),
                                 brier=float(s[:, 2].mean()), picks_at_least_75=confident(arms[name], s[:, 0]))
                      for name, s in scores.items()},
                stack_minus_base=interval(scores["stack"] - scores["base"], rows.day))


def decide(pooled):
    below = pooled["stack_minus_base"]["log_loss"]["ci95"][1] < 0
    correct = pooled["arms"]["stack"]["correct"] >= pooled["arms"]["base"]["correct"]
    return dict(log_loss_interval_below_zero=below, no_loss_in_correct_picks=correct, passed=below and correct)


def evaluate(data, selection):
    """The locked candidate decides on all leagues pooled. Everything else is descriptive."""
    def run(name):
        return forward(data, CANDIDATES[name], selection["lock_2024_25"][name]["strength"], [CONFIRM])

    def part(rows, p, mask):
        return compare(rows[mask], p[mask])
    chosen = selection["candidate"]
    rows, p = run(chosen)
    code = rows.league.to_numpy()
    pooled = compare(rows, p)
    others = {name: run(name) for name in CANDIDATES if name != chosen}
    return dict(candidate=chosen, pooled=pooled, decision=decide(pooled),
                leagues={league: part(rows, p, code == league) for league in LEAGUES if (code == league).any()},
                descriptive_only=dict(
                    without_nba=part(rows, p, code != "NBA"),
                    other_candidates={name: compare(*result) for name, result in others.items()},
                    other_candidates_without_nba={name: part(*result, code != "NBA") for name, result in others.items()}))


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("select", "confirm"))
    parser.add_argument("--cache", type=Path, required=True, help="Folder of evaluate_target_picks.py collect")
    options = parser.parse_args()
    hashes = {league: sha256((options.cache / f"{league}.csv").read_bytes()).hexdigest() for league in LEAGUES}
    path = OUTPUT / "selection.json"
    if (OUTPUT / "evidence.json").exists():
        parser.error("The confirmation season was already used")
    if options.step == "select":
        if not committed(Path(__file__).resolve()):
            parser.error("Commit this script first")
        save("selection.json", dict(choose(dataset(options.cache, CONFIRM - 1)), cache_sha256=hashes))
        return
    if not all(map(committed, (path, Path(__file__).resolve()))):
        parser.error("Commit selection.json and this script first")
    selection = json.loads(path.read_text(encoding="utf-8"))
    if selection["cache_sha256"] != hashes:
        parser.error("The cached forecasts changed after selection")
    save("evidence.json", dict(spec="basketball-rating-stack-evidence-v1", season="2025-26",
                               **evaluate(dataset(options.cache, CONFIRM), selection)))


if __name__ == "__main__":
    main()
