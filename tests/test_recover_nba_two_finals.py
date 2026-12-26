"""Negative controls for the dual-provider exact-ID settlement."""

import pytest

from scripts.recover_nba_two_finals import merge

TIP = "2026-12-17T00:00:00Z"
ACTUAL = "2026-12-17T00:10:58Z"
END = "2026-12-17T02:28:41Z"
CAPTURED = "2026-12-17T11:04:00Z"
ID = "0022600372"


def sample():
    game = dict(gameId=ID, gameStatus=3, gameTimeUTC=TIP,
                homeTeam=dict(teamTricode="ORL", score=112),
                awayTeam=dict(teamTricode="CLE", score=130))
    end = dict(gameId=ID, gameStatus=3, actualStartTimeUTC=ACTUAL, actualEndTimeUTC=END)
    page = dict(game=game, blueprintReport=dict(game_header=end))
    final = dict(home="ORL", away="CLE", start_utc=TIP, home_score=112, away_score=130)
    return final, page, end


def test_actual_tip_not_advertised_tip():
    final, page, _ = sample()
    result = merge(final, page, ID, "https://www.nba.com", final, "2026-12-10T00:00:00Z", CAPTURED)
    assert result["start_utc"].startswith(ACTUAL[:-1])
    assert result["scheduled_tip_utc"].startswith(TIP[:-1])


@pytest.mark.parametrize("corruption", ["id", "teams", "score", "schedule", "late_freeze", "no_end", "live"])
def test_fails_closed_for_mismatched_fact(corruption):
    final, page, header = sample()
    frozen = "2026-12-10T00:00:00Z"
    fixture = final.copy()
    if corruption == "id":
        header["gameId"] = "0022600374"
    elif corruption == "teams":
        fixture["home"], fixture["away"] = fixture["away"], fixture["home"]
    elif corruption == "score":
        final["home_score"] += 1
    elif corruption == "schedule":
        fixture["start_utc"] = ACTUAL
    elif corruption == "late_freeze":
        frozen = ACTUAL
    elif corruption == "no_end":
        del header["actualEndTimeUTC"]
    else:
        page["game"]["gameStatus"] = 2
    with pytest.raises((ValueError, KeyError)):
        merge(final, page, ID, "https://www.nba.com", fixture, frozen, CAPTURED)
