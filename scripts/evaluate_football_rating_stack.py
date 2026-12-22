"""Do goal-difference ratings improve football 1X2 when stacked on the current model? Research only.

Steps, in order: select (seasons before 2025-26), commit selection.json, then confirm once.
Protocol: docs/football-rating-stack.md.
"""
import argparse
import json
import subprocess
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.experiment_metrics import losses  # noqa: E402
from bbtahmin.target_picks import choose_pick, hit, load_policy, wilson  # noqa: E402

LEAGUES = ("EN1", "EN2", "ES1", "IT1", "DE1", "FR1", "NL1", "PT1", "TR1", "BR1")
CALENDAR_YEAR = ("BR1",)
# Seasons are named by their first year: 2025 is 2025-26, and 2025 for BR1.
FIRST_TEST, LOCK, CONFIRM = 2015, 2024, 2025
LABELS = ("home", "draw", "away")
PAIRS = {"1X": (0, 1), "X2": (1, 2), "12": (0, 2)}
# Fixed before any result. Every candidate also has league intercepts.
CANDIDATES = {
    "recalibration": ("log_home", "log_away"),
    "pi": ("log_home", "log_away", "pi"),
    "pi_elo": ("log_home", "log_away", "pi", "elo"),
    "pi_elo_context": ("log_home", "log_away", "pi", "elo", "rest_home", "rest_away", "stage"),
}
STRENGTHS = (1., 10., 100., 1000.)
PI_LEARN, PI_CROSS, PI_BASE, PI_SCALE = .035, .7, 10., 3.  # Constantinou and Fenton (2013)
ELO_K, ELO_GOALS, ELO_SCALE = 10., 1., 400.  # goal-based Elo of Hvattum and Arntzen (2010)
REST_CAP = 14
# The archive files July 2020 games of these leagues under July 2019, so later results are visible
# to the base model during that season. The misfiled rows and the season's base forecasts are dropped.
MISDATED = ("EN1", "EN2", "TR1")
OUTPUT = ROOT / "docs/kanit/football_rating_stack"


class PiRatings:
    """Home and away rating per team, moved by a damped goal-difference error."""

    def __init__(self):
        self.rating = defaultdict(lambda: [0., 0.])

    @staticmethod
    def goals(rating):
        return float(np.sign(rating) * (PI_BASE ** (abs(rating) / PI_SCALE) - 1))

    def value(self, home, away):
        """Expected goal difference."""
        return self.goals(self.rating[home][0]) - self.goals(self.rating[away][1])

    def learn(self, home, away, home_goals, away_goals):
        error = home_goals - away_goals - self.value(home, away)
        step = PI_LEARN * float(np.sign(error)) * PI_SCALE * np.log10(1 + abs(error))
        self.rating[home][0] += step
        self.rating[home][1] += PI_CROSS * step
        self.rating[away][1] -= step
        self.rating[away][0] -= PI_CROSS * step


class GoalElo:
    def __init__(self):
        self.rating = defaultdict(float)

    def value(self, home, away):
        return (self.rating[home] - self.rating[away]) / ELO_SCALE

    def learn(self, home, away, home_goals, away_goals):
        margin = home_goals - away_goals
        expected = 1 / (1 + 10 ** -self.value(home, away))
        step = ELO_K * (1 + abs(margin)) ** ELO_GOALS * ((np.sign(margin) + 1) / 2 - expected)
        self.rating[home] += step
        self.rating[away] -= step


