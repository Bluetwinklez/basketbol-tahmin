"""Test an explicit draw decision threshold without changing frozen probabilities."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import ceil, isclose, log
from pathlib import Path

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games
from bbtahmin.quality import timestamp

GRID = tuple(range(0, 31))
SPLIT = timestamp("2026-12-13T00:00:00+00:00")


def pick(probabilities, tolerance):
    baseline = max(range(3), key=probabilities.__getitem__)
    if tolerance and probabilities[baseline] - probabilities[1] <= tolerance / 100:
        return 1
    return baseline


def training_rows(games, starts, split):
    eligible = []
    for game in games:
        start = starts[(game.league, game.event_id)]
        if start and game.known_at and game.frozen_at < start < game.known_at < split:
            eligible.append(game)
    return eligible


def correct(games, threshold):
    return sum(pick(g.probabilities, threshold) == g.outcome for g in games)


def select(games):
    if not games:
        raise ValueError("No verified results before the decision cutoff")
    return max(GRID, key=lambda k: (correct(games, k), -k))


def metrics(games, threshold):
    n = len(games)
    if not n:
        return None
    baseline = [pick(g.probabilities, 0) for g in games]
    candidate = [pick(g.probabilities, threshold) for g in games]
    outcomes = [g.outcome for g in games]
    return {
        "n": n, "actual_draws": outcomes.count(1),
        "reference_correct": correct(games, 0), "candidate_correct": correct(games, threshold),
        "draw_picks": candidate.count(1),
        "draw_picks_correct": sum(p == y == 1 for p, y in zip(candidate, outcomes, strict=True)),
        "wrong_to_right": sum(a != y == b for a, b, y in zip(baseline, candidate, outcomes, strict=True)),
        "right_to_wrong": sum(a == y != b for a, b, y in zip(baseline, candidate, outcomes, strict=True)),
        "brier_both": sum(sum((p - (i == g.outcome)) ** 2 for i, p in enumerate(g.probabilities))
                          for g in games) / n,
        "log_loss_both": -sum(log(max(1e-15, g.probabilities[g.outcome])) for g in games) / n,
    }


def report(root, base):
    data = root / "data/football_ledger"
    latest = data / "latest.json"
    fc = root / "data/football_fixture_checks" / SETTLEMENT_FILE
    card = root / "docs/kanit/live_scorecard/scorecard.json"
    daily = json.loads(latest.read_bytes())
    games, cutoff, availability, _ = _football_games(
        [json.loads(p.read_bytes()) for p in sorted((data / "forecasts").glob("*.json"))],
        daily, read_settlement_evidence(fc),
    )
    baseline = metrics(games, 0)
    published = json.loads(card.read_bytes())["sports"]["football"]
    reference = published["total"]["model"]
    n = baseline["n"]
    if (cutoff.isoformat() != published["cutoff_utc"] or n != reference["n"]
            or not isclose(baseline["reference_correct"] / n, reference["accuracy"], abs_tol=1e-12)
            or not isclose(baseline["brier_both"], reference["brier"], abs_tol=1e-12)
            or not isclose(baseline["log_loss_both"], reference["log_loss"], abs_tol=1e-12)):
        raise ValueError("Pinned scorecard did not reproduce")
    fixture_rows = [row["fixture"] for row in daily["forecasts"]]
    starts = {(f["league"], f["event_id"]): timestamp(f["verified_start_utc"])
              for f in fixture_rows if f.get("verified_start_utc")}
    early = training_rows(games, starts, SPLIT)
    late = [g for g in games if g.frozen_at >= SPLIT]
    threshold = select(early)
    groups = defaultdict(list)
    for game in late:
        groups[game.league].append(game)
    oracle = max(GRID, key=lambda k: (correct(games, k), -k))
    return {
        "spec": "football-draw-decision-threshold-v1", "base": base, "cutoff_utc": cutoff.isoformat(),
        "status": "retrospective_analysis_only", "availability": availability,
        "inputs": {p.name: sha256(p.read_bytes()).hexdigest() for p in (latest, fc, card)},
        "decision_cutoff_utc": SPLIT.isoformat(), "grid_percentage_points": list(GRID),
        "training_grid": {k: correct(early, k) for k in GRID},
        "selected_tolerance_pp": threshold,
        "training": metrics(early, threshold), "evaluation": metrics(late, threshold),
        "evaluation_by_league": {k: metrics(v, threshold) for k, v in sorted(groups.items())},
        "non_evaluation_games": n - len(late),
        "retrospective_full_baseline": baseline,
        "hindsight_grid_ceiling_not_a_forecast": {
            "tolerance_pp": oracle, "correct": correct(games, oracle), "n": n,
            "target_70_percent_correct": ceil(7 * n / 10),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    print(json.dumps(report(args.root, args.base), indent=2, sort_keys=True, allow_nan=False))
