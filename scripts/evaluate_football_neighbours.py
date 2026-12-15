"""Read-only 1X2 replay with strictly earlier, similarly balanced fixtures."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games


CLASSES = ('home', 'draw', 'away')
MIN_PRIORS = 30
NEIGHBOURS = 40
MODEL_PRIOR = 40
MAX_DISTANCE = 0.15


def canonical(g):
    """Use favourite/draw/underdog order; retain draw probability and win gap."""
    p = np.asarray(g.probabilities, dtype=float)
    reverse = p[2] > p[0]
    return (p[::-1] if reverse else p), reverse


def adjust(games):
    results = sorted((g for g in games if g.known_at is not None), key=lambda g: g.known_at)
    earlier = [(g, *canonical(g)) for g in results]
    adjusted = []
    for target in games:
        original = np.asarray(target.probabilities, dtype=float)
        p, reverse = canonical(target)
        if p[0] == p[2]:
            adjusted.append((original, 0))
            continue
        nearest = []
        for g, q, flipped in earlier:
            if g.known_at >= target.frozen_at:
                break
            if g is target or q[0] == q[2]:
                continue
            distance = abs(p[1] - q[1]) + abs((p[0] - p[2]) - (q[0] - q[2]))
            if distance <= MAX_DISTANCE:
                nearest.append((distance, 2 - g.outcome if flipped else g.outcome))
        neighbours = sorted(nearest, key=lambda item: item[0])[:NEIGHBOURS]
        n = len(neighbours)
        if n < MIN_PRIORS:
            adjusted.append((original, n))
            continue
        counts = np.bincount([label for _, label in neighbours], minlength=3)
        blended = (MODEL_PRIOR * p + counts) / (MODEL_PRIOR + n)
        adjusted.append((blended[::-1] if reverse else blended, n))
    return adjusted


def score_group(games, probabilities):
    labels = np.array([g.outcome for g in games])
    p = np.array(probabilities)
    idx = np.arange(len(games))
    picks = np.argmax(p, axis=1)
    return dict(
        n=len(games), correct=int(np.sum(picks == labels)),
        accuracy=float(np.mean(picks == labels)),
        brier=float(np.mean(np.sum((p - np.eye(3)[labels]) ** 2, axis=1))),
        log_loss=float(-np.log(np.clip(p[idx, labels], 1e-15, 1)).mean()),
        picks=dict(zip(CLASSES, np.bincount(picks, minlength=3).tolist())),
        draws_correct=int(np.sum((picks == 1) & (labels == 1))),
    )


def report(root):
    ledger = root / 'data/football_ledger'
    records = [json.loads(p.read_text(encoding='utf8')) for p in sorted((ledger/'forecasts').glob('*.json'))]
    latest = json.loads((ledger/'latest.json').read_text(encoding='utf8'))
    evidence = read_settlement_evidence(root/'data/football_fixture_checks'/SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, latest, evidence)
    candidate = adjust(games)

    def comparison(indices):
        subset = [games[i] for i in indices]
        before = [games[i].probabilities for i in indices]
        after = [candidate[i][0] for i in indices]
        return dict(
            reference=score_group(subset, before), candidate=score_group(subset, after),
            actual_draws=sum(g.outcome == 1 for g in subset),
            picks_changed=int(np.sum(np.argmax(before, axis=1) != np.argmax(after, axis=1))),
            active=sum(candidate[i][1] >= MIN_PRIORS for i in indices),
        )

    return dict(
        spec='football-neighbour-replay-v1', cutoff_utc=cutoff.isoformat(),
        rules=dict(minimum_neighbours=MIN_PRIORS, maximum_neighbours=NEIGHBOURS, model_prior=MODEL_PRIOR,
                   max_distance=MAX_DISTANCE, history='all leagues; independent final capture strictly before target freeze'),
        independently_observed=sum(g.known_at is not None for g in games),
        league_counts=dict(sorted(Counter(g.league for g in games).items())),
        all=comparison(list(range(len(games)))),
        leagues={league: comparison([i for i, g in enumerate(games) if g.league == league])
                 for league in sorted({g.league for g in games})},
        status='research_only_not_a_live_candidate',
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = cli.parse_args()
    print(json.dumps(report(args.root), indent=2, allow_nan=False))