def rating_features(games, monthly=False):
    """Pregame features of one league. All games of a date are read before any of them is learned.

    A team plays at most once a day, so the order inside a date does not matter.
    monthly delays rating updates to the start of the month, the cut-off of the cached base model.
    """
    pi, elo = PiRatings(), GoalElo()
    last, played, waiting, rows = {}, defaultdict(int), [], []
    for day, group in games.sort_values(["date", "event_id"]).groupby("date"):
        cutoff = day[:7] + "-01" if monthly else day
        while waiting and waiting[0][0] < cutoff:
            for game in waiting.pop(0)[1]:
                for rating in (pi, elo):
                    rating.learn(game.home, game.away, int(game.home_goals), int(game.away_goals))
        today = list(group.itertuples())
        for game in today:
            rest = [min(REST_CAP, (pd.Timestamp(day) - pd.Timestamp(last[team])).days) if team in last else REST_CAP
                    for team in (game.home, game.away)]
            count = played[game.season, game.home] + played[game.season, game.away]
            rows.append(dict(event_id=game.event_id, pi=pi.value(game.home, game.away),
                             elo=elo.value(game.home, game.away), rest_home=rest[0], rest_away=rest[1],
                             stage=min(1., count / 2 / 38)))
        for game in today:
            for team in (game.home, game.away):
                last[team] = day
                played[game.season, team] += 1
        waiting.append((day, today))
    return pd.DataFrame(rows)


def model_vector(one, double):
    """Full 1X2 vector from the cached favourite and the two most likely classes.

    Copied from scripts/evaluate_football_market_blend.py (branch of the odds blend study).
    """
    (pick, first), (pair, both) = one, double
    top, classes = LABELS.index(pick), PAIRS[pair]
    if top not in classes:
        raise ValueError("Favourite outside the double chance pick")
    p = [1 - both] * 3
    p[top] = first
    p[classes[0] if classes[1] == top else classes[1]] = both - first
    if min(p) < 0 or abs(sum(p) - 1) > 1e-9:
        raise ValueError("Invalid cached probabilities")
    return p


def archive(last_year):
    from bbtahmin.football.data import load
    games = load()
    games = games[(games.status == "final") & games.league.isin(LEAGUES)]
    games = games.assign(year=games.season.str[:4].astype(int))
    misdated = games.league.isin(MISDATED) & (games.season == "2019-20") & (games.date < "2019-08-01")
    return games[(games.year <= last_year) & ~misdated]


def dataset(cache, last_year, monthly=False):
    """Cached walk-forward forecasts up to last_year with pregame features and results."""
    games = archive(last_year)
    parts = []
    for league in LEAGUES:
        frame = pd.read_csv(cache / f"{league}.csv", dtype={"season": str, "event_id": str},
                            usecols=["season", "event_id", "market", "pick", "probability"])
        frame = frame[(frame.season.str[:4].astype(int) <= last_year)
                      & ~((frame.season == "2019-20") & (league in MISDATED))]
        one, double = (frame[frame.market == name].set_index("event_id") for name in ("1x2", "double_chance"))
        double = double.loc[one.index]
        base = pd.DataFrame(dict(event_id=one.index, base=[
            model_vector(a, b) for a, b in zip(zip(one.pick, one.probability), zip(double.pick, double.probability))]))
        known = games[games.league == league]
        merged = base.merge(known, on="event_id", validate="1:1").merge(
            rating_features(known, monthly), on="event_id", validate="1:1")
        if len(merged) != len(base):
            raise ValueError(f"{league}: cached games missing from the archive")
        parts.append(merged)
    data = pd.concat(parts, ignore_index=True)
    p = np.array(data.base.tolist())
    return data.assign(y=1 - np.sign(data.home_goals.astype(int) - data.away_goals.astype(int)),
                       log_home=np.log(p[:, 0] / p[:, 1]), log_away=np.log(p[:, 2] / p[:, 1]))


def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


