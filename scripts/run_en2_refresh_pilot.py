"""Replay a fixed EN2 pregame block without writing any production forecasts."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

from bbtahmin.football.challenger import fit
from bbtahmin.football.daily import digest
from bbtahmin.football.data import load
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, settlement_finals

KICKOFF = pd.Timestamp("2026-12-19T15:00Z")
CUT = KICKOFF - pd.Timedelta(hours=1)
EARLIEST = CUT - pd.Timedelta(minutes=15)
OLD_DAY = "2026-12-12"
CLASSES = ("home", "draw", "away")
IDS = {
    "EN2_596d459e9a4585d58b119411": "401880082",
    "EN2_61f9de3c78c7989dee1bb120": "401880077",
    "EN2_6deab2b044a4d7f6203d2144": "401880084",
    "EN2_7a2b308b9e1c6cda20458a27": "401880086",
    "EN2_ac3ce338f9666ddad90cf0a0": "401880085",
    "EN2_df561fd58bc018e1baf75d31": "401880081",
}


def capture_allowed(now):
    return EARLIEST <= now < CUT


def admissible(row, fact, asof):
    if fact is None or row.status != "final":
        return False
    start, observed = (pd.Timestamp(fact[k]) for k in ("start_utc", "captured_at"))
    return (start.tzinfo is not None and observed.tzinfo is not None and start < observed < asof
            and start.date().isoformat() == row.date
            and (row.event_id, row.league, row.home, row.away, row.home_goals, row.away_goals)
            == (fact["event_id"], fact["league"], fact["home"], fact["away"], fact["home_score"], fact["away_score"]))


def verified_record(path, event):
    record = json.loads(path.read_bytes())
    payload = dict(record)
    expected = payload.pop("payload_sha256")
    fixture = record["fixture"]
    if (digest(payload) != expected or record["spec"] != "football-prospective-v1"
            or fixture["league"] != "EN2" or fixture["event_id"] != event
            or str(fixture["independent_fixture"]["provider_event_id"]) != IDS[event]
            or pd.Timestamp(fixture["verified_start_utc"]) != KICKOFF
            or pd.Timestamp(record["recorded_at_utc"]) >= EARLIEST
            or record["requested_model_variant"] != "opponent"
            or record["prediction"]["training_cutoff_exclusive"] != OLD_DAY):
        raise ValueError("Frozen baseline identity/hash/cutoff mismatch")
    return record


def run(root, asof, preflight):
    frame = load(root / "data/football")
    history = frame.loc[(frame.league == "EN2") & (frame.date < OLD_DAY)].copy()
    horizon = KICKOFF.date().isoformat()
    recent = frame.loc[(frame.league == "EN2") & (frame.date >= OLD_DAY) & (frame.date < horizon)]
    path = root / "data/football_fixture_checks/settlement_finals.json"
    accepted = {x["event_id"]: x for x in settlement_finals(read_settlement_evidence(path), now=asof)
                if x["league"] == "EN2"}
    ids = [r.event_id for r in recent.itertuples() if admissible(r, accepted.get(r.event_id), asof)]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate recent finals")
    records = {event: verified_record(root / f"data/football_ledger/forecasts/{event}.json", event)
               for event in sorted(IDS)}
    baseline = fit(history, "EN2", OLD_DAY, "opponent")
    for record in records.values():
        f, p = record["fixture"], record["prediction"]
        expected = baseline.predict(f["home"], f["away"])
        if (expected["training_games"] != p["training_games"] or any(
                abs(expected["probabilities"][key] - p["probabilities"][key]) > 1e-12 for key in CLASSES)):
            raise ValueError("Pinned old training frame does not reproduce the frozen arm")
    meta = dict(
        cohort_size=len(records), baseline_reproduced=len(records), asof=asof.isoformat(),
        old_training_cutoff=OLD_DAY, candidate_training_cutoff=horizon,
        admissible_final_ids=sorted(ids), withheld_result_ids=sorted(set(recent.event_id) - set(ids)),
        baseline_hashes={key: value["payload_sha256"] for key, value in records.items()},
    )
    if preflight:
        return dict(mode="preflight_no_candidate_forecasts", **meta)
    later = pd.concat([history, recent.loc[recent.event_id.isin(ids)]], ignore_index=True)
    new_model = fit(later, "EN2", horizon, "opponent")
    age_only = fit(history, "EN2", horizon, "opponent")
    rows = []
    for event, record in records.items():
        f, p = record["fixture"], record["prediction"]
        a, b = (arm.predict(f["home"], f["away"]) for arm in (new_model, age_only))
        if a["issues"] or b["issues"]:
            a = b = p
        rows.append(dict(event_id=event, provider_event_id=IDS[event], home=f["home"], away=f["away"],
                         fallback=bool(a is p), early=p["probabilities"],
                         refreshed=a["probabilities"], age_only=b["probabilities"]))
    end = pd.Timestamp(datetime.now(timezone.utc))
    if not capture_allowed(end):
        raise ValueError("Candidate finished outside predeclared capture window")
    return dict(mode="research_only", completed_utc=end.isoformat(), rows=rows, **meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    now = pd.Timestamp(datetime.now(timezone.utc))
    if not args.preflight and not capture_allowed(now):
        parser.error("EN2 capture outside predeclared time window")
    result = run(Path(__file__).resolve().parents[1], now, args.preflight)
    with args.output.open("x", encoding="utf-8") as destination:
        json.dump(result, destination, indent=2, allow_nan=False)
        destination.write("\n")
