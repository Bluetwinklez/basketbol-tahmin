"""Freeze a paired, research-only census from a predeclared ledger snapshot."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from math import isfinite
from pathlib import Path

import pandas as pd

from bbtahmin.live_scorecard import Game, _retain_earliest
from bbtahmin.prospective import verify
from bbtahmin.quality import timestamp
from scripts.evaluate_basketball_venue_bias import adjust, read_games

SOURCE_COMMIT = "bf6ad88cff14d54aa83dfcdacc01387f2aac5f99"
START = timestamp("2026-12-18T00:00:00Z")
END = timestamp("2026-12-25T00:00:00Z")


def select(records, history, *, now):
    now = timestamp(now)
    if now >= START:
        raise ValueError("Census must be frozen before the whole window begins")
    earliest = {}
    for record in records:
        if record["spec"] != "prospective-v1":
            raise ValueError("Unexpected forecast schema")
        verify(record)
        for item in record["forecasts"]:
            _retain_earliest(earliest, item["fixture"], record, item)
    rows = []
    for (league, event), (frozen, digest, item) in sorted(earliest.items()):
        fixture = item["fixture"]
        tip = timestamp(fixture["start_utc"])
        if not START <= tip < END:
            continue
        if not timestamp(fixture["captured_at"]) <= frozen <= now < tip:
            raise ValueError(f"Invalid capture/freeze/tip timing: {league}/{event}")
        if fixture["status"] != "scheduled" or not fixture["source_url"].startswith("https://"):
            raise ValueError(f"Missing scheduled fixture provenance: {league}/{event}")
        p = item["prediction"]["ev_kazanir"]
        if type(p) not in (int, float) or not isfinite(p) or not 0 <= p <= 1:
            raise ValueError(f"Invalid probability: {league}/{event}")
        reference = Game(league, event, frozen, None, -1, (p, 1 - p), None)
        candidate, n_prior = adjust(reference, history)
        rows.append(dict(
            league=league, event_id=event, home=fixture["home"], away=fixture["away"],
            scheduled_tip_utc=tip.isoformat(), fixture_source=fixture["source_url"],
            reference_frozen_at=frozen.isoformat(), reference_sha256=digest,
            reference_home=p, candidate_home=candidate[0], prior_same_league=n_prior,
        ))
    if not rows:
        raise ValueError("No forecasts in the predeclared window")
    return rows


def run(root, now):
    history, _, _ = read_games(root)
    paths = sorted((root / "data/basketball_ledger/forecasts").glob("*.json"))
    records = [json.loads(path.read_bytes()) for path in paths]
    rows = select(records, history, now=now)
    payload = dict(
        spec="basketball-venue-pairs-v1", source_commit=SOURCE_COMMIT,
        start_utc=START.isoformat(), end_utc=END.isoformat(),
        paired_at=timestamp(now).isoformat(), rows=rows,
        by_league=dict(Counter(row["league"] for row in rows)),
    )
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return dict(payload, payload_sha256=sha256(serialized.encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="Unmodified archive of the pinned source commit")
    args = parser.parse_args()
    print(json.dumps(run(args.root, pd.Timestamp.now(tz="UTC")), indent=2, sort_keys=True))
