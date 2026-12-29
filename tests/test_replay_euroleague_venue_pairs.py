from copy import deepcopy

import pytest

from scripts.replay_euroleague_venue_pairs import metrics, official_final, run

PAIR = dict(event_id="E2026_176", home="IST", away="MIL", scheduled_tip_utc="2026-12-18T17:30:00Z",
            reference_frozen_at="2026-12-11T23:54:27Z")


def side(code, points):
    return dict(club=dict(code=code), score=4*points,
                partials=dict(partials1=points, partials2=points, partials3=points,
                              partials4=points, extraPeriods={}))


GAME = dict(identifier=PAIR["event_id"], gameCode=176, local=side("IST", 18), road=side("MIL", 19),
            played=True, round=18, season=dict(code="E2026"), utcDate=PAIR["scheduled_tip_utc"],
            localDate="2026-12-18T20:30:00")
PLAYS = dict(CodeTeamA="IST ", CodeTeamB="MIL ", Live=False, ActualQuarter=4, ExtraTime=[],
             FirstQuarter=[dict(PLAYTYPE="BP")],
             ForthQuarter=[dict(POINTS_A=72, POINTS_B=76),
                           dict(PLAYTYPE="EG", POINTS_A=None, POINTS_B=None)])


def test_agreeing_game_and_play_by_play():
    assert official_final(PAIR, GAME, PLAYS) == ([72, 76], [[18]*4, [19]*4])


@pytest.mark.parametrize("change", [
    dict(identifier="E2026_175"), dict(gameCode=175), dict(played=False),
    dict(utcDate="2026-12-18T18:30:00Z"), dict(localDate="2026-12-17T20:30:00"),
    dict(local=side("MIL", 18)), dict(local=dict(side("IST", 18), score=75)),
])
def test_rejects_wrong_game_partial_or_schedule(change):
    with pytest.raises(ValueError):
        official_final(PAIR, dict(GAME, **change), PLAYS)


def test_incorrect_feed_score_and_late_frozen_forecast_are_rejected():
    plays = deepcopy(PLAYS)
    plays["ForthQuarter"][0]["POINTS_A"] = 74
    with pytest.raises(ValueError, match="agreeing final"):
        official_final(PAIR, GAME, plays)
    with pytest.raises(ValueError, match="chronology"):
        official_final(dict(PAIR, reference_frozen_at="2026-12-18T17:40:00Z"), GAME, PLAYS)


def test_forged_census_and_invalid_probabilities_are_rejected():
    with pytest.raises(ValueError, match="preregistered"):
        run(dict(payload_sha256="bogus", rows=[]), [], lambda _: None)
    with pytest.raises(ValueError, match="Invalid frozen"):
        metrics([dict(score=[72, 76], p=float("nan"))], "p")