class Stack:
    """Multinomial logistic regression whose ridge penalty pulls towards the base forecast.

    Logits are the base log-probabilities plus a linear term, so a very strong penalty returns the base.
    """

    def __init__(self, train, columns, strength):
        self.columns = list(columns)
        values = train[self.columns].to_numpy(float)
        self.mean, self.scale = values.mean(axis=0), np.maximum(values.std(axis=0), 1e-9)
        x, offset, target = self.design(train), self.offset(train), np.eye(3)[train.y.to_numpy(int)]

        def objective(flat):
            w = flat.reshape(-1, 3)
            p = softmax(offset + x @ w)
            value = -np.log(np.clip((p * target).sum(axis=1), 1e-300, 1)).sum() + strength / 2 * (w**2).sum()
            return value / len(x), (x.T @ (p - target) + strength * w).ravel() / len(x)
        result = minimize(objective, np.zeros(x.shape[1] * 3), jac=True, method="L-BFGS-B",
                          options=dict(maxiter=2000, ftol=1e-13, gtol=1e-8))
        if not result.success:
            raise RuntimeError(result.message)
        self.weights = result.x.reshape(-1, 3)

    @staticmethod
    def offset(frame):
        return np.log(np.array(frame.base.tolist()))

    def design(self, frame):
        leagues = (frame.league.to_numpy()[:, None] == np.array(LEAGUES)).astype(float)
        return np.hstack([(frame[self.columns].to_numpy(float) - self.mean) / self.scale, leagues])

    def predict(self, frame):
        return softmax(self.offset(frame) + self.design(frame) @ self.weights)


def forward(data, columns, strength, years):
    """Predict each season from earlier seasons whose games all precede it. Returns row labels and forecasts.

    BR1 seasons overlap the others, so each calendar gets its own fit.
    """
    index, output = [], []
    for year in years:
        for calendar in (True, False):
            test = data[(data.year == year) & (data.league.isin(CALENDAR_YEAR) == calendar)]
            if test.empty:
                continue
            train = data[(data.year < year) & (data.date < test.date.min())]
            index.extend(test.index)
            output.append(Stack(train, columns, strength).predict(test))
    return index, np.concatenate(output)


def forward_loss(data, columns, strength, years):
    index, p = forward(data, columns, strength, years)
    return float(losses(data.loc[index].y, p)[:, 1].mean())


def choose(data):
    """Penalty from seasons before 2024-25, then the candidate from 2024-25."""
    if (data.year >= CONFIRM).any():
        raise ValueError("Confirmation season in selection data")
    tried, locked = {}, {}
    for name, columns in CANDIDATES.items():
        tried[name] = {s: forward_loss(data, columns, s, range(FIRST_TEST, LOCK)) for s in STRENGTHS}
        strength = min(tried[name], key=tried[name].get)
        index, p = forward(data, columns, strength, [LOCK])
        locked[name] = dict(strength=strength, log_loss=float(losses(data.loc[index].y, p)[:, 1].mean()),
                            correct=int(losses(data.loc[index].y, p)[:, 0].sum()))
    base_rows = {name: data[data.year.isin(years)] for name, years in
                 (("tuning", range(FIRST_TEST, LOCK)), ("lock", [LOCK]))}
    base = {name: losses(rows.y, rows.base.tolist()) for name, rows in base_rows.items()}
    return dict(spec="football-rating-stack-selection-v1", candidate=min(locked, key=lambda k: locked[k]["log_loss"]),
                games=len(data), tuning_games=len(base["tuning"]), lock_games=len(base["lock"]),
                base=dict(tuning_log_loss=float(base["tuning"][:, 1].mean()),
                          lock_log_loss=float(base["lock"][:, 1].mean()), lock_correct=int(base["lock"][:, 0].sum())),
                tuning_log_loss={name: {f"{s:g}": v for s, v in row.items()} for name, row in tried.items()},
                lock_2024_25=locked)


NAMES = ("correct_1x2", "double_chance", "brier", "log_loss")


def measures(y, p):
    """Per-game correct 1X2, double chance, Brier and log loss."""
    y, p = np.asarray(y), np.asarray(p)
    base = losses(y, p)
    # The class left out by the two most likely ones; ties follow the class order of the pick list.
    double = [y[i] != min(range(3), key=lambda c: (p[i][c], -c)) for i in range(len(y))]
    return np.column_stack([base[:, 0], np.array(double, dtype=float), base[:, 2], base[:, 1]])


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


