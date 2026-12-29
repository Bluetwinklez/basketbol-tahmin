import copy

import pytest

from scripts.confirm_nba_venue_clock import confirmed_clock


@pytest.fixture
def exact_pair():
    scheduled = "2026-12-18T02:00:00Z"
    start = "2026-12-18T02:10:44Z"
    end = "2026-12-18T04:26:22Z"
    header = dict(gameId="0020000000", gameStatus=3, gameStatusText="Final",
                  actualStartTimeUTC=start, actualEndTimeUTC=end, gameTimeUTC=scheduled,
                  homeTeam=dict(teamTricode="AAA", score=105), awayTeam=dict(teamTricode="BBB", score=108))
    game = dict(id="123", date=scheduled, status={"type": dict(completed=True, name="STATUS_FINAL")},
                competitors=[dict(homeAway="home", team=dict(abbreviation="AAA"), score="105"),
                             dict(homeAway="away", team=dict(abbreviation="BBB"), score="108")])
    espn = {"header": {"competitions": [game]},
            "plays": [dict(type=dict(text="Jumpball"), wallclock=start),
                      dict(type=dict(text="End Game"), wallclock=end, homeScore=105, awayScore=108)]}
    return header, espn


def confirm(pair):
    return confirmed_clock(*pair, nba_id="0020000000", espn_id="123", home="AAA", away="BBB",
                           captured="2026-12-18T05:00:00Z")


def test_corroborates_exact_pair(exact_pair):
    result = confirm(exact_pair)
    assert result["score"] == [105, 108]
    assert result["actual_end_utc"] == "2026-12-18T04:26:22Z"


@pytest.mark.parametrize("mutation", ["stale_header", "missing_tip", "missing_end", "wrong_teams",
                                     "wrong_play", "wrong_score", "different_end", "future_clock", "wrong_id"])
def test_rejects_unverified_final(exact_pair, mutation):
    header, espn = copy.deepcopy(exact_pair)
    if mutation == "stale_header":
        header["gameStatus"] = 2
    elif mutation == "missing_tip":
        header["actualStartTimeUTC"] = None
    elif mutation == "missing_end":
        header["actualEndTimeUTC"] = None
    elif mutation == "wrong_teams":
        espn["header"]["competitions"][0]["competitors"][0]["team"]["abbreviation"] = "BBB"
    elif mutation == "wrong_play":
        espn["plays"][-1]["type"]["text"] = "End Period"
    elif mutation == "wrong_score":
        espn["plays"][-1]["awayScore"] = 109
    elif mutation == "different_end":
        espn["plays"][-1]["wallclock"] = "2026-12-18T04:26:23Z"
    elif mutation == "future_clock":
        header["actualEndTimeUTC"] = "2026-12-18T06:00:00Z"
    else:
        header["gameId"] = "0020000001"
    with pytest.raises(ValueError):
        confirm((header, espn))
