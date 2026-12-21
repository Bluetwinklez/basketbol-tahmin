"""Verify the December 19–20 frozen TR1 pending slice without settling production."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
from math import isclose, log
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from bbtahmin.football.daily import digest
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, settlement_finals

ZONE = ZoneInfo("Europe/Istanbul")
DAYS = {"2026-12-19", "2026-12-20"}
CLASSES = ("home", "draw", "away")
BOARD = "https://www.tff.org/Default.aspx?macId=156982&pageId=198"
IDENTITIES = {
    "401888218": ("317921", "İSTANBUL BAŞAKŞEHİR FK", "ERZURUMSPOR FK"),
    "401888215": ("317926", "BEŞİKTAŞ A.Ş.", "ÇAYKUR RİZESPOR A.Ş."),
    "401888214": ("317927", "SAMSUNSPOR A.Ş.", "GAZİANTEP FUTBOL KULÜBÜ A.Ş."),
    "401888362": ("317923", "GENÇLERBİRLİĞİ", "ARCA ÇORUM FK"),
}


def tff_result(html, match_id, home, away):
    board = BeautifulSoup(html, "html.parser")
    matches = []
    for tr in board.find_all("tr"):
        a = tr.find("a", href=re.compile(rf"pageId=29&macId={match_id}$"))
        if not a:
            continue
        cells = [x.get_text(" ", strip=True) for x in tr.find_all("td", recursive=False)]
        if len(cells) != 5:
            continue
        matches.append(cells)
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous adult TFF match")
    start, h, score, a, _ = matches[0]
    if (h, a) != (home, away):
        raise ValueError("TFF ordered team mismatch")
    published = re.fullmatch(r"(\d+)\s*-\s*(\d+)", score)
    if not published:
        raise ValueError("TFF result not available")
    return datetime.strptime(start, "%d.%m.%Y %H:%M").replace(tzinfo=ZONE), tuple(map(int, published.groups()))


def verify(row, frozen, tff, espn, captures):
    body = dict(frozen)
    checksum = body.pop("payload_sha256")
    fixture = row["fixture"]
    identity = fixture["independent_fixture"]
    key = identity["provider_event_id"]
    start = datetime.fromisoformat(fixture["verified_start_utc"])
    recorded = datetime.fromisoformat(row["recorded_at_utc"])
    if (frozen["spec"] != "football-prospective-v1" or digest(body) != checksum
            or row["status"] != "pending" or row.get("fixture_review")
            or any(body[k] != row[k] for k in ("fixture", "recorded_at_utc", "prediction"))
            or not recorded < start < min(captures) or tff[0] != start):
        raise ValueError("Frozen identity, status or chronology mismatch")
    competition, = espn["header"]["competitions"]
    status = competition["status"]["type"]
    teams = {t["homeAway"]: t for t in competition["competitors"]}
    if (len(competition["competitors"]) != 2 or set(teams) != {"home", "away"}
            or competition["id"] != key or datetime.fromisoformat(competition["date"]) != start
            or status["name"] != "STATUS_FULL_TIME" or status["completed"] is not True
            or any(str(teams[s]["id"]) != str(identity[f"provider_{s}_id"]) for s in ("home", "away"))
            or tuple(int(teams[s]["score"]) for s in ("home", "away")) != tff[1]):
        raise ValueError("ESPN identity or regulation final does not agree")
    p = frozen["prediction"]["probabilities"]
    if set(p) != set(CLASSES) or any(not 0 <= v <= 1 for v in p.values()) or not isclose(sum(p.values()), 1):
        raise ValueError("Invalid frozen probabilities")
    h, a = tff[1]
    actual = "home" if h > a else "away" if h < a else "draw"
    pick = max(CLASSES, key=p.__getitem__)
    return dict(event_id=fixture["event_id"], provider_id=key, scheduled_start=start.isoformat(),
                source_home=fixture["home"], source_away=fixture["away"], recorded_at=recorded.isoformat(),
                frozen_sha256=checksum, lead_minutes=(start-recorded)/timedelta(minutes=1),
                score=tff[1], probabilities=p, pick=pick, actual=actual, correct=pick == actual,
                brier=sum((p[k]-(k == actual))**2 for k in CLASSES), log_loss=-log(max(p[actual], 1e-15)))


def metrics(rows):
    n = len(rows)
    return dict(n=n, correct=sum(r["correct"] for r in rows),
                actual_draws=sum(r["actual"] == "draw" for r in rows), accuracy=sum(r["correct"] for r in rows)/n,
                **{k: sum(r[k] for r in rows)/n for k in ("brier", "log_loss")})


def run(root, captures, base):
    ledger = root / "data/football_ledger"
    raw_daily = (ledger / "latest.json").read_bytes()
    daily = json.loads(raw_daily)
    subset = [r for r in daily["forecasts"] if r["status"] == "pending" and r["fixture"]["league"] == "TR1"
              and r["fixture"].get("verified_start_utc", "")[:10] in DAYS]
    if len(subset) != len(IDENTITIES) or {r["fixture"]["independent_fixture"]["provider_event_id"]
                                         for r in subset} != set(IDENTITIES):
        raise ValueError("Pending date slice changed")
    evidence_path = root / "data/football_fixture_checks/settlement_finals.json"
    published = datetime.fromisoformat(daily["checked_at_utc"])
    finals = {f["provider_event_id"]: f for f in settlement_finals(
        read_settlement_evidence(evidence_path), now=published) if f["league"] == "TR1"}
    board = (captures / "tff-board.html").read_bytes()
    btime = datetime.fromisoformat((captures/"tff.utc").read_text(encoding="utf8").strip())
    rows = []
    for row in subset:
        key = row["fixture"]["independent_fixture"]["provider_event_id"]
        match_id, home, away = IDENTITIES[key]
        raw = (captures / f"{key}.json").read_bytes()
        etime = datetime.fromisoformat((captures/f"{key}.utc").read_text(encoding="utf8").strip())
        event_id = row["fixture"]["event_id"]
        forecast = json.loads((ledger/"forecasts"/f"{event_id}.json").read_bytes())
        m = verify(row, forecast, tff_result(board, match_id, home, away), json.loads(raw), (btime, etime))
        prior = finals.get(key)
        if prior and ((prior["home_score"], prior["away_score"]) != tuple(m["score"])
                      or datetime.fromisoformat(prior["start_utc"]) != datetime.fromisoformat(m["scheduled_start"])
                      or any(prior[s] != row["fixture"][s] for s in ("home", "away"))
                      or prior["event_id"] != event_id):
            raise ValueError("Pinned independent final conflicts with the new verification")
        rows.append(dict(m, prior_independent_final_utc=prior["captured_at"] if prior else None, tff_detail=f"https://www.tff.org/Default.aspx?pageId=29&macId={match_id}",
                         espn_final=f"https://www.espn.com/soccer/game/_/gameId/{key}",
                         espn_sha256=sha256(raw).hexdigest(), espn_captured_at=etime.isoformat()))
    rows.sort(key=lambda r: r["scheduled_start"])
    return dict(base=base, research_only=True, board_url=BOARD, board_sha256=sha256(board).hexdigest(),
                pinned_report_sha256=sha256(raw_daily).hexdigest(), board_captured_at=btime.isoformat(),
                pinned_evidence_sha256=sha256(evidence_path.read_bytes()).hexdigest(),
                already_known_independently=sum(r["prior_independent_final_utc"] is not None for r in rows),
                pinned_report_checked_at=daily["checked_at_utc"], rows=rows, new_slice=metrics(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("captures", type=Path)
    p.add_argument("base")
    a = p.parse_args()
    print(json.dumps(run(a.root, a.captures, a.base), sort_keys=True, indent=2, allow_nan=False))
