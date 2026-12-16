"""Compare two locally saved, independently checked FUBB snapshots (research only)."""

import argparse
import json
from datetime import datetime
from pathlib import Path

if __package__:
    from .audit_fubb_lub_source import audit, kickoff, require
else:
    from audit_fubb_lub_source import audit, kickoff, require


def match_index(feed):
    return {row["matchId"]: row for row in feed["phases"][0]["matches"]}


def identity(row):
    return kickoff(row), tuple(c["competitorId"] for c in row["competitors"])


def result(row):
    return tuple(int(c["scoreString"]) for c in row["competitors"])


def compare(previous, current, previous_table, current_table, old_capture, new_capture):
    before = audit(previous, previous_table, old_capture)
    after = audit(current, current_table, new_capture)
    require(old_capture < new_capture, "captures are out of order")
    old, new = match_index(previous), match_index(current)
    require(old.keys() <= new.keys(), "previous match disappeared")
    completed, scheduled = [], []
    for mid, row in sorted(new.items()):
        start, _ = identity(row)
        if mid not in old:
            require(row["matchStatus"] == "SCHEDULED", "untracked final needs historical review")
            scheduled.append(mid)
            continue
        prior = old[mid]
        require(identity(prior) == identity(row), "fixture identity or kickoff changed")
        if prior["matchStatus"] == "COMPLETE":
            require(row["matchStatus"] == "COMPLETE", "previous final regressed")
            require(result(prior) == result(row), "previous final score changed")
        elif row["matchStatus"] == "COMPLETE":
            require(old_capture < start < new_capture, "new final outside observation window")
            scores = result(row)
            live = row.get("live")
            require(isinstance(live, dict) and live.get("status") == "complete"
                    and live.get("periodStatus") == "confirmed" and live.get("clock") == "00:00:00"
                    and live.get("clockRunning") is False
                    and live.get("scores") == {"1": scores[0], "2": scores[1]},
                    "new final lacks confirmed play-by-play summary")
            completed.append({"match_id": mid, "kickoff_utc": start.isoformat(), "score": list(scores)})
    return {"previous": before, "current": after, "new_finals": completed, "new_scheduled": scheduled}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "current", "previous_table", "current_table"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--old-capture", required=True, type=datetime.fromisoformat)
    parser.add_argument("--new-capture", required=True, type=datetime.fromisoformat)
    args = parser.parse_args()

    def read(path):
        return json.loads(path.read_text(encoding="utf8"))

    print(json.dumps(compare(read(args.previous), read(args.current),
                             read(args.previous_table), read(args.current_table),
                             args.old_capture, args.new_capture), sort_keys=True))


if __name__ == "__main__":
    main()
