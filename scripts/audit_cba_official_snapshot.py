"""Compare a manually captured CBA regular-season snapshot with the read-only archive."""

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")
SEASON = "2026-27"


def parse_iso_utc(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("Expected an offset-aware ISO timestamp")
    time = datetime.fromisoformat(value)
    if time.utcoffset() is None:
        raise ValueError("Expected an offset-aware ISO timestamp")
    return time


def is_score(value):
    return type(value) is int and value >= 0


def duplicate_free(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def audit(snapshot, archive, catalog_ids):
    """Return candidate gaps and conflicts; never emit training rows or mutate inputs."""
    captured = parse_iso_utc(snapshot["recorded_at_utc"])
    clubs = {}
    used = set()
    for club in snapshot["clubs"]:
        official, local = club["official_team_id"], club["proposed_repository_team_id"]
        if not isinstance(official, str) or not re.fullmatch(r"[1-9][0-9]*", official):
            raise ValueError("Invalid official CBA team ID")
        if local not in catalog_ids or local in used or official in clubs:
            raise ValueError("CBA club mapping must be one-to-one and use known archive IDs")
        clubs[official] = local
        used.add(local)
    if used != set(catalog_ids) or len(clubs) != 20:
        raise ValueError("Expected the verified 20-club season roster")

    indexed = defaultdict(list)
    for row in archive:
        if row["sezon"] != SEASON:
            continue
        stamp = row["tarih_utc"]
        # RealGM's date-only midnight timestamp is a date label, not a tip instant.
        day = stamp.date() if row["date_precision"] == "day" else stamp.astimezone(SHANGHAI).date()
        indexed[day, frozenset((row["ev"], row["dep"]))].append(row)

    outcome = {
        "confirmed_existing": [],
        "missing_finals": [],
        "scheduled_controls": [],
        "archive_conflicts": [],
    }
    official_ids, match_keys = set(), set()
    for game in snapshot["games"]:
        gid = game["schedule_id"]
        if not isinstance(gid, str) or not re.fullmatch(r"[1-9][0-9]*", gid) or gid in official_ids:
            raise ValueError("Missing, invalid or duplicate official schedule ID")
        official_ids.add(gid)
        if game["phase"] != "regular_season":
            raise ValueError("Snapshot may contain only CBA regular-season games")
        tip = parse_iso_utc(game["tip_utc"])
        day = tip.astimezone(SHANGHAI).date()
        if not datetime(2026, 10, 16).date() <= day <= datetime(2027, 4, 7).date():
            raise ValueError("Tip outside the verified 2026–27 regular season")
        home, away = (clubs.get(game[k]) for k in ("home_team_id", "away_team_id"))
        key = (day, frozenset((home, away)))
        if not home or not away or len(key[1]) != 2 or key in match_keys:
            raise ValueError("Unknown clubs, self-match or ambiguous repeated team pair")
        match_keys.add(key)
        archived = indexed.get(key, [])
        scores = (game["home_score"], game["away_score"])
        status = game["observed_status"]
        row = {"schedule_id": gid, "date_china": day.isoformat()}
        if status == "scheduled":
            if scores != (None, None) or captured >= tip:
                raise ValueError("Scheduled control must be captured before tip without scores")
            outcome["archive_conflicts" if archived else "scheduled_controls"].append(row)
            continue
        if status != "final" or captured <= tip or not all(map(is_score, scores)) or scores[0] == scores[1]:
            raise ValueError("A final requires an after-tip capture and two valid non-tied scores")
        exact = [
            m for m in archived
            if (m["ev"], m["dep"], m["ev_skor"], m["dep_skor"]) == (home, away, *scores)
        ]
        category = (
            "missing_finals" if not archived else
            "confirmed_existing" if len(archived) == len(exact) == 1 else
            "archive_conflicts"
        )
        outcome[category].append(row)

    if not match_keys:
        raise ValueError("Empty snapshot")
    return outcome


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--archive", type=Path, default=Path("data/cba_games.parquet"))
    parser.add_argument("--catalog", type=Path, default=Path("data/cba_teams.json"))
    args = parser.parse_args(argv)
    import pyarrow.parquet as pq

    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"), object_pairs_hook=duplicate_free)
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"), object_pairs_hook=duplicate_free)
        fields = ("sezon", "tarih_utc", "ev", "dep", "ev_skor", "dep_skor", "date_precision")
        rows = pq.read_table(args.archive, columns=list(fields)).to_pylist()
        report = audit(snapshot, rows, catalog)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"CBA audit refused input: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["archive_conflicts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
