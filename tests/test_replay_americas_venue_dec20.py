from datetime import datetime

import pytest

from scripts.replay_americas_venue_dec20 import nba_review

START = "2026-12-21T03:00:00+00:00"
RECORD = dict(event_id="401910158", home="LAC", away="IND", scheduled_tip_utc=START,
              reference_frozen_at="2026-12-16T04:00:00+00:00")


def sample():
    def side(code, pts):
        return dict(teamTricode=code, score=sum(pts),
                    periods=[dict(period=i, score=x) for i, x in enumerate(pts, 1)])
    game = dict(gameId="0022600409", gameTimeUTC=START, gameStatus=3, gameClock="PT00M00.00S",
                gameStatusText="Final", period=4, homeTeam=side("LAC", [25, 25, 25, 25]),
                awayTeam=side("IND", [24, 25, 25, 25]))
    nba = dict(game=game, playByPlay=dict(gameId=game["gameId"], actions=[{}, {}]))
    event = dict(id="401910158", date=START, status=dict(type=dict(completed=True, name="STATUS_FINAL")),
                 competitors=[dict(homeAway=s, team=dict(abbreviation=c), score=v)
                              for s,c,v in [("home","LAC","100"),("away","IND","99")]])
    espn = dict(header=dict(competitions=[event]), plays=[
        dict(type=dict(text="Jumpball"), period=dict(number=1), wallclock="2026-12-21T03:10:34Z"),
        dict(type=dict(text="End Game"), period=dict(number=4), wallclock="2026-12-21T05:05:00Z",
             homeScore=100, awayScore=99),
    ])
    return nba, espn


def audit(nba, espn):
    return nba_review(RECORD, nba, espn, "0022600409", datetime.fromisoformat("2026-12-21T05:30:00Z"))


def test_final_points_are_verified_but_missing_official_seconds_are_not_scored():
    nba, espn = sample()
    assert audit(nba, espn)["evidence"] == "official_final_but_exact_nba_clock_missing_not_scored"
    nba["playByPlay"]["actions"][0]["timeActual"] = "2026-12-21T03:10:34Z"
    with pytest.raises(ValueError, match="coverage changed"):
        audit(nba, espn)


def test_score_or_club_mismatch_fails():
    nba, espn = sample()
    nba["game"]["homeTeam"]["periods"][0]["score"] -= 1
    with pytest.raises(ValueError, match="period totals"):
        audit(nba, espn)
    nba, espn = sample()
    nba["game"]["awayTeam"]["teamTricode"] = "BOS"
    with pytest.raises(ValueError, match="club identity"):
        audit(nba, espn)


def test_in_progress_records_opening_evidence_but_not_a_result():
    nba, espn = sample()
    nba["game"].update(gameStatus=2, gameStatusText="Q3 1:33", period=3)
    espn["header"]["competitions"][0]["status"]["type"].update(completed=False, name="STATUS_IN_PROGRESS")
    nba["playByPlay"]["actions"][0]["timeActual"] = "2026-12-21T03:10:34.310Z"
    r = audit(nba, espn)
    assert r["evidence"] == "in_progress_not_scored" and "score" not in r
    assert r["explicit_nba_first_action_utc"].endswith(".310Z")
