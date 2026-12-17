"""Read-only upper envelope of draw-only switch rules on the frozen 1X2 cohort.

The best threshold below sees all outcomes. It is a diagnostic, never a
forecast, a tunable candidate, or an estimate of future accuracy.
"""
import argparse
import json
from collections import Counter
from itertools import groupby
from math import log
from pathlib import Path

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games

DRAW = 1


def upper_envelope(scored_rows, ordering):
    """Best in-sample switch count when tied ordering values must move together."""
    switches = sorted(scored_rows, key=lambda row: ordering(row[0]), reverse=True)
    best = delta = count = 0
    best_count = 0
    for _, group in groupby(switches, lambda row: ordering(row[0])):
        batch = list(group)
        count += len(batch)
        delta += sum((actual == DRAW) - (pick == actual) for _, actual, pick in batch)
        if delta > best:
            best, best_count = delta, count
    return dict(best_gain=best, switched_at_best=best_count)


def summarize(games):
    rows = []
    rank = Counter()
    expected_draws = 0.0
    total_brier = total_ll = correct = 0
    for game in games:
        p, actual = game.probabilities, game.outcome
        order = sorted(range(3), key=lambda k: (-p[k], k))
        pick = order[0]
        if actual == DRAW:
            rank[order.index(DRAW) + 1] += 1
        expected_draws += p[DRAW]
        correct += pick == actual
        total_brier += sum((v - (i == actual)) ** 2 for i, v in enumerate(p))
        total_ll -= log(max(1e-15, p[actual]))
        if pick != DRAW:
            rows.append((p, actual, pick))
    n = len(games)
    goal = (7 * n + 9) // 10
    return dict(
        n=n, reference_correct=correct, reference_brier=total_brier / n,
        reference_log_loss=total_ll / n, actual_draws=sum(rank.values()),
        expected_draws=expected_draws, actual_draw_by_rank={str(k): rank[k] for k in (1, 2, 3)},
        target_correct=goal, additional_needed=max(0, goal - correct),
        draw_probability=upper_envelope(rows, lambda p: p[1]),
        draw_vs_favorite_gap=upper_envelope(rows, lambda p: p[1] - max(p[0], p[2])),
    )


def report(root):
    ledger = root / 'data/football_ledger'
    records = [json.loads(p.read_text(encoding='utf8'))
               for p in sorted((ledger / 'forecasts').glob('*.json'))]
    latest = json.loads((ledger / 'latest.json').read_text(encoding='utf8'))
    evidence = read_settlement_evidence(root / 'data/football_fixture_checks' / SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, latest, evidence)
    return dict(
        spec='football-draw-headroom-v1', cutoff_utc=cutoff.isoformat(),
        status='in_sample_hindsight_envelope_not_a_model',
        all=summarize(games),
        leagues={league: summarize([game for game in games if game.league == league])
                 for league in sorted({game.league for game in games})},
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    print(json.dumps(report(cli.parse_args().root), indent=2, allow_nan=False))
