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