def compare(frame, base, stack):
    arms = dict(base=base, stack=stack)
    scores = {name: measures(frame.y, p) for name, p in arms.items()}
    return dict(games=len(frame), draws=int((frame.y == 1).sum()),
                arms={name: dict(correct=int(s[:, 0].sum()), double_chance_correct=int(s[:, 1].sum()),
                                 brier=float(s[:, 2].mean()), log_loss=float(s[:, 3].mean()),
                                 draws_predicted=int((arms[name].argmax(axis=1) == 1).sum()))
                      for name, s in scores.items()},
                stack_minus_base=interval(scores["stack"] - scores["base"], frame.date))


def picks(frame, p, policy):
    """Published 1X2 and double chance rules (at least 75%) applied to the given probabilities."""
    found = []
    for game, row in zip(frame.itertuples(), p):
        chosen = choose_pick(policy, "football", dict(league=game.league),
                             dict(model="football-opponent-v1", probabilities=dict(zip(LABELS, map(float, row)))))
        if chosen:
            found.append((chosen["market"], bool(hit(chosen["market"], chosen["pick"],
                                                     int(game.home_goals), int(game.away_goals)))))

    def row(hits):
        n = len(hits)
        return dict(n=n, hits=sum(hits), hit_rate=sum(hits) / n if n else None, ci95=wilson(sum(hits) / n, n) if n else None)
    return dict(all=row([h for _, h in found]), **{m: row([h for market, h in found if market == m])
                                                  for m in ("1x2", "double_chance")})


def decide(pooled):
    change = pooled["stack_minus_base"]["log_loss"]
    correct = pooled["arms"]["stack"]["correct"] >= pooled["arms"]["base"]["correct"]
    return dict(log_loss_interval_below_zero=change["ci95"][1] < 0, no_loss_in_correct_picks=correct,
                passed=change["ci95"][1] < 0 and correct)


def evaluate(data, monthly, selection, policy):
    """The locked candidate decides. The other candidates and monthly ratings are descriptive."""
    def run(name, source):
        index, p = forward(source, CANDIDATES[name], selection["lock_2024_25"][name]["strength"], [CONFIRM])
        frame = source.loc[index]
        return frame, np.array(frame.base.tolist()), p
    chosen = selection["candidate"]
    frame, base, stack = run(chosen, data)
    pooled = compare(frame, base, stack)
    masks = {league: (frame.league == league).to_numpy() for league in LEAGUES if (frame.league == league).any()}
    return dict(candidate=chosen, pooled=pooled, decision=decide(pooled),
                leagues={league: compare(frame[m], base[m], stack[m]) for league, m in masks.items()},
                picks_at_least_75=dict(base=picks(frame, base, policy), stack=picks(frame, stack, policy)),
                descriptive_only=dict(
                    other_candidates={name: compare(*run(name, data)) for name in CANDIDATES if name != chosen},
                    chosen_with_monthly_ratings=compare(*run(chosen, monthly))))


def committed(path):
    """True when the file is tracked and equal to the last commit."""
    def git(*command):
        return subprocess.run(["git", "-C", str(path.parent), *command], capture_output=True).returncode == 0
    return git("ls-files", "--error-unmatch", path.name) and git("diff", "--quiet", "HEAD", "--", path.name)


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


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
        save("selection.json", dict(choose(dataset(options.cache, CONFIRM - 1)), cache_sha256=hashes))
        return
    if not committed(path) or not committed(Path(__file__).resolve()):
        parser.error("Commit selection.json and this script first")
    selection = json.loads(path.read_text(encoding="utf-8"))
    if selection["cache_sha256"] != hashes:
        parser.error("The cached forecasts changed after selection")
    policy = load_policy(ROOT / "docs/kanit/target_picks/policy.json")
    save("evidence.json", dict(spec="football-rating-stack-evidence-v1", season="2025-26 (2025 for BR1)",
                               **evaluate(dataset(options.cache, CONFIRM), dataset(options.cache, CONFIRM, True),
                                          selection, policy)))


if __name__ == "__main__":
    main()
