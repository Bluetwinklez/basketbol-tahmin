"""Replay an England league-only short-turnaround goal model without changing production."""
import argparse
from datetime import date
import hashlib
from itertools import groupby
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import skellam

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import ROOT, load

LEAGUES = ("EN1", "EN2")
DEVELOPMENT = ("2023-24", "2024-25", "2025-26")
TARGETS = ("2025-26", "2026-27")
SHORT = 3  # Date difference in league archive, not hours or actual rest.
MAX_GAP = 14
RIDGE = .02
BOUND = .20
ARMS = ("opponent", "league_turnaround")


def rest_features(day, home, away, last):
    """Exclude season gaps / unknowns; both sides must have a prior league date."""
    gaps = [(day-last[t]).days if t in last else None for t in (home, away)]
    if any(g is None or g < 1 or g > MAX_GAP for g in gaps):
        return None
    h, a = [int(g <= SHORT) for g in gaps]
    return h-a, (h+a)/2


def replay(frame, league, seasons=(*DEVELOPMENT, TARGETS[-1])):
    final = frame[(frame.league == league) & (frame.status == "final")].sort_values(["date", "event_id"])
    if final.event_id.duplicated().any():
        raise ValueError("Duplicate fixture in input history")
    last, rows = {}, []
    for stamp, iterable in groupby(final.itertuples(), key=lambda g: g.date):
        batch = list(iterable)
        day = date.fromisoformat(stamp)
        targets = [g for g in batch if g.season in seasons]
        if targets:
            model = fit(frame, league, stamp, "opponent")
            if model.history.date.max() >= stamp:
                raise ValueError("Replay contains same-day or future training results")
            for g in targets:
                p = model.predict(g.home, g.away)
                if p["training_cutoff_exclusive"] != stamp:
                    raise ValueError("Unexpected Poisson history cutoff")
                rows.append(dict(event_id=f"{league}/{g.event_id}", day=stamp, season=g.season,
                                 goals=(g.home_goals, g.away_goals),
                                 rates=(p["expected_home_goals"], p["expected_away_goals"]),
                                 p=[p["probabilities"][k] for k in ("home", "draw", "away")],
                                 x=rest_features(day, g.home, g.away, last)))
        for g in batch:
            last[g.home] = last[g.away] = day
    return rows


def prior_seasons(season):
    year = int(season[:4])
    return tuple(f"{y}-{(y+1)%100:02d}" for y in (year-2, year-1))


def design(x):
    diff, average = x
    return np.array([[diff, average], [-diff, average]])


def learn(rows, target):
    prior = prior_seasons(target)
    sample = [r for r in rows if r["season"] in prior and r["x"] is not None]
    upcoming = [r for r in rows if r["season"] == target]
    counts = {s: sum(r["season"] == s for r in sample) for s in prior}
    if min(counts.values()) < 100 or not upcoming or max(r["day"] for r in sample) >= min(r["day"] for r in upcoming):
        raise ValueError("Two prior seasons with 100 eligible matches each must precede every target")
    if {r["event_id"] for r in sample} & {r["event_id"] for r in upcoming}:
        raise ValueError("Target fixture occurs in training")
    x = np.concatenate([design(r["x"]) for r in sample])
    base = np.concatenate([r["rates"] for r in sample])
    y = np.concatenate([r["goals"] for r in sample])

    def objective(beta):
        shift = x @ beta
        rate = base * np.exp(shift)
        return (np.mean(rate-y*shift) + RIDGE*(beta @ beta)/2,
                x.T @ (rate-y)/len(y) + RIDGE*beta)

    result = minimize(objective, np.zeros(2), jac=True, bounds=[(-BOUND, BOUND)]*2, method="L-BFGS-B")
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError("Turnaround goal fit failed")
    return result.x, counts


def predict(row, coef):
    if row["x"] is None or row["x"] == (0, 0):
        return row["p"]
    lh, la = np.array(row["rates"]) * np.exp(design(row["x"]) @ coef)
    return [float(skellam.sf(0, lh, la)), float(skellam.pmf(0, lh, la)), float(skellam.cdf(-1, lh, la))]


def target_rows(rows, target, coef):
    result = []
    for r in rows:
        if r["season"] != target:
            continue
        home, away = r["goals"]
        y = 0 if home > away else 2 if home < away else 1
        common = dict(event_id=r["event_id"], day=r["day"], y=y, known=r["x"] is not None,
                      active=r["x"] is not None and r["x"] != (0, 0))
        result.extend(dict(common, variant=a, p=p) for a, p in zip(ARMS, (r["p"], predict(r, coef)), strict=True))
    return result


def summarize(rows):
    result = {}
    for arm in ARMS:
        r = [v for v in rows if v["variant"] == arm]
        data = metrics([v["y"] for v in r], [v["p"] for v in r])
        confusion = np.array(data["confusion_actual_by_predicted"])
        result[arm] = dict(**data["all"], correct=int(confusion.trace()), actual_draws=int(confusion[1].sum()),
                           picked_draws=int(confusion[:, 1].sum()), correct_draws=int(confusion[1, 1]),
                           known=sum(v["known"] for v in r), active=sum(v["active"] for v in r))
    result["paired"] = paired(rows, *ARMS, replicates=2000)["changes"]
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate():
    paths = sorted(ROOT.rglob("*.json.gz")) + sorted(ROOT.glob("*.json"))
    before = {p: digest(p) for p in paths}
    frame = load()
    pool = {s: [] for s in TARGETS}
    leagues = {}
    for league in LEAGUES:
        replays = replay(frame, league)
        leagues[league] = {}
        for season in TARGETS:
            beta, counts = learn(replays, season)
            rows = target_rows(replays, season, beta)
            leagues[league][season] = dict(coefficients=beta.tolist(), prior_eligible=counts, **summarize(rows))
            pool[season].extend(rows)
    if any(digest(p) != v for p, v in before.items()):
        raise ValueError("Archive changed during evaluation")
    return dict(evidence_kind="exploratory_retrospective", script_sha256=digest(Path(__file__)),
                input_manifest_sha256=hashlib.sha256(
                    json.dumps({str(p): h for p, h in before.items()}, sort_keys=True).encode()).hexdigest(),
                leagues=leagues, seasons={season: summarize(rows) for season, rows in pool.items()},
                limits="Dates only and league fixtures only; absence of cup or international schedule may "
                       "misstate actual rest. Historical data availability unknown, not a live forecast.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(), indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
