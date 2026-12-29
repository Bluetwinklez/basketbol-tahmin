"""Score one exact KBL venue-pilot pair without changing the live ledger."""
from datetime import datetime, timedelta
import hashlib
import json
from math import log
from zoneinfo import ZoneInfo

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PUBLIC_AT = datetime.fromisoformat("2026-12-17T04:55:24+00:00")
KST = ZoneInfo("Asia/Seoul")
UTC = ZoneInfo("UTC")


def utc(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() != timedelta(0):
        raise ValueError("UTC offset required")
    return stamp


def kst_clock(day, hhmm):
    return datetime.strptime(day + hhmm, "%Y%m%d%H%M").replace(tzinfo=KST)


def score_pair(manifest, event_id, board, detail, settlement, captured_at):
    data = dict(manifest)
    recorded_hash = data.pop("payload_sha256")
    body = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if recorded_hash != MANIFEST or hashlib.sha256(body).hexdigest() != MANIFEST:
        raise ValueError("Preregistration mismatch")
    rows = [r for r in data["rows"] if r["league"] == "KBL" and r["event_id"] == event_id]
    if len(rows) != 1:
        raise ValueError("Unknown or ambiguous pair")
    return corroborate(rows[0], board, detail, settlement, captured_at)


def corroborate(row, board, detail, settlement, captured_at):
    game = detail["game"]
    key = row["event_id"].removeprefix("KBL_")
    entries = [r for r in board if r["gmkey"] == key]
    if len(entries) != 1:
        raise ValueError("Missing or duplicate official game")
    listing, = entries
    identity = ("gmkey", "gameDate", "gameStart", "gameEnd", "tcodeH", "tcodeA")
    if any(game[k] != listing[k] for k in identity) or any(
            x["isStarted"] != 1 or x["isEnded"] != 1 for x in (game, listing)):
        raise ValueError("KBL sources disagree or game not final")
    day, = {listing["gameDate"], game["gameDate"]}
    midnight = datetime.strptime(day, "%Y%m%d").replace(tzinfo=KST)
    start = kst_clock(day, game["gameStart"])
    end = kst_clock(day, game["gameEnd"])
    captures = [utc(settlement["captured_at"]), utc(captured_at)]
    if (not utc(row["reference_frozen_at"]) < PUBLIC_AT < midnight
            or not midnight <= start < end <= min(captures)
            or start != utc(row["scheduled_tip_utc"])):
        raise ValueError("No safe official-date/pregame/final chain")
    if settlement["reference_sha256"] != row["reference_sha256"]:
        raise ValueError("Production reference does not match the preregistration")
    if settlement["event_id"] != row["event_id"] or settlement["status"] != "final":
        raise ValueError("Settlement is not the exact final")
    scores = []
    for side, suffix in (("home", "H"), ("away", "A")):
        code, total = listing[f"tcode{suffix}"], listing[f"score{suffix}"]
        stats = detail["teamrecords"][side]
        quarters = [stats[f"scoreq{i}"] for i in range(1, 5)] + stats["scoreeq"]
        if (detail["teams"][side]["tcode"] != code
                or row[side] != f"KBL_{code}" or settlement[side] != row[side]
                or type(total) is not int or total <= 0
                or any(type(s) is not int or s < 0 for s in quarters)
                or sum(quarters) != total or settlement[f"actual_{side}"] != total):
            raise ValueError("Ordered teams or score do not match")
        scores.append(total)
    if scores[0] == scores[1]:
        raise ValueError("Tied final")
    home_won = scores[0] > scores[1]

    def metrics(p):
        return dict(prob_home=p, correct=int((p >= .5) == home_won),
                    brier=(p - home_won) ** 2,
                    log_loss=-log(max(1e-15, p if home_won else 1 - p)))

    return dict(event_id=row["event_id"], score=scores, league="KBL",
                verified_korean_game_date=day, scheduled_tip_utc=start.astimezone(UTC).isoformat(),
                official_reported_end_minute_utc=end.astimezone(UTC).isoformat(),
                exact_actual_tip_not_asserted=True, reference_sha256=row["reference_sha256"],
                already_in_main_ledger=True, reference=metrics(row["reference_home"]),
                candidate=metrics(row["candidate_home"]), prior_same_league=row["prior_same_league"])


EVENT = "KBL_S49G01N112"
BASE = "03dc8c3848649097898a5d827d3e0f7364685f9a"
PRIOR_HASH = "fe2dd98d2da3a61ab37d57c0b5b7d11cbed3e2115b0cc3deb4973647c1ae2c95"
LEDGER = "data/basketball_ledger/check_20261223T142659355345Z.json"


def validated_slate(board, detail):
    slate = [g for g in board if g["seasonGrade"] == 1 and g["gameCode"] == "01"]
    if ([g["gmkey"] for g in slate] != [EVENT.removeprefix("KBL_")]
            or any(g["playingQuarter"] != "X" for g in [*slate, detail["game"]])):
        raise ValueError("Wrong slate or nonterminal game")
    h, a = ([t[f"scoreq{i}"] for i in range(1,5)] + t["scoreeq"]
            for t in (detail["teamrecords"]["home"], detail["teamrecords"]["away"]))
    if (len(h) != len(a) or len(h) < 4 or any(type(x) is not int or x < 0 for x in h+a)
            or any(sum(h[:p]) != sum(a[:p]) for p in range(4,len(h))) or sum(h) == sum(a)):
        raise ValueError("Invalid regulation/overtime scores")
    return len(h)-4


def settlement_for(check, row):
    matches = [g | {"reference_sha256": batch["forecast_sha256"], "record": batch["record"]}
               for batch in check["settlements"] if batch["forecast_sha256"] == row["reference_sha256"]
               for g in batch["games"] if g["event_id"] == row["event_id"]]
    if len(matches) != 1 or matches[0]["status"] != "final":
        raise ValueError("Missing or ambiguous exact frozen settlement")
    return matches[0]


def extend(prior, result):
    if prior["manifest_sha256"] != MANIFEST or prior["n_registered"] != 114:
        raise ValueError("Wrong research checkpoint")
    if any(prior["epoch"][arm]["n"] != 44 for arm in ("reference","candidate")):
        raise ValueError("Wrong research denominator")
    return {arm: dict(n=45,correct=prior["epoch"][arm]["correct"]+result[arm]["correct"],
                      **{k:(44*prior["epoch"][arm][k]+result[arm][k])/45 for k in ("brier","log_loss")})
            for arm in ("reference","candidate")}


def replay(root, capture):
    from bbtahmin.check_delta import CheckReader
    from bbtahmin.prospective import verify

    def read(path):
        return json.loads(path.read_bytes())

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    manifest = read(capture/"pairs.json")
    row, = [r for r in manifest["rows"] if r["event_id"] == EVENT]
    prior_path = capture/"prior.json"
    if sha(prior_path) != PRIOR_HASH:
        raise ValueError("Wrong prior receipt")
    prior = read(prior_path)
    board_path, detail_path = capture/"board.json",capture/"detail.json"
    board,detail = read(board_path),read(detail_path)
    overtime = validated_slate(board,detail)
    ledger_path = root/LEDGER
    ledger = CheckReader().read(ledger_path)
    settlement = settlement_for(ledger,row)
    record_path = root/settlement["record"]
    record = read(record_path)
    verify(record)
    entries = [x for x in record["forecasts"] if x["fixture"]["event_id"] == EVENT]
    if (record["payload_sha256"] != row["reference_sha256"] or len(entries) != 1
            or record["recorded_at_utc"] != row["reference_frozen_at"]
            or entries[0]["prediction"]["ev_kazanir"] != row["reference_home"]
            or any(entries[0]["fixture"][field] != row[field] for field in ("home","away"))
            or utc(entries[0]["fixture"]["start_utc"]) != utc(row["scheduled_tip_utc"])):
        raise ValueError("Immutable reference does not match pair")
    stamps = {name:(capture/f"{name}.utc").read_text(encoding="utf8").strip() for name in ("board","detail")}
    result = score_pair(manifest, EVENT, board, detail, settlement, min(stamps.values(),key=utc))
    if (int(settlement["winner_correct"]) != result["reference"]["correct"]
            or any(abs(settlement[k]-result["reference"][k]) > 1e-12 for k in ("brier","log_loss"))):
        raise ValueError("Reference does not equal production settlement")
    sports = read(root/"docs/kanit/live_scorecard/scorecard.json")["sports"]
    return dict(main=BASE,research_only=True,n_registered=114,manifest_sha256=MANIFEST,
                ledger_sha256=sha(ledger_path),prior_sha256=PRIOR_HASH,board_sha256=sha(board_path),
                detail_sha256=sha(detail_path),source_captures=stamps,
                board_url="https://api.kbl.or.kr/match/list?fromDate=20261223&toDate=20261223&seasonGrade=1",
                detail_url=row["fixture_source"],ledger_capture=settlement["captured_at"],
                overtime_periods=overtime,match=result,epoch=extend(prior,result),
                published={k:v["total"]["model"] for k,v in sports.items()})


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo",type=Path)
    p.add_argument("capture",type=Path)
    args=p.parse_args()
    print(json.dumps(replay(args.repo,args.capture),indent=2,allow_nan=False))
