"""Replay a fixed, league-specific draw-odds update on frozen football forecasts."""

import argparse
from collections import defaultdict
from dataclasses import replace
from hashlib import sha256
import json
from math import isclose, log
from pathlib import Path

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games

MIN_PRIORS = 12
PSEUDO = 12
LABELS = ("home", "draw", "away")


def draw_update(target, history):
    """Keep relative H/A odds fixed; learn draw odds from strictly earlier receipts."""
    eligible = [
        g for g in history
        if g is not target and g.league == target.league and g.known_at is not None
        and g.frozen_at < g.known_at < target.frozen_at
    ]
    p = target.probabilities
    n = len(eligible)
    if n < MIN_PRIORS:
        return p, n
    observed = sum(g.outcome == 1 for g in eligible)
    expected = sum(g.probabilities[1] for g in eligible)
    ratio = ((observed + PSEUDO) / (n - observed + PSEUDO)) / (
        (expected + PSEUDO) / (n - expected + PSEUDO)
    )
    norm = p[0] + ratio * p[1] + p[2]
    return (p[0] / norm, ratio * p[1] / norm, p[2] / norm), n


def pick(p):
    return max(range(3), key=p.__getitem__)


def metrics(games):
    n = len(games)
    right = [pick(g.probabilities) == g.outcome for g in games]
    return {
        "n": n, "correct": sum(right), "accuracy": sum(right) / n,
        "brier": sum(sum((p - (i == g.outcome)) ** 2 for i, p in enumerate(g.probabilities))
                     for g in games) / n,
        "log_loss": -sum(log(max(1e-15, g.probabilities[g.outcome])) for g in games) / n,
        "draw_picks": sum(pick(g.probabilities) == 1 for g in games),
        "correct_draws": sum(pick(g.probabilities) == g.outcome == 1 for g in games),
    }


def compare(rows):
    if not rows:
        return None
    original, adjusted, support = zip(*rows, strict=True)
    return {
        "reference": metrics(original), "candidate": metrics(adjusted),
        "actual_draws": sum(g.outcome == 1 for g in original),
        "active": sum(n >= MIN_PRIORS for n in support),
        "switches": sum(pick(a.probabilities) != pick(b.probabilities) for a, b in
                        zip(original, adjusted, strict=True)),
        "changed_to_correct": sum(pick(a.probabilities) != a.outcome == pick(b.probabilities)
                                  for a, b in zip(original, adjusted, strict=True)),
        "changed_to_incorrect": sum(pick(a.probabilities) == a.outcome != pick(b.probabilities)
                                    for a, b in zip(original, adjusted, strict=True)),
    }


def report(root, base):
    data = root / "data/football_ledger"
    receipts = root / "data/football_fixture_checks" / SETTLEMENT_FILE
    card = root / "docs/kanit/live_scorecard/scorecard.json"
    latest = data / "latest.json"
    files = sorted((data / "forecasts").glob("*.json"))
    games, cutoff, availability, _ = _football_games(
        [json.loads(x.read_bytes()) for x in files],
        json.loads(latest.read_bytes()), read_settlement_evidence(receipts))
    published = json.loads(card.read_bytes())["sports"]["football"]
    reference = metrics(games)
    if cutoff.isoformat() != published["cutoff_utc"] or any(
        not isclose(reference[k], published["total"]["model"][k], abs_tol=1e-12)
        for k in ("n", "accuracy", "brier", "log_loss")
    ):
        raise ValueError("published cohort does not reproduce")
    groups = defaultdict(list)
    rows = []
    for target in sorted(games, key=lambda g: g.frozen_at):
        p, n = draw_update(target, games)
        row = (target, replace(target, probabilities=p), n)
        rows.append(row)
        groups[target.league].append(row)
    split = rows[len(rows)//2][0].frozen_at
    return {
        "spec": "football-league-draw-odds-replay-v1", "base": base,
        "cutoff_utc": cutoff.isoformat(), "availability": availability,
        "minimum_priors": MIN_PRIORS, "pseudo_each": PSEUDO,
        "status": "retrospective_only_no_live_changes",
        "inputs": {p.name: sha256(p.read_bytes()).hexdigest() for p in (latest, receipts, card)},
        "pre_freeze_final_observations": sum(g.known_at is not None for g in games),
        "split_freeze_utc": split.isoformat(),
        "all": compare(rows), "active_only": compare([r for r in rows if r[2] >= MIN_PRIORS]),
        "early": compare([r for r in rows if r[0].frozen_at < split]),
        "late": compare([r for r in rows if r[0].frozen_at >= split]),
        "leagues": {k: compare(v) for k, v in sorted(groups.items())},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base", required=True, help="commit from which inputs were extracted")
    args = parser.parse_args()
    print(json.dumps(report(args.root, args.base), indent=2, sort_keys=True, allow_nan=False))
