"""Validate the exact PT1 prospective lineup source without rewriting forecasts."""
import argparse
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

EVENTS = {"401885358", "401885363"}
SIDES = ("home", "away")


def stamp(text):
    return datetime.fromisoformat(text)


def inspect(row, source, observed):
    fixture = row["fixture"]
    expected = fixture["independent_fixture"]
    provider_id = expected["provider_event_id"]
    header = source["header"]
    event, = header["competitions"]
    tip = stamp(fixture["verified_start_utc"])
    frozen = stamp(row["recorded_at_utc"])
    if (fixture["league"] != "PT1" or row["status"] != "pending"
            or header["league"]["slug"] != "por.1" or header["id"] != provider_id
            or event["id"] != provider_id or stamp(event["date"]) != tip
            or stamp(expected["start_utc"]) != tip):
        raise ValueError("Fixture identity, league, status or kickoff mismatch")
    if (observed.utcoffset() != timedelta(0) or not frozen < observed < tip
            or event["status"]["type"]["state"] != "pre"
            or event["status"]["type"]["completed"] is not False):
        raise ValueError("Not an independently observed pre-match capture")
    clubs = {side: expected[f"provider_{side}_id"] for side in SIDES}
    competitors = event["competitors"]
    if len(competitors) != 2 or {x["homeAway"]: x["team"]["id"] for x in competitors} != clubs:
        raise ValueError("Ordered provider clubs mismatch")
    rosters = source.get("rosters") or []
    if len(rosters) not in (0, 2) or rosters and {x["homeAway"]: x["team"]["id"] for x in rosters} != clubs:
        raise ValueError("Incomplete or misordered roster clubs")
    ids = {side: [] for side in SIDES}
    for roster in rosters:
        selected = [str(x["athlete"]["id"]) for x in roster.get("roster", [])
                    if x.get("starter") is True]
        if len(selected) > 11 or len(set(selected)) != len(selected):
            raise ValueError("Invalid starter identity list")
        ids[roster["homeAway"]] = selected
    if set(ids["home"]) & set(ids["away"]):
        raise ValueError("Starter identities overlap between teams")
    return {
        "event_id": fixture["event_id"], "espn_id": provider_id, "scheduled_tip_utc": tip.isoformat(),
        "captured_at_utc": observed.isoformat(), "reference_frozen_at_utc": frozen.isoformat(),
        "capture_lead_seconds": int((tip - observed).total_seconds()), "provider_clubs": clubs,
        "starter_counts": {s: len(ids[s]) for s in SIDES}, "two_complete_xi": all(len(ids[s]) == 11 for s in SIDES),
        "t_minus_30_proven": all(len(ids[s]) == 11 for s in SIDES) and tip-observed >= timedelta(minutes=30),
    }


def report(root, captures, base):
    ledger_file = root / "data/football_ledger/latest.json"
    ledger = json.loads(ledger_file.read_bytes())
    rows = [r for r in ledger["forecasts"]
            if r["fixture"].get("independent_fixture", {}).get("provider_event_id") in EVENTS]
    if len(rows) != 2 or {r["fixture"]["independent_fixture"]["provider_event_id"] for r in rows} != EVENTS:
        raise ValueError("Expected unique pair of pinned references")
    evidence = []
    for row in rows:
        ident = row["fixture"]["independent_fixture"]["provider_event_id"]
        raw = (captures / f"{ident}.json").read_bytes()
        capture = stamp((captures / f"{ident}.utc").read_text(encoding="utf-8").strip())
        item = inspect(row, json.loads(raw), capture)
        evidence.append(dict(item, source_sha256=hashlib.sha256(raw).hexdigest()))
    card = json.loads((root / "docs/kanit/live_scorecard/scorecard.json").read_bytes())["sports"]
    return {"base": base, "status": "source_readiness_only", "model_only_after_later_freeze": True,
            "ledger_sha256": hashlib.sha256(ledger_file.read_bytes()).hexdigest(),
            "fixtures": sorted(evidence, key=lambda r: r["scheduled_tip_utc"]),
            "published": {name: {k: data["total"]["model"][k] for k in ("n", "accuracy")} for name, data in card.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    print(json.dumps(report(args.repo, args.captures, args.base), indent=2, sort_keys=True, allow_nan=False))
