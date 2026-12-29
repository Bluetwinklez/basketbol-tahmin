"""Cross-check ESPN wallclocks against NBA scorer gamebooks and canonical settlements.

Research-only alternate evidence: NBA gamebooks publish duration to the minute,
not independent UTC action timestamps. It does not expand the strict NBA cohort.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.quality import timestamp
from scripts.live_scorecard import load_inputs

BASE = "85937d4b35d9736c86827cad64cbe86d0ac6117c"
MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
ANCHOR = "2026-12-17T04:55:24Z"
# NBA scorer's file (away-home) and exact publisher game ID, from the official schedule.
SLATE = {str(401910159 + i): (name, f"002260{410+i:04d}") for i, name in enumerate(
    ("PHICHA", "NYKCLE", "SACORL", "PORBKN", "CHIMIA", "PHXMIN", "MEMNOP",
     "MILSAS", "INDLAL", "DENLAC", "TORWAS", "DETOKC", "DALGSW"))}
TEAMS = {
    "CHO": ("CHA", "30", "Charlotte Hornets", "Hornets"),
    "PHI": ("PHI", "20", "Philadelphia 76ers", "76ers"),
    "CLE": ("CLE", "5", "Cleveland Cavaliers", "Cavaliers"),
    "NYK": ("NY", "18", "New York Knicks", "Knicks"),
    "ORL": ("ORL", "19", "Orlando Magic", "Magic"),
    "SAC": ("SAC", "23", "Sacramento Kings", "Kings"),
    "BRK": ("BKN", "17", "Brooklyn Nets", "Nets"),
    "POR": ("POR", "22", "Portland Trail Blazers", "Trail Blazers"),
    "MIA": ("MIA", "14", "Miami Heat", "Heat"),
    "CHI": ("CHI", "4", "Chicago Bulls", "Bulls"),
    "MIN": ("MIN", "16", "Minnesota Timberwolves", "Timberwolves"),
    "PHO": ("PHX", "21", "Phoenix Suns", "Suns"),
    "NOP": ("NO", "3", "New Orleans Pelicans", "Pelicans"),
    "MEM": ("MEM", "29", "Memphis Grizzlies", "Grizzlies"),
    "SAS": ("SA", "24", "San Antonio Spurs", "Spurs"),
    "MIL": ("MIL", "15", "Milwaukee Bucks", "Bucks"),
    "LAL": ("LAL", "13", "Los Angeles Lakers", "Lakers"),
    "IND": ("IND", "11", "Indiana Pacers", "Pacers"),
    "LAC": ("LAC", "12", "LA Clippers", "Clippers"),
    "DEN": ("DEN", "7", "Denver Nuggets", "Nuggets"),
    "WAS": ("WSH", "27", "Washington Wizards", "Wizards"),
    "TOR": ("TOR", "28", "Toronto Raptors", "Raptors"),
    "OKC": ("OKC", "25", "Oklahoma City Thunder", "Thunder"),
    "DET": ("DET", "8", "Detroit Pistons", "Pistons"),
    "GSW": ("GS", "9", "Golden State Warriors", "Warriors"),
    "DAL": ("DAL", "6", "Dallas Mavericks", "Mavericks"),
}


def subset(manifest):
    body = dict(manifest)
    supplied = body.pop("payload_sha256")
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if supplied != MANIFEST or hashlib.sha256(raw.encode()).hexdigest() != MANIFEST:
        raise ValueError("Changed preregistered manifest")
    rows = [r for r in body["rows"] if r["league"] == "NBA" and r["event_id"] in SLATE]
    if len(rows) != len(SLATE) or set(r["event_id"] for r in rows) != set(SLATE):
        raise ValueError("Incomplete exact selected date slates")
    return sorted(rows, key=lambda r: r["event_id"])


def official_box(text, home, away, eastern_date):
    first = text.split("\f", 1)[0]
    if "NATIONAL BASKETBALL ASSOCIATION" not in first or "OFFICIAL SCORER'S REPORT" not in first or "FINAL BOX" not in first:
        raise ValueError("Wrong NBA document")
    if eastern_date not in first:
        raise ValueError("Wrong official game date")
    for label, team in (("HOME", home), ("VISITOR", away)):
        if not re.search(rf"(?im)^\s*{label}:\s*{re.escape(TEAMS[team][2])}\s*\(", first):
            raise ValueError("Wrong ordered NBA scorer team")
    duration = re.findall(r"Game Duration:\s*(\d+):(\d{2})", first)
    if len(duration) != 1 or int(duration[0][1]) >= 60:
        raise ValueError("Missing or ambiguous official duration")
    section = re.search(r"SCORE BY PERIOD\s+1\s+2\s+3\s+4\s+FINAL\s*\n([^\n]+)\n([^\n]+)", first)
    if section is None:
        raise ValueError("Missing exact four-period official result")
    periods = {}
    for side, line, team in zip(("away", "home"), section.groups(), (away, home), strict=True):
        m = re.fullmatch(r"\s*" + re.escape(TEAMS[team][3]) + r"\s+((?:\d+\s+){4}\d+)\s*", line, re.I)
        if not m:
            raise ValueError("Wrong ordered period score line")
        score = [int(v) for v in m[1].split()]
        if sum(score[:4]) != score[4] or score[4] <= 0:
            raise ValueError("Official final and period scores disagree")
        periods[side] = score[:4]
    return int(duration[0][0])*60 + int(duration[0][1]), periods


def espn_clock(payload, pair, periods, duration):
    event = payload["header"]["competitions"]
    if len(event) != 1 or payload.get("wallclockAvailable") is not True:
        raise ValueError("Missing exact ESPN wallclock availability")
    event = event[0]
    status = event["status"]["type"]
    scheduled = timestamp(pair["scheduled_tip_utc"])
    if (event["id"] != pair["event_id"] or timestamp(event["date"]) != scheduled
            or (status["name"], status["state"], status["completed"]) != ("STATUS_FINAL", "post", True)):
        raise ValueError("Wrong ESPN event, schedule or final status")
    sides = {r["homeAway"]: r for r in event["competitors"]}
    if len(event["competitors"]) != 2 or set(sides) != {"home", "away"}:
        raise ValueError("Incorrect ESPN ordered sides")
    for side in ("home", "away"):
        team = sides[side]["team"]
        if (team["abbreviation"], team["id"]) != TEAMS[pair[side]][:2] or int(sides[side]["score"]) != sum(periods[side]):
            raise ValueError("ESPN and NBA official identity or score disagree")
    plays = payload["plays"]
    if len(plays) < 5 or len({p["id"] for p in plays}) != len(plays):
        raise ValueError("Incomplete or duplicated action stream")
    first, last = plays[0], plays[-1]
    # End of game and consecutive preceding terminal period must agree, not a news timestamp.
    terminal = [p for p in plays if p["type"]["id"] == "402"]
    period_end = [p for p in plays if p["type"]["id"] == "412"]
    if ((first["type"]["id"], first["period"]["number"], first["clock"]["displayValue"],
            first["homeScore"], first["awayScore"]) != ("615", 1, "12:00", 0, 0)
            or terminal != [last] or [p["period"]["number"] for p in period_end] != [1, 2, 3, 4]
            or period_end[-1] != plays[-2] or last["period"]["number"] != 4
            or any(p["clock"]["displayValue"] != "0.0" for p in period_end + terminal)):
        raise ValueError("Missing explicit opening jump and terminal period/game markers")
    for index, p in enumerate(period_end, 1):
        if [p["homeScore"], p["awayScore"]] != [sum(periods[k][:index]) for k in ("home", "away")]:
            raise ValueError("ESPN terminal period scores disagree with NBA gamebook")
    score = [sum(periods[k]) for k in ("home", "away")]
    if last["homeScore"] != score[0] or last["awayScore"] != score[1] or score[0] == score[1]:
        raise ValueError("Invalid exact terminal score")
    all_times = [timestamp(p["wallclock"]) for p in plays]
    tip, end = all_times[0], all_times[-1]
    markers = [tip, *[timestamp(p["wallclock"]) for p in period_end]]
    if (not scheduled <= tip < end or min(all_times) != tip or max(all_times) != end
            or any(a >= b for a, b in zip(markers, markers[1:]))
            or markers[-1] != end):
        raise ValueError("Invalid publisher wallclock chronology")
    seconds = int((end-tip).total_seconds())
    if seconds//60 != duration:
        raise ValueError("ESPN elapsed clock and official whole-minute duration disagree")
    return dict(espn_first_jump_wallclock=tip.isoformat(), espn_end_game_wallclock=end.isoformat(),
                observed_elapsed_seconds=seconds, nba_duration_minutes=duration,
                period_end_wallclocks=[x.isoformat() for x in markers[1:]],
                wallclock_reorderings=sum(a>b for a,b in zip(all_times,all_times[1:])),
                score=score, actions=len(plays), official_nba_absolute_clock_verified=False)


def metrics(rows, field):
    values = [(r[field], int(r["score"][0] > r["score"][1])) for r in rows]
    if not values or any(not math.isfinite(p) or not 0 <= p <= 1 for p, _ in values):
        raise ValueError("Invalid paired probabilities")
    n = len(values)
    hits = sum((p >= .5) == y for p,y in values)
    return dict(n=n, correct=hits, accuracy=hits/n, brier=sum((p-y)**2 for p,y in values)/n,
                log_loss=-sum(math.log(max(p if y else 1-p,1e-15)) for p,y in values)/n)


def run(root, captures, manifest):
    records, checks, *_ = load_inputs(root)
    games, cutoff, _ = _basketball_games(records, checks)
    frozen = {}
    for record in records:
        for item in record["forecasts"]:
            f = item["fixture"]
            if f["league"] == "NBA" and f["event_id"] in SLATE:
                key = timestamp(record["recorded_at_utc"]), record["payload_sha256"]
                if f["event_id"] not in frozen or key < frozen[f["event_id"]]:
                    frozen[f["event_id"]] = key
    rows = []
    for pair in subset(manifest):
        event_id = pair["event_id"]
        name, nba_id = SLATE[event_id]
        espn_raw = (captures / f"{event_id}-espn.json").read_bytes()
        espn_at = timestamp((captures / f"{event_id}-espn.utc").read_text(encoding="utf8").strip())
        pdf = captures / f"{name}.pdf"
        pdf_at = timestamp((captures / f"{name}.utc").read_text(encoding="utf8").strip())
        day = "20261221" if int(event_id) < 401910169 else "20261222"
        display_day = "Monday, December 21, 2026" if day == "20261221" else "Tuesday, December 22, 2026"
        text = subprocess.check_output(["pdftotext", "-f", "1", "-l", "1", "-layout", str(pdf), "-"], text=True)
        duration, periods = official_box(text, pair["home"], pair["away"], display_day)
        clock = espn_clock(json.loads(espn_raw), pair, periods, duration)
        matching = [g for g in games if g.league == "NBA" and g.event_id == event_id]
        if len(matching) != 1:
            raise ValueError("Missing canonical settlement")
        g = matching[0]
        end = timestamp(clock["espn_end_game_wallclock"])
        if (g.frozen_at != timestamp(pair["reference_frozen_at"]) or g.start != timestamp(pair["scheduled_tip_utc"])
                or frozen[event_id][1] != pair["reference_sha256"] or g.probabilities[0] != pair["reference_home"]
                or (g.fixture["home"], g.fixture["away"]) != (pair["home"], pair["away"])
                or list(g.final_score) != clock["score"]
                or not g.frozen_at < timestamp(ANCHOR) < g.start <= timestamp(clock["espn_first_jump_wallclock"]) < end
                or not end < g.known_at <= cutoff or not end < min(espn_at, pdf_at)):
            raise ValueError("Native forecast/settlement identity or temporal evidence mismatch")
        rows.append(dict(pair, **clock, official_nba_id=nba_id, official_period_scores=periods,
                         official_gamebook_url=f"https://statsdmz.nba.com/pdfs/{day}/{day}_{name}_book.pdf",
                         official_gamebook_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
                         espn_url=f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={event_id}",
                         espn_sha256=hashlib.sha256(espn_raw).hexdigest(), espn_captured_at=espn_at.isoformat(),
                         gamebook_captured_at=pdf_at.isoformat(), native_settled_at=g.known_at.isoformat()))
    recent = [r for r in rows if int(r["event_id"]) >= 401910169]
    return dict(spec="nba-gamebook-clock-preview-v1", base=BASE, manifest_sha256=MANIFEST,
                research_only=True, strict_cohort_increment=0, native_new_settlements=0,
                pooled=dict(reference=metrics(rows,"reference_home"), candidate=metrics(rows,"candidate_home")),
                dec22_eastern=dict(reference=metrics(recent,"reference_home"), candidate=metrics(recent,"candidate_home")),
                rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("captures", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.captures / "pairs.json").read_text(encoding="utf8"))
    print(json.dumps(run(args.repo, args.captures, manifest), sort_keys=True, indent=2, allow_nan=False))
