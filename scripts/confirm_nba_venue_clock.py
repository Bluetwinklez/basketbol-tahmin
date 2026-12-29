"""Cross-check NBA exact clocks against the ESPN game play-by-play."""
from scripts.score_nba_venue_pairs import clock


def confirmed_clock(header, espn, *, nba_id, espn_id, home, away, captured):
    """Return score and actual timestamps, rejecting partial or conflicting finals."""
    game = espn["header"]["competitions"][0]
    if (header["gameId"] != nba_id or str(game["id"]) != espn_id
            or header["gameStatus"] != 3 or header["gameStatusText"] != "Final"
            or game["status"]["type"]["completed"] is not True
            or game["status"]["type"]["name"] != "STATUS_FINAL"):
        raise ValueError("Unconfirmed game identity or final status")
    if not header.get("actualStartTimeUTC") or not header.get("actualEndTimeUTC"):
        raise ValueError("Missing official actual clocks")
    start, end = (clock(header[k]) for k in ("actualStartTimeUTC", "actualEndTimeUTC"))
    scheduled = clock(header["gameTimeUTC"])
    if clock(game["date"]) != scheduled or not scheduled <= start < end <= clock(captured):
        raise ValueError("Inconsistent NBA schedule or clock sequence")
    sides = {c["homeAway"]: c for c in game["competitors"]}
    if len(game["competitors"]) != 2 or set(sides) != {"home", "away"}:
        raise ValueError("Unexpected ESPN team sides")
    score = []
    for side, team in (("home", home), ("away", away)):
        official = header[f"{side}Team"]
        corroboration = sides[side]
        if (official["teamTricode"] != team or corroboration["team"]["abbreviation"] != team
                or type(official["score"]) is not int or int(corroboration["score"]) != official["score"]):
            raise ValueError("NBA and ESPN teams or scores differ")
        score.append(official["score"])
    plays = espn["plays"]
    if not plays:
        raise ValueError("Missing ESPN clock evidence")
    first, last = plays[0], plays[-1]
    if (first["type"]["text"] != "Jumpball" or last["type"]["text"] != "End Game"
            or clock(first["wallclock"]) != start or clock(last["wallclock"]) != end
            or [last["homeScore"], last["awayScore"]] != score):
        raise ValueError("ESPN opening or final play does not corroborate official clock")
    return dict(score=score, scheduled_tip_utc=header["gameTimeUTC"],
                actual_tip_utc=header["actualStartTimeUTC"], actual_end_utc=header["actualEndTimeUTC"])
