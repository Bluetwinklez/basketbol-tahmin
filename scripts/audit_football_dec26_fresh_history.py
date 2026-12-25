"""Freeze a separate later-history observation of the original 19 English matches."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from bbtahmin.football.daily import digest, run as daily_run

SLUGS = {"EN1": "eng.1", "EN2": "eng.2"}
EXPECTED = {"EN1": 7, "EN2": 12}
DAY = "2026-12-26"
LABELS = ("home", "draw", "away")


def instant(value):
    t = pd.Timestamp(value)
    if t.tzinfo is None or t.utcoffset().total_seconds() != 0:
        raise ValueError("UTC required")
    return t


def checked(path):
    row = json.loads(path.read_bytes())
    if digest({k: v for k, v in row.items() if k != "payload_sha256"}) != row["payload_sha256"]:
        raise ValueError("Invalid frozen forecast checksum")
    return row


def identity(row):
    f = row["fixture"]
    source = f["independent_fixture"]
    return tuple(f[k] for k in ("event_id", "league", "home", "away", "verified_start_utc")) + tuple(
        source[k] for k in ("provider_event_id", "provider_home_id", "provider_away_id"))


def confirm(row, event, capture):
    f = row["fixture"]
    src = f["independent_fixture"]
    if len(event["competitions"]) != 1:
        raise ValueError("Ambiguous event")
    c = event["competitions"][0]
    start = instant(f["verified_start_utc"])
    status = c["status"]["type"]
    if (event["id"] != src["provider_event_id"] or c["id"] != event["id"]
            or instant(event["date"]) != start or instant(c["date"]) != start
            or (status["state"], status["name"], status["completed"]) != ("pre", "STATUS_SCHEDULED", False)
            or not instant(row["recorded_at_utc"]) < capture < start):
        raise ValueError("Event identity, timing or status mismatch")
    teams = c["competitors"]
    if len(teams) != 2 or {t["homeAway"] for t in teams} != {"home", "away"}:
        raise ValueError("Invalid competitor set")
    if any(t["id"] != src["provider_" + t["homeAway"] + "_id"] or t["team"]["id"] != t["id"] for t in teams):
        raise ValueError("Changed ordered teams")


def probability(row):
    p = row["prediction"]["probabilities"]
    if set(p) != set(LABELS) or any(not 0 < v < 1 for v in p.values()) or not math.isclose(sum(p.values()), 1, abs_tol=1e-8):
        raise ValueError("Invalid probability")
    return p


def compare(original, later, board_capture):
    if identity(original) != identity(later):
        raise ValueError("Frozen fixture changed")
    if not instant(original["recorded_at_utc"]) < board_capture <= instant(later["recorded_at_utc"]) < instant(original["fixture"]["verified_start_utc"]):
        raise ValueError("Not a later pregame observation")
    a, b = probability(original), probability(later)
    return dict(original_payload_sha256=original["payload_sha256"], later_payload_sha256=later["payload_sha256"],
                original_recorded_at_utc=original["recorded_at_utc"], later_recorded_at_utc=later["recorded_at_utc"],
                original_archive_sha256=original["archive_sha256"], later_archive_sha256=later["archive_sha256"],
                original_code_sha256=original["source_code_sha256"], later_code_sha256=later["source_code_sha256"],
                original_model=original["prediction"]["model"], later_model=later["prediction"]["model"],
                original_training_games=original["prediction"]["training_games"], later_training_games=later["prediction"]["training_games"],
                original_cutoff=original["prediction"]["training_cutoff_exclusive"], later_cutoff=later["prediction"]["training_cutoff_exclusive"],
                original=a, later=b, changed_pick=max(LABELS, key=a.__getitem__) != max(LABELS, key=b.__getitem__),
                max_change=max(abs(a[k]-b[k]) for k in LABELS))


def run(root, captures, original_receipt):
    original_bytes = original_receipt.read_bytes()
    if hashlib.sha256(original_bytes).hexdigest() != "c103b93d957ee6f9b9410ebc71d389e75f279a7a512c19da9aae6c27d0cd5e56":
        raise ValueError("Unregistered original receipt")
    initial = json.loads(original_bytes)
    refs = initial["pairs"]
    if Counter(r["league"] for r in refs) != EXPECTED or len({r["event_id"] for r in refs}) != 19:
        raise ValueError("Cohort not the registered 19")
    originals, source_evidence, clocks = {}, {}, {}
    for league, slug in SLUGS.items():
        body = (captures / (slug + ".json")).read_bytes()
        clock = instant((captures / (slug + ".utc")).read_text(encoding="utf8").strip())
        clocks[league] = clock
        board = json.loads(body)
        rset = [r for r in refs if r["league"] == league]
        events = {e["id"]: e for e in board["events"]}
        if len(board["leagues"]) != 1 or board["leagues"][0]["slug"] != slug or len(board["events"]) != len(events) or events.keys() != {r["provider_event_id"] for r in rset}:
            raise ValueError("Incomplete fixed slate")
        for ref in rset:
            row = checked(root / "data/football_ledger/forecasts" / (ref["event_id"] + ".json"))
            if row["payload_sha256"] != ref["reference_payload_sha256"] or probability(row) != ref["reference"]:
                raise ValueError("Original reference differs")
            confirm(row, events[ref["provider_event_id"]], clock)
            originals[ref["event_id"]] = row
        source_evidence[league] = dict(captured_at_utc=clock.isoformat(), sha256=hashlib.sha256(body).hexdigest())
    with TemporaryDirectory() as tmp:
        result = daily_run(days=2, root=root / "data/football", output=tmp)
        skipped = {r.get("event_id"): r.get("reason") for r in result["skipped"]}
        rows = []
        for event, original in sorted(originals.items()):
            f = original["fixture"]
            path = Path(tmp) / "forecasts" / (event + ".json")
            row = dict(event_id=event, league=f["league"], start_utc=f["verified_start_utc"],
                       provider_event_id=f["independent_fixture"]["provider_event_id"])
            if not path.exists():
                row.update(status="refused", reason=skipped.get(event, "No isolated later record"))
            else:
                row.update(status="paired", **compare(original, checked(path), clocks[f["league"]]))
            rows.append(row)
    return dict(spec="football-dec26-later-history-v1", status="research_only_unscored",
                original_receipt_sha256=hashlib.sha256(original_receipt.read_bytes()).hexdigest(),
                source_evidence=source_evidence, scored=0, model_changed=False, rows=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("captures", type=Path)
    p.add_argument("original_receipt", type=Path)
    args = p.parse_args()
    print(json.dumps(run(args.root, args.captures, args.original_receipt), indent=2, sort_keys=True, allow_nan=False))
