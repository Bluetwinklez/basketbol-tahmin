"""Diagnose FBU export renumbering without joining, backdating or settling fixtures."""

import argparse
from datetime import datetime
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from bbtahmin.live_scorecard import _basketball_games

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
DAYS = {"19/12/2026", "20/12/2026"}
VOLYN = "UKR_4657261"


def read(path):
    return json.loads(path.read_bytes())


def export_rows(raw, catalog, observed):
    with ZipFile(io.BytesIO(raw)) as archive:
        if sum(row.file_size for row in archive.infolist()) > 15_000_000:
            raise ValueError("Oversized federation workbook")
    workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        rows = iter(workbook.active.values)
        if (next(rows)[:2] != ("SuperLeague", "2026-2027") or next(rows)[:8] !=
                ("id", "weekday", "date", "time", "home team", "away team", "arena", "score")):
            raise ValueError("Wrong federation workbook identity")
        seen = set()
        result = []
        for number, _, day, clock, home, away, _, points, *_ in rows:
            if day not in DAYS:
                continue
            local = datetime.strptime(f"{day} {clock}", "%d/%m/%Y %H:%M:%S").replace(
                tzinfo=ZoneInfo("Europe/Kyiv"))
            match = re.fullmatch(r"(\d+)-(\d+)", str(points))
            if (type(number) is not int or (day, number) in seen or home == away or not match
                    or local >= observed):
                raise ValueError("Ambiguous/unplayed federation row")
            score = list(map(int, match.groups()))
            if min(score) <= 0 or score[0] == score[1]:
                raise ValueError("Invalid result-only score")
            seen.add((day, number))
            start = local.astimezone(ZoneInfo("UTC")).isoformat()
            result.append(dict(number=number, scheduled_tip_utc=start, home=catalog[home], away=catalog[away],
                               score=score))
        return result
    finally:
        workbook.close()


def diagnose(frozen, current):
    results = []
    used = set()
    for row in frozen:
        candidates = [r for r in current if (r["home"], r["away"]) == (row["home"], row["away"])]
        if len(candidates) > 1:
            raise ValueError("Ambiguous same-team candidate")
        match = candidates[0] if candidates else None
        if match is not None:
            key = (match["scheduled_tip_utc"], match["number"])
            if key in used:
                raise ValueError("One export row would match multiple frozen fixtures")
            used.add(key)
        number = int(re.match(r"UKR_2026_N(\d+)_", row["event_id"])[1])
        if match is None:
            state = "withdrawn_volyn" if VOLYN in (row["home"], row["away"]) else "no_export_fixture"
        elif datetime.fromisoformat(row["scheduled_tip_utc"]) != datetime.fromisoformat(match["scheduled_tip_utc"]):
            state = "time_changed_do_not_score"
        elif number != match["number"]:
            state = "number_changed_do_not_score"
        else:
            state = "exact_identity_review_required"
        results.append(dict(event_id=row["event_id"], scheduled_tip_utc=row["scheduled_tip_utc"], home=row["home"],
                            away=row["away"], original_number=number, state=state, export_candidate=match,
                            scored=False))
    return results


def live_rows(root):
    ledger = root / "data/basketball_ledger"
    checks = [read(p) for p in sorted(ledger.glob("check_*.json"))]
    paths = set((ledger / "forecasts").glob("*.json"))
    refs = {b["record"].replace("\\", "/") for c in checks for b in c["settlements"]}
    for folder in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        paths.update(p for p in (root / folder).glob("*.json") if p.relative_to(root).as_posix() in refs)
    rows, _, _ = _basketball_games([read(p) for p in sorted(paths)], checks)
    return rows


def run(root, manifest, workbook, observed):
    obj = read(manifest)
    checksum = obj.pop("payload_sha256")
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if checksum != MANIFEST or sha256(raw).hexdigest() != checksum:
        raise ValueError("Frozen manifest mismatch")
    teams_path = root / "data/competitions/UKR_teams.json"
    catalog = {value["name"]: key for key, value in read(teams_path).items()}
    source = workbook.read_bytes()
    rows = export_rows(source, catalog, observed)
    pairs = [r for r in obj["rows"] if r["league"] == "UKR"]
    games = live_rows(root)
    affected = [g for g in games if g.league == "UKR" and VOLYN in g.event_id]
    affected_ids = sorted(g.event_id for g in affected)
    correct = sum(int(g.probabilities.index(max(g.probabilities)) == g.outcome) for g in affected)
    return dict(manifest_sha256=checksum, results_export_sha256=sha256(source).hexdigest(),
                observed_utc=observed.isoformat(), research_only=True,
                compared=diagnose(pairs, rows), affected_historical_live_ids=affected_ids,
                affected_historical_correct=correct, historical_rows_changed=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkout", type=Path)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("workbook", type=Path)
    cli.add_argument("observed")
    args = cli.parse_args()
    print(json.dumps(run(args.checkout, args.manifest, args.workbook, datetime.fromisoformat(args.observed)),
                     indent=2, allow_nan=False))
