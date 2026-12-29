"""Separate pregame NBA injury-report submission audit, never a prediction input.

Only explicit report states are recorded; absence of a row is unknown, not healthy.
Parse the source PDF and join by Eastern game date plus ordered matchup, retaining
every scheduled fixture even if one or both teams have no report.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from bbtahmin.quality import timestamp
from bbtahmin.shadow import save_new
from bbtahmin.veri.sakatlik import DURUMLAR, MAC, RAPOR_KODU, URL, _takim_kodu

DATE = re.compile(r"(?<![0-9])(\d{2}/\d{2}/\d{4})(?![0-9])")
HEADER = re.compile(r"^Injury Report: (\d{2}/\d{2}/\d{2} \d{2}:\d{2} (?:AM|PM))$", re.M)
PLAYER_STATUS = re.compile(r"\b(?:" + "|".join(DURUMLAR) + r")\b")
MARKERS = {"NOTYETSUBMITTED": "not_submitted", "NOINJURIESREPORTED": "no_injuries_reported"}
ET = "America/New_York"


def canonical(code):
    return RAPOR_KODU.get(code, code)


def parse(text):
    headers = HEADER.findall(text)
    if not headers or len(set(headers)) != 1:
        raise ValueError("Missing or inconsistent report header")
    published = pd.to_datetime(headers[0], format="%m/%d/%y %I:%M %p").tz_localize(ET)
    day, matchup, team = None, None, None
    states = defaultdict(set)
    for line in text.splitlines():
        match = DATE.search(line)
        if match:
            new_day = pd.to_datetime(match[1], format="%m/%d/%Y").date().isoformat()
            if new_day != day:
                day, matchup, team = new_day, None, None
        match = MAC.search(line)
        if match:
            matchup = tuple(canonical(c) for c in match.groups())
            team = None  # Do not inherit a team from an unrelated game.
            line = line[match.end():]
        words = line.strip().split(maxsplit=1)
        if not words or matchup is None or day is None:
            continue
        identified = _takim_kodu(words[0])
        if identified:
            if identified not in matchup:
                raise ValueError("Report team is not in its matchup")
            team = identified
            line = words[1] if len(words) == 2 else ""
        else:
            line = line.strip()
        if team is None:
            continue
        marker = MARKERS.get("".join(line.split()).upper())
        if marker:
            states[day, matchup, team].add(marker)
        elif line and "," in line.split(maxsplit=1)[0] and PLAYER_STATUS.search(line):
            # Availability of a player listing, not its correctness or completeness.
            states[day, matchup, team].add("players_listed")
        elif "," in line and PLAYER_STATUS.search(line):
            # An unrecognized prefix could be a team label; never assign its continuation.
            team = None
    if any(len(v) != 1 for v in states.values()):
        raise ValueError("Conflicting explicit submission states")
    return published, {key: next(iter(value)) for key, value in states.items()}


def audit(text, fixtures, day, now, pdf_sha):
    published, states = parse(text)
    clock = timestamp(now)
    if published > clock:
        raise ValueError("Report publication is after the audit clock")
    rows, seen, events = [], set(), set()
    for fixture in fixtures:
        start = timestamp(fixture["start_utc"])
        if fixture["league"] != "NBA" or start.tz_convert(ET).date().isoformat() != day:
            continue
        teams = tuple(canonical(fixture[k]) for k in ("away", "home"))
        if teams in seen or teams[0] == teams[1] or fixture["event_id"] in events:
            raise ValueError("Ambiguous scheduled matchup")
        seen.add(teams)
        events.add(fixture["event_id"])
        if fixture["status"] != "scheduled" or not timestamp(fixture["captured_at"]) <= clock < start:
            raise ValueError("Fixture is not a verified future scheduled game")
        if published >= start:
            raise ValueError("Report is not strictly before scheduled tipoff")
        status = {side: states.get((day, teams, team), "missing_team")
                  for side, team in zip(("away", "home"), teams, strict=True)}
        rows.append(dict(event_id=fixture["event_id"], away=teams[0], home=teams[1],
                         fixture_source=fixture["source_url"], start_utc=start.isoformat(),
                         scheduled_capture_utc=fixture["captured_at"], submission=status,
                         both_submitted=all(x in ("players_listed", "no_injuries_reported") for x in status.values())))
    if not rows:
        raise ValueError("No matching scheduled games for target Eastern date")
    counts = Counter(v for row in rows for v in row["submission"].values())
    return dict(spec="nba-report-submission-audit-v1", checked_at_utc=clock.isoformat(),
                published_at_utc=published.tz_convert("UTC").isoformat(),
                source_url=URL.format(tarih=published.strftime("%Y-%m-%d"), saat=published.strftime("%I_%M%p")),
                source_pdf_sha256=pdf_sha, eastern_game_date=day, games=len(rows),
                team_states=dict(counts), both_submitted=sum(row["both_submitted"] for row in rows),
                model_changed=False, rows=sorted(rows, key=lambda r: r["start_utc"]))


def main():
    import pdfplumber
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--date", required=True, help="Eastern game date YYYY-MM-DD")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.pdf.read_bytes()
    with pdfplumber.open(args.pdf) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    fixtures = json.loads(args.fixtures.read_text(encoding="utf8"))["fixtures"]
    result = audit(text, fixtures, args.date, pd.Timestamp.now(tz="UTC"), hashlib.sha256(raw).hexdigest())
    print(json.dumps(save_new(args.output, result), indent=2))


if __name__ == "__main__":
    main()
