"""Read-only chronological 1X2 class-bias replay using the frozen scorecard cohort."""
import argparse
from collections import Counter
from pathlib import Path
import json

import numpy as np

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games


CLASSES = ('home', 'draw', 'away')
MIN_PRIORS = 30
PRIOR_PER_CLASS = 20


def adjust(games):
    """Reweight class probabilities using prior observed/expected class counts."""
    results = sorted((g for g in games if g.known_at is not None), key=lambda g: g.known_at)
    adjusted = []
    for target in games:
        earlier = [g for g in results if g.known_at < target.frozen_at]
        p = np.asarray(target.probabilities, dtype=float)
        if len(earlier) < MIN_PRIORS:
            adjusted.append((p, len(earlier)))
            continue
        actual = np.bincount([g.outcome for g in earlier], minlength=len(CLASSES))
        expected = np.sum([g.probabilities for g in earlier], axis=0)
        multipliers = (actual + PRIOR_PER_CLASS) / (expected + PRIOR_PER_CLASS)
        weighted = p * multipliers
        adjusted.append((weighted / weighted.sum(), len(earlier)))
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
        spec='football-class-bias-replay-v1', cutoff_utc=cutoff.isoformat(),
        rules=dict(minimum_prior_observations=MIN_PRIORS, pseudo_count_per_class=PRIOR_PER_CLASS,
                   history='all leagues; independent final capture strictly before target freeze'),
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
