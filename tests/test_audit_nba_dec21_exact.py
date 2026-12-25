from copy import deepcopy

import pytest

from scripts.audit_nba_dec21_exact import nba_action_times, official_score, seconds

SCORE = [108, 119]
ACTIONS = [
    {"actionType": "period", "subType": "start", "period": 1, "clock": "PT12M00.00S",
     "timeActual": "2026-12-19T23:10:12.014Z"},
    {"actionType": "jumpball", "period": 1, "timeActual": "2026-12-19T23:10:12.024Z"},
    {"actionType": "game", "subType": "end", "period": 5, "clock": "PT00M00.00S",
     "timeActual": "2026-12-20T01:37:58.102Z", "scoreHome": "108", "scoreAway": "119"},
]


def test_exact_official_actions_can_corroborate_to_shared_precision():
    start, end = nba_action_times(ACTIONS, 5, SCORE)
    assert seconds(start) == seconds("2026-12-19T23:10:12Z")
    assert seconds(end) == seconds("2026-12-20T01:37:58Z")
    assert seconds(end) != seconds("2026-12-20T01:37:59Z")


def test_rounded_description_and_absent_time_never_count():
    actions = deepcopy(ACTIONS)
    actions[-1].pop("timeActual")
    actions[-1]["description"] = "End of 1st OT (8:38 PM EST)"
    assert nba_action_times(actions, 5, SCORE) is None


@pytest.mark.parametrize("changes", [
    {"actionType": "period"}, {"clock": "PT00M01.00S"},
    {"period": 4}, {"scoreAway": "118"}, {"timeActual": "2026-12-19T22:00:00Z"},
])
def test_wrong_terminal_markers_fail_closed(changes):
    actions = deepcopy(ACTIONS)
    actions[-1].update(changes)
    with pytest.raises(ValueError):
        nba_action_times(actions, 5, SCORE)


def test_overtime_only_after_regulation_tie():
    def team(code, quarters):
        return dict(teamTricode=code, score=sum(quarters),
                    periods=[dict(period=i, score=score) for i, score in enumerate(quarters, 1)])
    header = dict(gameStatus=3, gameStatusText="Final/OT", gameClock="PT00M00.00S", period=5,
                  homeTeam=team("CHA", [20, 36, 27, 23, 2]),
                  awayTeam=team("POR", [26, 23, 32, 25, 13]))
    assert official_score(header, {"home": "CHA", "away": "POR"}) == SCORE
    header["awayTeam"] = team("POR", [26, 23, 32, 24, 14])
    with pytest.raises(ValueError, match="tie"):
        official_score(header, {"home": "CHA", "away": "POR"})


def test_publisher_aliases_require_stable_ids():
    from scripts.audit_nba_dec21_exact import ALIASES

    assert ALIASES["CHO"] == ("CHA", "CHA", 1610612766, "30")
    assert ALIASES["BRK"] == ("BKN", "BKN", 1610612751, "17")
