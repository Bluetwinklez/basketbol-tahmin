"""Chronological 1X2 comparison with empirical goals-for/against shapes."""
import argparse
from collections import defaultdict, deque
from itertools import groupby
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import ROOT, load

LEAGUES = ("EN1", "EN2")
SEASONS = ("2023-24", "2024-25", "2025-26", "2026-27")
LABELS = ("home", "draw", "away")
ARMS = ("reference", "goal_shape")
WINDOW, MIN_MATCHES, PRIOR_STRENGTH, SUPPORT = 16, 6, 12, 31


def profile(history, prior):
    return (np.bincount(list(history), minlength=SUPPORT) + PRIOR_STRENGTH * prior) / (
        len(history) + PRIOR_STRENGTH
    )


def match_shape(home, away, home_prior, away_prior):
    """Each marginal averages the team's attack and the opponent's defense."""
    if min(len(home), len(away)) < MIN_MATCHES:
        return None
    hs, hc = zip(*home, strict=True)
    aws, awc = zip(*away, strict=True)
    h = (profile(hs, home_prior) + profile(awc, home_prior)) / 2
    a = (profile(aws, away_prior) + profile(hc, away_prior)) / 2
    joint = np.outer(h, a)
    return np.array([np.tril(joint, -1).sum(), np.trace(joint), np.triu(joint, 1).sum()])


def validate_archive(scores):
    if scores.isna().any().any() or not (
        (scores >= 0) & (scores < SUPPORT) & (scores % 1 == 0)
    ).all().all():
        raise ValueError("Invalid regulation goals")


def replay(frame, league):
    archive = frame[(frame.league == league) & (frame.status == "final")].sort_values(
        ["date", "event_id"]
    )
    validate_archive(archive[["home_goals", "away_goals"]])
    if archive.event_id.duplicated().any():
        raise ValueError("Duplicate fixture")
    hist = defaultdict(lambda: deque(maxlen=WINDOW))
    counts = {side: np.ones(SUPPORT) / SUPPORT for side in ("home", "away")}
    rows = []
    for day, batch in groupby(archive.itertuples(index=False), key=lambda r: r.date):
        games = list(batch)
        mode = None
        for row in games:
            if row.season not in SEASONS:
                continue
            if mode is None:
                mode = fit(frame, league, day, "opponent")
                if mode.history.date.max() >= day:
                    raise ValueError("Forecast uses same-day or future data")
            value = mode.predict(row.home, row.away)
            if value["training_cutoff_exclusive"] != day:
                raise ValueError("Unexpected baseline cutoff")
            p = np.array([value["probabilities"][k] for k in LABELS])
            h, a = (hist[(row.season, t)] for t in (row.home, row.away))
            q = match_shape(h, a, *(v / v.sum() for v in counts.values()))
            y = 0 if row.home_goals > row.away_goals else 2 if row.home_goals < row.away_goals else 1
            rows.append(dict(event_id=row.event_id, day=day, season=row.season, y=y, p=p, q=q))
        # Commit results only after every prediction for this day was constructed.
        for row in games:
            h, a = int(row.home_goals), int(row.away_goals)
            hist[(row.season, row.home)].append((h, a))
            hist[(row.season, row.away)].append((a, h))
            counts["home"][h] += 1
            counts["away"][a] += 1
    return rows


def fit_weight(rows, target):
    i = SEASONS.index(target)
    prior = SEASONS[i - 2:i]
    if i < 2:
        raise ValueError("Need two prior seasons")
    before = [r for r in rows if r["season"] in prior and r["q"] is not None]
    after = [r for r in rows if r["season"] == target]
    if (not before or not after or not all(any(r["season"] == s for r in before) for s in prior)
            or max(r["day"] for r in before) >= min(r["day"] for r in after)
            or {r["event_id"] for r in before} & {r["event_id"] for r in after}):
        raise ValueError("Training and holdout must be disjoint and ordered")
    p, q = (np.array([r[k][r["y"]] for r in before]) for k in ("p", "q"))

    def loss(weight):
        return -np.log(np.maximum((1 - weight) * p + weight * q, 1e-15)).mean()

    fit_result = minimize_scalar(loss, bounds=(0., 1.), method="bounded")
    if not fit_result.success:
        raise ValueError("Prior weight fit failed")
    return min((0., 1., float(fit_result.x)), key=loss), len(before)


def predict(row, weight):
    if row["q"] is None:
        return row["p"]
    return (1 - weight) * row["p"] + weight * row["q"]


def summary(rows):
    pairs = []
    result = {}
    for variant in ARMS:
        arm = [r for r in rows if r["variant"] == variant]
        out = metrics([r["y"] for r in arm], [r["p"] for r in arm])
        conf = np.array(out["confusion_actual_by_predicted"])
        result[variant] = dict(out["all"], correct=int(conf.trace()), confusion=conf.tolist())
        pairs.append({r["event_id"]: r for r in arm})
    result["paired"] = paired(rows, *ARMS, replicates=2000)["changes"]
    ref, chal = pairs
    flips = {}
    for y, label in enumerate(LABELS):
        values = [(r["p"].argmax() == y, chal[k]["p"].argmax() == y)
                  for k, r in ref.items() if r["y"] == y]
        flips[label] = dict(actual=len(values),
                            wrong_to_right=int(sum(not a and b for a, b in values)),
                            right_to_wrong=int(sum(a and not b for a, b in values)))
    result["outcome_flips"] = flips
    result["shape_available"] = sum(r["active"] for r in ref.values())
    return result


def evaluate():
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    paths = sorted(p for p in ROOT.rglob("*.json*") if p.is_file())
    hashes = {str(p): digest(p) for p in paths}
    frame = load()
    pools = {s: [] for s in SEASONS[2:]}
    diagnostic_pools = {s: [] for s in pools}
    leagues = {}
    for league in LEAGUES:
        rows = replay(frame, league)
        leagues[league] = {}
        for season in pools:
            weight, nfit = fit_weight(rows, season)
            def arm_rows(mixture):
                return [
                    dict(event_id=r["event_id"], day=r["day"], y=r["y"], p=p,
                         variant=arm, active=r["q"] is not None)
                    for r in rows if r["season"] == season
                    for arm, p in zip(ARMS, (r["p"], predict(r, mixture)), strict=True)
                ]

            arms = arm_rows(weight)
            diagnostic = arm_rows(1.)
            leagues[league][season] = dict(
                weight=weight, prior_games=nfit, **summary(arms),
                raw_shape_diagnostic=summary(diagnostic),
            )
            pools[season].extend(arms)
            diagnostic_pools[season].extend(diagnostic)
    if any(digest(Path(p)) != d for p, d in hashes.items()):
        raise ValueError("Inputs changed during evaluation")
    return dict(
        evidence_kind="exploratory_retrospective",
        script_sha256=digest(Path(__file__)),
        input_manifest_sha256=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
        leagues=leagues, seasons={season: summary(arms) for season, arms in pools.items()},
        raw_shape_diagnostic={season: summary(arms) for season, arms in diagnostic_pools.items()},
        production_default_changed=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(), indent=2, allow_nan=False) + "\n", encoding="utf-8")
