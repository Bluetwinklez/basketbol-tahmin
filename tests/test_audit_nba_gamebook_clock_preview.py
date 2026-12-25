import copy

import pytest

from scripts.audit_nba_gamebook_clock_preview import espn_clock, official_box


TEXT = """NATIONAL BASKETBALL ASSOCIATION OFFICIAL SCORER'S REPORT FINAL BOX
Tuesday, December 22, 2026 Example Arena
Game Duration: 2:28
VISITOR: Toronto Raptors (12-17)
HOME: WASHINGTON WIZARDS (11-19)
SCORE BY PERIOD  1  2  3  4  FINAL
Raptors          21 35 27 19 102
WIZARDS          29 25 24 31 109
"""


def test_official_parts_and_duration():
    assert official_box(TEXT, "WAS", "TOR", "Tuesday, December 22, 2026") == (
        148, {"away": [21,35,27,19], "home": [29,25,24,31]})


@pytest.mark.parametrize("text", [TEXT.replace("FINAL BOX", "PARTIAL BOX"),
                                  TEXT.replace("2:28", "2:65"),
                                  TEXT.replace("31 109", "30 109"),
                                  TEXT.replace("Toronto Raptors", "Detroit Pistons"),
                                  TEXT.replace("December 22", "December 21")])
def test_invalid_gamebook(text):
    with pytest.raises(ValueError):
        official_box(text, "WAS", "TOR", "Tuesday, December 22, 2026")


@pytest.fixture
def sample():
    pair = dict(event_id="401910169", home="WAS", away="TOR", scheduled_tip_utc="2026-12-23T00:00:00Z")
    c = dict(id=pair["event_id"], date=pair["scheduled_tip_utc"],
             status=dict(type=dict(name="STATUS_FINAL", state="post", completed=True)),
             competitors=[dict(homeAway="home", team=dict(abbreviation="WSH",id="27"),score="109"),
                          dict(homeAway="away", team=dict(abbreviation="TOR",id="28"),score="102")])
    def action(i,kind,period,clock,h,a,wall):
        return dict(id=str(i),type=dict(id=kind),period=dict(number=period),clock=dict(displayValue=clock),
                    homeScore=h,awayScore=a,wallclock=f"2026-12-23T{wall}Z")
    plays = [
        action(1,"615",1,"12:00",0,0,"00:12:06"),
        action(2,"412",1,"0.0",29,21,"00:41:24"),
        action(3,"412",2,"0.0",54,56,"01:18:19"),
        action(4,"412",3,"0.0",78,83,"02:03:33"),
        action(5,"412",4,"0.0",109,102,"02:40:31"),
        action(6,"402",4,"0.0",109,102,"02:40:31"),
    ]
    duration, periods = official_box(TEXT,"WAS","TOR","Tuesday, December 22, 2026")
    return dict(header=dict(competitions=[c]), wallclockAvailable=True, plays=plays), pair, periods, duration


def test_clock_matches_official_duration_not_official_absolute_time(sample):
    result = espn_clock(*sample)
    assert result["observed_elapsed_seconds"] == 8905
    assert result["score"] == [109,102]
    assert result["official_nba_absolute_clock_verified"] is False


@pytest.mark.parametrize("case", ["event", "side", "status", "missing", "duration", "terminal", "period", "duplicate", "clock"])
def test_refuse_invalid_clock(sample, case):
    payload,pair,periods,duration=copy.deepcopy(sample)
    c=payload["header"]["competitions"][0]
    if case=="event":
        c["id"]="wrong"
    elif case=="side":
        c["competitors"][0]["team"]["id"]="28"
    elif case=="status":
        c["status"]["type"]["completed"]=False
    elif case=="missing":
        payload["wallclockAvailable"]=False
    elif case=="duration":
        duration+=1
    elif case=="terminal":
        payload["plays"][-1]["type"]["id"]="412"
    elif case=="period":
        payload["plays"][2]["awayScore"]=57
    elif case=="duplicate":
        payload["plays"][1]["id"]=payload["plays"][0]["id"]
    else:
        payload["plays"][-1]["wallclock"]="2026-12-23T02:40:32Z"
    with pytest.raises(ValueError):
        espn_clock(payload,pair,periods,duration)
