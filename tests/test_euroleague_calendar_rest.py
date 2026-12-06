from datetime import date
import pandas as pd
import pytest
from scripts.euroleague_calendar_rest import (calendar_index, compare_sides, corrected, side_state, utc_range)


def example(**changes):
    r=dict(id="test",league="TR_BSL",season="2025-26",home="TR_BSL_4",away="TR_BSL_1",
           home_name="Fenerbahçe Ülker",away_name="Anadolu Efes",score=[80,78],url="https://example.org/test",
           at="2025-10-03",precision="day",capture="2025-10-04T10:00:00Z")
    return dict(r,**changes)


def test_midnight_local_time_and_date_only():
    assert utc_range(example())==(date(2025,10,2),date(2025,10,3))
    assert utc_range(example(at="2025-10-03T00:15:00+03:00",precision="timestamp"))==(date(2025,10,2),)*2


def test_alias_and_two_observations_one_game():
    index,conflicts=calendar_index([example(), example(id="second",home_name="Fenerbahçe Beko")])
    assert not conflicts and len(index["ULK","2025-26"])==1
    assert index["ULK","2025-26"][0]["source_ids"]==["second","test"]


def test_conflicting_scores_do_not_supply_rest():
    index,conflicts=calendar_index([example(),example(id="second",score=[82,78])])
    assert len(conflicts)==1 and not index


def test_same_utc_day_late_capture_and_missing_season():
    index,_=calendar_index([example()])
    prev=pd.Timestamp("2025-09-30T16:00:00Z")
    def look(t,season="2025-26"):
        return side_state("ULK",season,pd.Timestamp(t),prev,index,True)
    for t in ("2025-10-03T17:00:00Z","2025-10-04T10:00:00Z"):
        assert look(t)["latest_external"] is None
    assert look("2025-10-05T00:00:00Z")["latest_external"]=="test"
    assert look("2026-10-05T00:00:00Z","2026-27")["latest_external"] is None
    assert side_state("ULK","2026-27",pd.Timestamp("2026-10-05T00:00:00Z"),None,index,True)["complete"] is False


@pytest.mark.parametrize("p", [0.02,0.3,0.5,0.98])
def test_identity_fallback(p):
    assert corrected(p,5,0)==p and corrected(p,None,.2)==p and corrected(p,0,.4)==p


def test_correction_sign_and_cap():
    assert corrected(.6,-3,.15)<.6<corrected(.6,2,.15)
    assert corrected(.6,200,.15)==corrected(.6,7,.15)


def test_ambiguous_direction_is_not_a_reversal():
    a=dict(prior_el="2025-10-01",complete=False,latest_external="a",observed_rest_min=2,observed_rest_max=3,el_rest=5)
    b=dict(prior_el="2025-10-02",complete=False,latest_external="b",observed_rest_min=2,observed_rest_max=3,el_rest=4)
    assert compare_sides(a,b)["reversed"] is False

