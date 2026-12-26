import json
from copy import deepcopy

import pytest

from bbtahmin.quality import timestamp
from scripts.audit_nba_christmas_official import minute_match, verify

ROW = dict(event_id="401909097", home="NYK", away="SAS", start_utc="2026-12-25T17:00:00Z",
           home_win_probabilities=dict(base=.6, rotation=.56))
FREEZE = "2026-12-24T22:55:00Z"
CAPTURE = timestamp("2026-12-25T22:45:00Z")


def synthetic():
    scores = [(20,19),(40,39),(60,59),(80,79)]
    stamps = ["17:10:33","17:37:20","18:12:54","19:02:41","19:49:36"]
    times = ["12:11 PM","12:38 PM","1:13 PM","2:03 PM","2:50 PM"]
    actions = [dict(actionId=1, actionType="period", subType="start", period=1, clock="PT12M00.00S",
                    description=f"Start of 1st Period ({times[0]} EST)", scoreHome="0", scoreAway="0")]
    plays = [dict(id="1", type={"id":"615"}, period={"number":1},clock={"displayValue":"12:00"},
                  homeScore=0,awayScore=0,wallclock=f"2026-12-25T{stamps[0]}Z")]
    for i,(h,a) in enumerate(scores,1):
        actions.append(dict(actionId=i+1,actionType="period",subType="end",period=i,clock="PT00M00.00S",
                            description=f"End of {i}th Period ({times[i]} EST)",scoreHome=str(h),scoreAway=str(a)))
        plays.append(dict(id=str(i+1),type={"id":"412"},period={"number":i},clock={"displayValue":"0.0"},
                          homeScore=h,awayScore=a,wallclock=f"2026-12-25T{stamps[i]}Z"))
    plays.append(dict(plays[-1],id="final",type={"id":"402"}))
    game=dict(gameId="0022600010",gameTimeUTC=ROW["start_utc"],gameStatus=3,gameStatusText="Final",
              gameClock="PT00M00.00S",period=4,duration="2:39",homeTeamId=1610612752,awayTeamId=1610612759)
    for side,code,team_id,points in (("home","NYK",1610612752,[20]*4),("away","SAS",1610612759,[19,20,20,20])):
        game[side+"Team"]=dict(teamTricode=code,teamId=team_id,score=sum(points),
                               periods=[dict(period=i,score=p) for i,p in enumerate(points,1)])
    page=dict(game=game,playByPlay=dict(gameId=game["gameId"],actions=actions))
    event=dict(id=ROW["event_id"],date=ROW["start_utc"],wallclockAvailable=True,
               status=dict(type=dict(state="post",name="STATUS_FINAL",completed=True)),
               competitors=[dict(homeAway="home",team=dict(id="18",abbreviation="NY"),score="80"),
                            dict(homeAway="away",team=dict(id="24",abbreviation="SA"),score="79")])
    return page,dict(header=dict(competitions=[event]),plays=plays),event


def html(page):
    return ('<script id="__NEXT_DATA__" type="application/json">'+json.dumps(dict(props=dict(pageProps=page)))+'</script>').encode()


def test_real_minute_is_not_exact_seconds():
    page,espn,event=synthetic()
    row=verify(ROW,html(page),espn,event,CAPTURE,CAPTURE,CAPTURE,FREEZE)
    assert row["score"]==dict(home=80,away=79)
    assert not row["independent_exact_seconds"]
    assert len(row["corroboration"])==5


@pytest.mark.parametrize("mutation", ["final", "score", "minute", "tip"])
def test_fail_closed(mutation):
    page,espn,event=synthetic()
    if mutation=="final":
        page["game"]["gameStatus"]=2
    elif mutation=="score":
        page["game"]["homeTeam"]["score"]=81
    elif mutation=="minute":
        page["playByPlay"]["actions"][-1]["description"]="End of 4th Period (2:53 PM EST)"
    else:
        event=deepcopy(event)
        event["date"]="2026-12-25T17:02:00Z"
    with pytest.raises(ValueError):
        verify(ROW,html(page),espn,event,CAPTURE,CAPTURE,CAPTURE,FREEZE)


def test_minute_with_midnight_and_explicit_zone():
    assert minute_match("End of 4th Period (12:00 AM PST)",timestamp("2026-12-26T07:59:35Z"))[1]==25
    with pytest.raises(ValueError):
        minute_match("End of 4th Period (12:00 AM)",timestamp("2026-12-26T07:59:35Z"))
