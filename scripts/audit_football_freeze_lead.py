"""Describe live freeze lead and independently observed missed recent form."""
import argparse
from collections import defaultdict
from datetime import timedelta
import json
import math
from pathlib import Path

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games, timestamp


def lead_bucket(seconds):
    if seconds <= 0:
        raise ValueError("Freeze must precede kickoff")
    if seconds < 86400:
        return "under_24h"
    if seconds < 72 * 3600:
        return "24_to_72h"
    return "72h_or_more"


def metrics(games):
    n = len(games)
    if not n:
        return dict(n=0, correct=0, accuracy=None, brier=None, log_loss=None, actual_draws=0)
    correct = sum(g.probabilities.index(max(g.probabilities)) == g.outcome for g in games)
    return dict(
        n=n, correct=correct, accuracy=correct / n,
        brier=sum(sum((p - (i == g.outcome)) ** 2 for i, p in enumerate(g.probabilities))
                  for g in games) / n,
        log_loss=-sum(math.log(max(g.probabilities[g.outcome], 1e-15)) for g in games) / n,
        actual_draws=sum(g.outcome == 1 for g in games),
    )


def summarize(games, fixtures):
    """Only reuse the validated scorecard cohort and exact team/league identities."""
    history = defaultdict(list)
    for game in games:
        fixture = fixtures[game.league, game.event_id]
        if game.known_at is not None:
            for side in ("home", "away"):
                history[game.league, fixture[side]].append((game.event_id, game.known_at))
    buckets = ("under_24h", "24_to_72h", "72h_or_more")
    grouped = {}
    for game in games:
        fixture = fixtures[game.league, game.event_id]
        kickoff = timestamp(fixture["verified_start_utc"])
        bucket = lead_bucket((kickoff - game.frozen_at).total_seconds())
        recapture = kickoff - timedelta(hours=1)
        updates = {
            event_id for side in ("home", "away")
            for event_id, known in history[game.league, fixture[side]]
            if event_id != game.event_id and game.frozen_at <= known < recapture
        }
        for label in (None, game.league):
            group = grouped.setdefault(label, dict(
                all=[], newer=[], lead={name: [] for name in buckets},
            ))
            group["all"].append(game)
            group["lead"][bucket].append(game)
            if updates:
                group["newer"].append(game)

    def render(group):
        return dict(all=metrics(group["all"]), with_newer_team_final=metrics(group["newer"]),
                    by_lead={name: metrics(items) for name, items in group["lead"].items()})

    return dict(total=render(grouped[None]),
                leagues={key: render(grouped[key]) for key in sorted(k for k in grouped if k is not None)})


def run(root):
    ledger = root / "data/football_ledger"
    daily = json.loads((ledger / "latest.json").read_text(encoding="utf-8"))
    records = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((ledger / "forecasts").glob("*.json"))]
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, daily, evidence)
    fixtures = {(f["league"], f["event_id"]): f for f in (row["fixture"] for row in daily["forecasts"])}
    return dict(cutoff_utc=cutoff.isoformat(), **summarize(games, fixtures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.root), indent=2, allow_nan=False) + "\n", encoding="utf-8")
