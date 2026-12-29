"""Freeze a separately timestamped reference benchmark, not a production forecast."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from math import isfinite
from pathlib import Path

BASE = "1eddae557870657467c9aaa2001a376d57188d63"
PROVIDER = "https://sportsbookv2.iddaa.com/sportsbook/"
SOURCES = {
    "events": "events?st=2&type=0&version=0",
    "football": "events?st=1&type=0&version=0",
    "sports": "competitions",
    "markets": "get_market_config",
}
# Explicit source-side names, as checked against Liga Portugal and frozen ESPN IDs.
FIXTURES = {
    "401885363": ("PT1_c0f29609b2bea724601355cd", 3392023, "Braga", "A. de Viseu", 1133, 3916),
    "401885358": ("PT1_7930b1b975f15e91485e220c", 3392022, "Sporting Lizbon", "Estoril Praia", 1144, 11176),
}
OUTCOMES = ("1", "0", "2")


def price_probabilities(event, definition):
    if (definition.get("st"), definition.get("n"), definition.get("o")) != (
        1, "Maç Sonucu", {"1": "1", "2": "0", "3": "2"},
    ):
        raise ValueError("Unexpected normal-time outcome definition")
    selections = [m for m in event["m"] if (m.get("t"), m.get("st")) == (1, 1)]
    if len(selections) != 1 or selections[0].get("s") != 1:
        raise ValueError("Missing, closed or ambiguous standard market")
    raw = selections[0]["o"]
    if len(raw) != 3 or {x["n"]: x["no"] for x in raw} != dict(zip(OUTCOMES, (1, 2, 3), strict=True)):
        raise ValueError("Duplicate, missing or misnumbered outcomes")
    prices = {x["n"]: x["odd"] for x in raw}
    if any(type(v) not in (int, float) or not isfinite(v) or v <= 1 for v in prices.values()):
        raise ValueError("Invalid standard price")
    weights = [1 / prices[k] for k in OUTCOMES]
    total = sum(weights)
    return dict(zip(("home", "draw", "away"), (x / total for x in weights), strict=True))


def inspect(row, events, definition, observed):
    f = row["fixture"]
    fixture_id = f["independent_fixture"]["provider_event_id"]
    ledger_id, source_id, home, away, home_id, away_id = FIXTURES[fixture_id]
    candidates = [e for e in events if e.get("i") == source_id]
    if len(candidates) != 1:
        raise ValueError("Missing or duplicate matched fixture")
    e = candidates[0]
    tip = datetime.fromisoformat(f["verified_start_utc"])
    reference = datetime.fromisoformat(row["recorded_at_utc"])
    if (f["event_id"] != ledger_id or f["league"] != "PT1" or row["status"] != "pending"
            or tip != datetime.fromtimestamp(e["d"], timezone.utc)
            or (e["sid"], e["ci"], e["s"]) != (1, 566, 0)
            or (e["hn"].strip(), e["an"].strip(), e["phi"], e["pai"]) != (home, away, home_id, away_id)):
        raise ValueError("League, team, fixture, kickoff or pregame state mismatch")
    if observed.utcoffset() != timedelta(0) or not reference < observed < tip:
        raise ValueError("Capture must be after reference freeze and before kickoff")
    return {
        "event_id": ledger_id, "provider_event_id": source_id, "espn_id": fixture_id,
        "scheduled_tip_utc": tip.isoformat(), "reference_frozen_at_utc": reference.isoformat(),
        "lead_seconds": int((tip - observed).total_seconds()), "source_slot_flag": e.get("kOdd"),
        "reference_probabilities": row["prediction"]["probabilities"],
        "research_probabilities": price_probabilities(e, definition),
    }


def run(root, captures):
    source_data, evidence, observations = {}, {}, {}
    for name, endpoint in SOURCES.items():
        raw = (captures / f"{name}.json").read_bytes()
        source = json.loads(raw)
        at = datetime.fromisoformat((captures / f"{name}.utc").read_text(encoding="utf8").strip())
        if source.get("isSuccess") is not True or at.utcoffset() != timedelta(0):
            raise ValueError("Unsuccessful body or non-UTC capture")
        source_data[name], observations[name] = source["data"], at
        evidence[name] = dict(url=PROVIDER + endpoint, observed_at_utc=at.isoformat(), sha256=sha256(raw).hexdigest())
    observed = max(observations.values())
    if observed - min(observations.values()) > timedelta(minutes=5):
        raise ValueError("Capture surfaces are not contemporaneous")
    c = [r for r in source_data["sports"] if r["i"] == 566]
    if len(c) != 1 or (c[0]["n"], c[0]["si"], c[0]["cid"]) != ("Portekiz Premier Lig", "1", "PT"):
        raise ValueError("Unverified Portugal competition")
    raw = (root / "data/football_ledger/latest.json").read_bytes()
    rows = [r for r in json.loads(raw)["forecasts"]
            if r["fixture"].get("independent_fixture", {}).get("provider_event_id") in FIXTURES]
    if len(rows) != 2 or {r["fixture"]["independent_fixture"]["provider_event_id"] for r in rows} != set(FIXTURES):
        raise ValueError("Unexpected frozen reference set")
    counts = {}
    for name in ("events", "football"):
        leagues = {}
        for r in source_data[name]["events"]:
            sport = str(r["sid"])
            leagues[sport] = leagues.get(sport, 0) + 1
        counts[name] = leagues
    result = [inspect(r, source_data["football"]["events"], source_data["markets"]["m"]["1_1"], observed)
              for r in rows]
    return dict(base=BASE, status="prospective_source_benchmark_only", scored=0, coverage=counts,
                capture_utc=observed.isoformat(), sources=evidence, ledger_sha256=sha256(raw).hexdigest(),
                fixtures=sorted(result, key=lambda r: r["scheduled_tip_utc"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("captures", type=Path)
    args = p.parse_args()
    print(json.dumps(run(args.repo, args.captures), indent=2, allow_nan=False, sort_keys=True))
