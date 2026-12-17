"""Research replay: test positively correlated goal counts on the frozen ledger."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.stats import skellam

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import Game, _football_games

MIN_PRIOR = 30
SHRINKAGE = 50
MAX_SHARED = .30
RATE_FLOOR = .05


@dataclass(frozen=True)
class Row:
    game: Game
    expected: tuple[float, float]
    final: tuple[int, int]


def earlier_covariance(target, roster):
    g = target.game
    earlier = [r for r in roster if r.game.known_at is not None
               and r.game.known_at < g.frozen_at
               and (r.game.league, r.game.event_id) != (g.league, g.event_id)]
    n = len(earlier)
    if n < MIN_PRIOR:
        return 0., n
    residual = np.array([r.final for r in earlier]) - np.array([r.expected for r in earlier])
    centered = residual - residual.mean(axis=0)
    cov = float(np.sum(centered[:, 0] * centered[:, 1]) / (n - 1 + SHRINKAGE))
    return max(0., min(MAX_SHARED, min(target.expected) - RATE_FLOOR, cov)), n


def differential_mixture(home, away):
    return np.array([skellam.sf(0, home, away), skellam.pmf(0, home, away),
                     skellam.cdf(-1, home, away)])


def adjusted(target, roster):
    p = target.game.probabilities
    shared, n = earlier_covariance(target, roster)
    if shared == 0:
        return p, n, shared
    h, a = target.expected
    # Keep the existing reference calibration; apply only the relative
    # effect of a common Poisson shock on the score difference.
    q = np.asarray(p) * differential_mixture(h - shared, a - shared) / differential_mixture(h, a)
    return tuple(q / q.sum()), n, shared


def stats(rows, p):
    labels = np.array([r.game.outcome for r in rows])
    p = np.asarray(p)
    pick = p.argmax(axis=1)
    return dict(n=len(rows), correct=int((pick == labels).sum()),
                accuracy=float((pick == labels).mean()),
                brier=float(np.square(p - np.eye(3)[labels]).sum(axis=1).mean()),
                log_loss=float(-np.log(p[np.arange(len(rows)), labels].clip(1e-15)).mean()),
                draws_picked=int((pick == 1).sum()),
                draws_correct=int(((pick == 1) & (labels == 1)).sum()))


def load(root):
    def read(path):
        return json.loads(path.read_bytes())

    ledger = root / "data/football_ledger"
    records = [read(p) for p in sorted((ledger / "forecasts").glob("*.json"))]
    report = read(ledger / "latest.json")
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, report, evidence)
    lookup = {(r["fixture"]["league"], r["fixture"]["event_id"], r["recorded_at_utc"]): r
              for r in records}
    finals = {(r["fixture"]["league"], r["fixture"]["event_id"]): r["result"]
              for r in report["forecasts"] if r["status"] == "publisher_final"}
    rows = []
    for g in games:
        pred = lookup[g.league, g.event_id, g.frozen_at.isoformat()]["prediction"]
        rates = pred["expected_home_goals"], pred["expected_away_goals"]
        final = finals[g.league, g.event_id]
        if not all(np.isfinite(rate) and RATE_FLOOR <= rate <= 10 for rate in rates):
            raise ValueError(f"Unexpected frozen goal rate: {g.event_id}")
        rows.append(Row(g, rates, (final["actual_home"], final["actual_away"])))
    return rows, cutoff


def replay(root):
    rows, cutoff = load(root)
    estimates = [adjusted(r, rows) for r in rows]

    def compare(indexes):
        games = [rows[i] for i in indexes]
        base = [r.game.probabilities for r in games]
        candidate = [estimates[i][0] for i in indexes]
        return dict(reference=stats(games, base), candidate=stats(games, candidate),
                    changed_picks=int((np.argmax(base, axis=1) != np.argmax(candidate, axis=1)).sum()),
                    nonzero_shared=sum(estimates[i][2] > 0 for i in indexes),
                    actual_draws=sum(r.game.outcome == 1 for r in games))

    return dict(
        spec="football-shared-goals-replay-v1", cutoff_utc=cutoff.isoformat(),
        rule=dict(min_prior=MIN_PRIOR, shrinkage=SHRINKAGE, cap=MAX_SHARED, floor=RATE_FLOOR),
        known_receipts=sum(r.game.known_at is not None for r in rows),
        max_fitted_shared=max(triple[2] for triple in estimates),
        all=compare(list(range(len(rows)))),
        leagues={league: compare([i for i, r in enumerate(rows) if r.game.league == league])
                 for league in sorted({r.game.league for r in rows})},
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd())
    print(json.dumps(replay(cli.parse_args().root), indent=2, allow_nan=False))
