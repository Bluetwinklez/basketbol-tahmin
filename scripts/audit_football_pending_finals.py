"""Read-only inventory of pending fixed forecasts with archived independent finals."""

import argparse
import json
from collections import Counter
from pathlib import Path

from bbtahmin.football.daily import digest
from bbtahmin.football.fixture_confirmation import (
    SETTLEMENT_FILE, read_settlement_evidence, settlement_finals,
)
from bbtahmin.quality import timestamp

IDENTITY = ("league", "event_id", "home", "away", "provider_event_id",
            "provider_home_id", "provider_away_id", "season_year")


def matches(row, frozen, fact, cutoff):
    f = frozen["fixture"]
    source = f.get("independent_fixture") or {}
    if row["status"] != "pending" or row.get("fixture_review") or fact.get("status") != "final":
        return False
    if f != row["fixture"] or frozen["recorded_at_utc"] != row["recorded_at_utc"]:
        return False
    full = dict(source, **{key: f[key] for key in ("league", "event_id", "home", "away")})
    if any(full.get(key) is None or full[key] != fact.get(key) for key in IDENTITY):
        return False
    if fact["source_url"] != f"https://www.espn.com/soccer/game/_/gameId/{fact['provider_event_id']}":
        return False
    if not f.get("verified_start_utc") or timestamp(f["verified_start_utc"]) != timestamp(fact["start_utc"]):
        return False
    return (timestamp(frozen["recorded_at_utc"]) < timestamp(fact["start_utc"])
            < timestamp(fact["captured_at"]) <= timestamp(cutoff))


def run(root):
    def read(p):
        return json.loads(p.read_bytes())

    ledger = root / "data/football_ledger"
    report = read(ledger / "latest.json")
    cutoff = report["checked_at_utc"]
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    final = {(f["league"], f["event_id"]): f for f in settlement_finals(evidence, now=cutoff)}
    rows = []
    for row in report["forecasts"]:
        f = row["fixture"]
        fact = final.get((f["league"], f["event_id"]))
        if row["status"] != "pending" or fact is None:
            continue
        frozen = read(ledger / "forecasts" / (f["event_id"] + ".json"))
        payload = dict(frozen)
        checksum = payload.pop("payload_sha256")
        if digest(payload) != checksum:
            raise ValueError("Frozen forecast digest mismatch")
        if matches(row, frozen, fact, cutoff):
            rows.append(dict(event_id=f["event_id"], league=f["league"], home=f["home"], away=f["away"],
                             start_utc=fact["start_utc"], known_at=fact["captured_at"],
                             score=[fact["home_score"], fact["away_score"]],
                             source_url=fact["source_url"], forecast_sha256=checksum))
    return dict(spec="pending-independent-finals-audit-v1", cutoff=cutoff, rows=rows,
                counts=dict(Counter(r["league"] for r in rows)),
                note="Candidates only. No change to official labels, forecast history or scorecard.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd())
    print(json.dumps(run(p.parse_args().root), indent=2, allow_nan=False))
