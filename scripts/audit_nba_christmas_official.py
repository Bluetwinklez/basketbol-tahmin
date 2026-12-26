"""Audit official NBA website terminal minutes against frozen Christmas pilot."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bbtahmin.quality import timestamp

RECEIPT = "41f4ceed0c31e5034e2481d8f7c74d121ad99931ac0ff18033b063690bccd69b"
IDS = {str(401909097+i): f"00226000{10+i:02d}" for i in range(5)}
TEAMS = {
    "NYK": ("18", "NY", 1610612752), "SAS": ("24", "SA", 1610612759),
    "BOS": ("2", "BOS", 1610612738), "MIA": ("14", "MIA", 1610612748),
    "LAL": ("13", "LAL", 1610612747), "PHI": ("20", "PHI", 1610612755),
    "MIN": ("16", "MIN", 1610612750), "OKC": ("25", "OKC", 1610612760),
    "GSW": ("9", "GS", 1610612744), "DEN": ("7", "DEN", 1610612743),
}
ZONES = {"EST": -5, "EDT": -4, "CST": -6, "CDT": -5,
         "MST": -7, "MDT": -6, "PST": -8, "PDT": -7}
NEXT = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)


def minute_match(description, actual):
    """A printed minute corroborates a second-resolution observation, not its exact second."""
    match = re.fullmatch(r"(?:Start|End) of .+ \((\d{1,2}:\d{2} [AP]M) ([A-Z]{3})\)", description)
    if not match or match[2] not in ZONES:
        raise ValueError("Missing explicit NBA minute and timezone")
    zone = timezone(timedelta(hours=ZONES[match[2]]))
    day = actual.tz_convert(zone).date()
    hm = datetime.strptime(match[1], "%I:%M %p").time()
    candidates = [timestamp(datetime.combine(day + timedelta(days=i), hm, tzinfo=zone)) for i in (-1, 0, 1)]
    nearby = [v for v in candidates if abs((v-actual).total_seconds()) < 60]
    if len(nearby) != 1:
        raise ValueError("NBA reported minute does not corroborate ESPN wallclock")
    return nearby[0].isoformat(), abs((nearby[0]-actual).total_seconds())


def espn_event(event, row):
    if (event["id"] != row["event_id"] or timestamp(event["date"]) != timestamp(row["start_utc"])):
        raise ValueError("Wrong ESPN event or start")
    teams = {x["homeAway"]: x for x in event["competitors"]}
    if set(teams) != {"home", "away"} or len(event["competitors"]) != 2:
        raise ValueError("Ambiguous ordered sides")
    for side, team in teams.items():
        if (team["team"]["id"], team["team"]["abbreviation"]) != TEAMS[row[side]][:2]:
            raise ValueError("Wrong ESPN team")
    return teams


def verify(row, official, espn, board_event, board_at, official_at, espn_at, freeze):
    matches = NEXT.findall(official.decode("utf8"))
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous official game payload")
    page = json.loads(matches[0])["props"]["pageProps"]
    game, pbp = page["game"], page["playByPlay"]
    nba_id = IDS[row["event_id"]]
    tip = timestamp(row["start_utc"])
    if (game["gameId"] != nba_id or pbp["gameId"] != nba_id or
            timestamp(game["gameTimeUTC"]) != tip or game["gameStatus"] != 3 or
            game["gameStatusText"] != "Final" or game["gameClock"] != "PT00M00.00S"):
        raise ValueError("Not the exact official NBA final")
    n = game["period"]
    if type(n) is not int or not 4 <= n <= 10:
        raise ValueError("Invalid final period count")
    scores, cumulative = {}, {}
    for side in ("home", "away"):
        t = game[side+"Team"]
        if (t["teamTricode"], t["teamId"], game[side+"TeamId"]) != (row[side], TEAMS[row[side]][2], TEAMS[row[side]][2]):
            raise ValueError("Wrong official ordered team")
        periods = t["periods"]
        if [x["period"] for x in periods] != list(range(1,n+1)):
            raise ValueError("Missing official periods")
        running = 0
        cumulative[side] = []
        for period in periods:
            running += period["score"]
            cumulative[side].append(running)
        scores[side] = t["score"]
        if running != scores[side]:
            raise ValueError("Official period totals disagree")
    if scores["home"] == scores["away"]:
        raise ValueError("Tied final")
    summary, = espn["header"]["competitions"]
    for event in (board_event, summary):
        teams = espn_event(event, row)
        state = event["status"]["type"]
        if (state["state"], state["name"], state["completed"]) != ("post", "STATUS_FINAL", True) or any(int(teams[k]["score"]) != scores[k] for k in scores):
            raise ValueError("ESPN official final disagreement")
    if summary.get("wallclockAvailable") is not True:
        raise ValueError("No ESPN wallclock")
    nba_actions, espn_actions = pbp["actions"], espn["plays"]
    if len({x["actionId"] for x in nba_actions}) != len(nba_actions) or len({x["id"] for x in espn_actions}) != len(espn_actions):
        raise ValueError("Duplicate actions")
    starts = [x for x in nba_actions if x["actionType"] == "period" and x["subType"] == "start" and x["period"] == 1]
    nba_ends = [x for x in nba_actions if x["actionType"] == "period" and x["subType"] == "end"]
    espn_ends = [x for x in espn_actions if x["type"]["id"] == "412"]
    final = [x for x in espn_actions if x["type"]["id"] == "402"]
    first = espn_actions[0]
    if (starts != [nba_actions[0]] or nba_ends[-1:] != [nba_actions[-1]]
            or [x["period"] for x in nba_ends] != list(range(1,n+1))
            or [x["period"]["number"] for x in espn_ends] != list(range(1,n+1))
            or final != [espn_actions[-1]] or espn_ends[-1] != espn_actions[-2]
            or final[0]["period"]["number"] != n or final[0]["clock"]["displayValue"] != "0.0"
            or (first["type"]["id"], first["period"]["number"], first["clock"]["displayValue"]) != ("615", 1, "12:00")
            or starts[0]["clock"] != "PT12M00.00S"):
        raise ValueError("Missing official or ESPN terminal markers")
    if any(int(starts[0][k]) != 0 or int(first[k.replace("scoreHome","homeScore").replace("scoreAway","awayScore")]) != 0 for k in ("scoreHome","scoreAway")):
        raise ValueError("Nonzero start")
    if [final[0]["homeScore"], final[0]["awayScore"]] != [scores["home"], scores["away"]]:
        raise ValueError("Wrong ESPN final marker score")
    for i,(a,b) in enumerate(zip(nba_ends, espn_ends, strict=True)):
        target = [cumulative[k][i] for k in ("home", "away")]
        if ([int(a["scoreHome"]),int(a["scoreAway"])] != target or [b["homeScore"],b["awayScore"]] != target
                or a["clock"] != "PT00M00.00S" or b["clock"]["displayValue"] != "0.0"):
            raise ValueError("Period score or clock disagreement")
    times = [timestamp(x["wallclock"]) for x in espn_actions]
    markers = [times[0], *[timestamp(x["wallclock"]) for x in espn_ends]]
    if (not timestamp(freeze) < tip <= markers[0] < markers[-1] <= min(board_at, official_at, espn_at)
            or min(times) != markers[0] or max(times) != markers[-1] or times[-1] != markers[-1]
            or any(a>=b for a,b in zip(markers,markers[1:]))):
        raise ValueError("Invalid observation chronology")
    corroboration = [dict(nba_minute=minute, espn_wallclock=t.isoformat(), absolute_difference_seconds=delta)
                     for a,t in zip(starts+nba_ends,markers,strict=True) for minute,delta in [minute_match(a["description"],t)]]
    return dict(status="verified_official_minute", nba_id=nba_id, score=scores, official_duration=game["duration"],
                period_scores=cumulative, corroboration=corroboration, independent_exact_seconds=False,
                home_win_probabilities=row["home_win_probabilities"])


def metric(rows, arm):
    values = [(r["home_win_probabilities"][arm], int(r["score"]["home"] > r["score"]["away"])) for r in rows]
    if any(not 0 < p < 1 or not math.isfinite(p) for p,_ in values):
        raise ValueError("Invalid locked probability")
    n = len(values)
    correct = sum((p>=.5)==bool(y) for p,y in values)
    return dict(n=n, correct=correct, accuracy=correct/n, brier=sum((p-y)**2 for p,y in values)/n,
                log_loss=-sum(math.log(p if y else 1-p) for p,y in values)/n)


def run(receipt, captures):
    raw = receipt.read_bytes()
    if hashlib.sha256(raw).hexdigest() != RECEIPT:
        raise ValueError("Wrong frozen #311 receipt")
    freeze = json.loads(raw)
    board_raw = (captures/"espn.json").read_bytes()
    board_at = timestamp((captures/"espn.utc").read_text(encoding="utf8").strip())
    events = json.loads(board_raw)["events"]
    lookup = {e["id"]: e for e in events}
    if len(events)!=5 or lookup.keys()!=IDS.keys():
        raise ValueError("Incomplete or duplicated fixed slate")
    results = []
    for row in freeze["rows"]:
        event = lookup[row["event_id"]]
        c, = event["competitions"]
        espn_event(c,row)
        stub = {k:row[k] for k in ("event_id","home","away","start_utc")}
        state = c["status"]["type"]
        if (state["state"],state["name"],state["completed"]) != ("post","STATUS_FINAL",True):
            results.append(dict(stub,status="not_final",source_status=state["name"]))
            continue
        nba_id = IDS[row["event_id"]]
        paths = [captures/f"{nba_id}-official.html", captures/f"{row['event_id']}-espn.json"]
        if any(not p.exists() or not p.stat().st_size for p in paths):
            results.append(dict(stub,status="official_or_summary_missing"))
            continue
        times = [timestamp(p.with_suffix(".utc").read_text(encoding="utf8").strip()) for p in paths]
        body = [p.read_bytes() for p in paths]
        try:
            evidence = verify(row,body[0],json.loads(body[1]),c,board_at,*times,freeze["recorded_at_utc"])
        except (ValueError,KeyError,IndexError) as exc:
            results.append(dict(stub,status="evidence_rejected",reason=str(exc)))
            continue
        results.append(dict(stub,**evidence,source_sha256=[hashlib.sha256(b).hexdigest() for b in body],
                            source_captured_utc=[t.isoformat() for t in times]))
    settled = [r for r in results if r["status"]=="verified_official_minute"]
    return dict(spec="nba-christmas-official-minute-v1",receipt_sha256=RECEIPT,
                board_captured_utc=board_at.isoformat(),board_sha256=hashlib.sha256(board_raw).hexdigest(),
                verified=len(settled),total=5,rows=results,
                all_five_metrics={a:metric(settled,a) for a in ("base","rotation")} if len(settled)==5 else None,
                model_changed=False,strict_second_cohort_changed=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt",type=Path)
    parser.add_argument("captures",type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.receipt,args.captures),indent=2,sort_keys=True,allow_nan=False))
