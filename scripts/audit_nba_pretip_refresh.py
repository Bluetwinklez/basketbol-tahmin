"""Validate same-slate NBA injury observations and independent schedule before tipoff."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import pdfplumber

from bbtahmin.quality import timestamp
from bbtahmin.veri.sakatlik import DURUMLAR, ayristir

ET = "America/New_York"
HEADER = re.compile(r"^Injury Report: (\d{2}/\d{2}/\d{2} \d{2}:\d{2} (?:AM|PM))$", re.M)


def report(text, day):
    headers = HEADER.findall(text)
    if not headers or len(set(headers)) != 1:
        raise ValueError("Missing or inconsistent report time")
    published = pd.to_datetime(headers[0], format="%m/%d/%y %I:%M %p").tz_localize(ET).tz_convert("UTC")
    parsed = ayristir(text, include_dates=True)
    rows = parsed.loc[parsed["game_date"] == day]
    index = {}
    for row in rows.itertuples():
        key = (row.mac, row.takim, row.oyuncu)
        if row.takim not in row.mac.split("@") or key in index or row.durum not in DURUMLAR:
            raise ValueError("Conflicting or invalid player identity/status")
        index[key] = row.durum
    return published, index


def verified_schedule(fixtures, board, day, capture):
    games = [f for f in fixtures if f["league"] == "NBA" and timestamp(f["start_utc"]).tz_convert(ET).date().isoformat() == day]
    lookup = {e["id"]: e for e in board["events"]}
    if not games or len(lookup) != len(board["events"]) or len(games) != len(lookup) or {f["event_id"] for f in games} != lookup.keys():
        raise ValueError("Missing, duplicate or unexpected event")
    result = []
    for f in games:
        e = lookup[f["event_id"]]
        start = timestamp(f["start_utc"])
        if not timestamp(f["captured_at"]) <= capture < start or f["status"] != "scheduled":
            raise ValueError("Not a verified scheduled pretip fixture")
        if len(e["competitions"]) != 1:
            raise ValueError("Ambiguous event competition")
        c = e["competitions"][0]
        status = c["status"]["type"]
        if (c["id"] != f["event_id"] or timestamp(e["date"]) != start or timestamp(c["date"]) != start
                or (status["state"], status["name"], status["completed"]) != ("pre", "STATUS_SCHEDULED", False)):
            raise ValueError("Changed identity, start or pretip status")
        teams = c["competitors"]
        if len(teams) != 2 or {t["homeAway"] for t in teams} != {"home", "away"}:
            raise ValueError("Ambiguous ordered teams")
        if any(t["team"]["displayName"] != f[t["homeAway"] + "_name"] for t in teams):
            raise ValueError("Changed ordered team")
        result.append(dict(event_id=f["event_id"], home=f["home"], away=f["away"], start_utc=start.isoformat()))
    return sorted(result, key=lambda x: x["start_utc"])


def compare(before, after, games, old_published, old_capture, published, capture, schedule_capture):
    clocks = tuple(map(timestamp, (old_published, old_capture, published, capture, schedule_capture)))
    first_start = min(timestamp(f["start_utc"]) for f in games)
    if not clocks[0] <= clocks[1] < clocks[2] <= clocks[3] <= clocks[4] < first_start:
        raise ValueError("Observation clock not strictly pretip and chronological")
    matchups = {f"{f['away']}@{f['home']}": {f["away"], f["home"]} for f in games}
    summary = {}
    for label, rows in (("earlier", before), ("later", after)):
        if any(k[0] not in matchups or k[1] not in matchups[k[0]] for k in rows):
            raise ValueError("Report row outside verified slate")
        known = {(k[0], k[1]) for k in rows}
        summary[label] = dict(rows=len(rows), teams_with_player_rows=len(known), states=dict(Counter(rows.values())))
    changes = [
        dict(matchup=k[0], team=k[1], player=k[2], earlier=before.get(k), later=after.get(k))
        for k in sorted(before.keys() | after.keys()) if before.get(k) != after.get(k)
    ]
    return dict(spec="nba-pretip-refresh-v1", games=games, summary=summary, changes=changes,
                model_changed=False, scored=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("earlier", "later", "board", "fixtures"):
        p.add_argument("--" + name, type=Path, required=True)
    for name in ("earlier-captured", "later-captured", "board-captured", "date"):
        p.add_argument("--" + name, required=True)
    args = p.parse_args()
    def read_pdf(path):
        with pdfplumber.open(path) as pdf:
            return report("\n".join(page.extract_text() or "" for page in pdf.pages), args.date)
    old_time, old = read_pdf(args.earlier)
    new_time, new = read_pdf(args.later)
    games = verified_schedule(json.loads(args.fixtures.read_bytes())["fixtures"], json.loads(args.board.read_bytes()), args.date, timestamp(args.board_captured))
    output = compare(old, new, games, old_time, args.earlier_captured, new_time, args.later_captured, args.board_captured)
    output["evidence"] = dict(earlier_published_utc=old_time.isoformat(), earlier_captured_utc=args.earlier_captured,
                              later_published_utc=new_time.isoformat(), later_captured_utc=args.later_captured,
                              schedule_captured_utc=args.board_captured,
                              sha256={k: hashlib.sha256(getattr(args, k).read_bytes()).hexdigest()
                                      for k in ("earlier", "later", "board", "fixtures")})
    print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
