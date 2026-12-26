"""Do goal-difference ratings improve football 1X2 when stacked on the current model? Research only.

Steps, in order: select (seasons before 2025-26), commit selection.json, then confirm once.
fit then writes the fixed coefficients of the shadow run (scripts/run_football_stack_shadow.py).
Protocol: docs/football-rating-stack.md.
"""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.experiment_metrics import losses  # noqa: E402
from bbtahmin.football_rating_stack import (  # noqa: E402
    CANDIDATES, COEFFICIENTS, LABELS, LEAGUES, MISDATED, Stack, compare, decide, picks, rating_features,
    with_log_odds, without_misdated,
)
from bbtahmin.shadow import checksum, checked  # noqa: E402
from bbtahmin.target_picks import load_policy  # noqa: E402

CALENDAR_YEAR = ("BR1",)
# Seasons are named by their first year: 2025 is 2025-26, and 2025 for BR1.
FIRST_TEST, LOCK, CONFIRM = 2015, 2024, 2025
PAIRS = {"1X": (0, 1), "X2": (1, 2), "12": (0, 2)}
STRENGTHS = (1., 10., 100., 1000.)
OUTPUT = ROOT / "docs/kanit/football_rating_stack"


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
    return without_misdated(games[games.year <= last_year])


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
    return with_log_odds(data).assign(
        y=1 - np.sign(data.home_goals.astype(int) - data.away_goals.astype(int)))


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


def fit_coefficients(data, selection, hashes):
    """One fit of the selected candidate on every cached season through 2025-26 (2025 for BR1).

    It feeds the shadow run only. No result of this fit is scored here.
    """
    name = selection["candidate"]
    strength = selection["lock_2024_25"][name]["strength"]
    games = data.sort_values(["league", "date", "event_id"])
    rows = games[["league", "event_id", "date", "home_goals", "away_goals"]].astype(str).to_numpy().tolist()
    payload = dict(
        spec="football-rating-stack-coefficients-v1", version=1, candidate=name, strength=strength,
        **Stack(data, CANDIDATES[name], strength).coefficients(),
        training=dict(
            description="Cached walk-forward base forecasts and archive finals of the ten leagues, every cached season "
                        "through 2025-26 (2025 for BR1). Misdated 2019-20 rows and forecasts of EN1, EN2 and TR1 are "
                        "excluded. Fitted once; never refitted by the shadow run.",
            games=len(data), first_date=data.date.min(), last_date=data.date.max(),
            league_games={league: int((data.league == league).sum()) for league in LEAGUES},
            games_sha256=checksum(rows), cache_sha256=hashes))
    return dict(payload, sha256=checksum(payload))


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
    parser.add_argument("step", choices=("select", "confirm", "fit"))
    parser.add_argument("--cache", type=Path, required=True, help="Folder of evaluate_target_picks.py collect")
    options = parser.parse_args()
    hashes = {league: sha256((options.cache / f"{league}.csv").read_bytes()).hexdigest() for league in LEAGUES}
    path = OUTPUT / "selection.json"
    if options.step == "fit":
        selection = json.loads(path.read_text(encoding="utf-8"))
        if COEFFICIENTS.exists():
            parser.error("The coefficients are already fixed")
        if selection["cache_sha256"] != hashes:
            parser.error("The cached forecasts changed after selection")
        save(COEFFICIENTS.name, checked(fit_coefficients(dataset(options.cache, CONFIRM), selection, hashes)))
        return
    if (OUTPUT / "evidence.json").exists():
        parser.error("The confirmation season was already used")
    if options.step == "select":
        save("selection.json", dict(choose(dataset(options.cache, CONFIRM - 1)), cache_sha256=hashes))
        return
    if not all(map(committed, (path, Path(__file__).resolve(), ROOT / "src/bbtahmin/football_rating_stack.py"))):
        parser.error("Commit selection.json, this script and its module first")
    selection = json.loads(path.read_text(encoding="utf-8"))
    if selection["cache_sha256"] != hashes:
        parser.error("The cached forecasts changed after selection")
    policy = load_policy(ROOT / "docs/kanit/target_picks/policy.json")
    save("evidence.json", dict(spec="football-rating-stack-evidence-v1", season="2025-26 (2025 for BR1)",
                               **evaluate(dataset(options.cache, CONFIRM), dataset(options.cache, CONFIRM, True),
                                          selection, policy)))


if __name__ == "__main__":
    main()
