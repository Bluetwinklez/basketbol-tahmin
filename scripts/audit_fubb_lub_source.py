"""Offline source audit for FUBB LUB 2026/27; never writes a data snapshot."""

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

COMPETITION = 48785
PHASE = "Clasificatorio LUB 26/27"
UY = ZoneInfo("America/Montevideo")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def kickoff(row):
    local = datetime.fromisoformat(row["matchTime"])
    utc = datetime.fromisoformat(row["matchTimeUTC"])
    require(local.tzinfo is None and utc.tzinfo is None, "unexpected clock format")
    utc = utc.replace(tzinfo=timezone.utc)
    require(local.replace(tzinfo=UY) == utc, "local and UTC clocks disagree")
    require(str(utc.date()) == row["matchDateUTC"], "UTC calendar day mismatch")
    return utc


def audit(feed, table, captured_at):
    require(captured_at.utcoffset() is not None, "capture time lacks offset")
    phases = feed["phases"]
    require(len(phases) == 1 and phases[0]["name"] == PHASE, "unexpected competition phase")
    phase = phases[0]
    teams = [c["competitorId"] for c in phase["teams"]]
    require(len(teams) == len(set(teams)) == 12, "unexpected team roster")
    seen, rows, totals = set(), {}, Counter()
    wins, losses, points_for, points_against = Counter(), Counter(), Counter(), Counter()
    finals = scheduled = 0
    for row in phase["matches"]:
        mid = row["matchId"]
        require(type(mid) is int and mid > 0 and mid not in seen, "empty or duplicate match ID")
        seen.add(mid)
        start = kickoff(row)
        competitors = row["competitors"]
        ids = [c["competitorId"] for c in competitors]
        require(len(ids) == len(set(ids)) == 2 and set(ids) <= set(teams), "invalid matchup")
        scores = [c["scoreString"] for c in competitors]
        status = row["matchStatus"]
        if status == "COMPLETE":
            require(start < captured_at and row["fulltimePlayed"] == 1, "unverified completion")
            require(all(type(v) is str and v.isascii() and v.isdecimal() for v in scores), "missing score")
            hs, aws = map(int, scores)
            require(min(hs, aws) > 0 and hs != aws, "nonstandard final needs review")
            winner = int(aws > hs)
            require([c["resultPlacing"] for c in competitors] == [1 - winner, winner], "winner mismatch")
            wins[ids[winner]] += 1
            losses[ids[1 - winner]] += 1
            totals.update(ids)
            points_for[ids[0]] += hs
            points_for[ids[1]] += aws
            points_against[ids[0]] += aws
            points_against[ids[1]] += hs
            finals += 1
        elif status == "SCHEDULED":
            require(start > captured_at and row["fulltimePlayed"] == 0 and scores == ["", ""], "invalid scheduled game")
            scheduled += 1
        else:
            raise ValueError(f"unsupported match status: {status}")
        rows[mid] = row

    by_day = set()
    for day in phase["days"]:
        for row in day["matches"]:
            mid = row["matchId"]
            require(mid in rows and mid not in by_day and rows[mid] == row, "day index conflicts")
            require(row["matchTime"][:10] == day["day"], "wrong local day index")
            by_day.add(mid)
    require(by_day == seen, "day index is incomplete")

    standings = table["standings_total"]
    require(len(standings) == len(teams) and {r["competitorId"] for r in standings} == set(teams),
            "standings team coverage mismatch")
    for row in standings:
        tid = row["competitorId"]
        require(row["competitionId"] == COMPETITION and row["phaseName"] == PHASE, "foreign standings")
        actual = (row["played"], row["won"], row["lost"], row["scoredFor"], row["scoredAgainst"])
        expected = (totals[tid], wins[tid], losses[tid], points_for[tid], points_against[tid])
        require(actual == expected, f"standings mismatch for team {tid}")
    return {"teams": len(teams), "finals": finals, "scheduled": scheduled, "fixtures": len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("standings", type=Path)
    parser.add_argument("--captured-at", required=True, type=datetime.fromisoformat)
    args = parser.parse_args()
    result = audit(
        json.loads(args.fixtures.read_text(encoding="utf8")),
        json.loads(args.standings.read_text(encoding="utf8")),
        args.captured_at,
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
