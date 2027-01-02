import pandas as pd
import pytest

from scripts.freeze_nba_christmas_rotation import COHORT, fixtures_at, forecast


def fixture_rows():
    return [dict(event_id=i,away=a,home=h,start_utc=s,league="NBA",status="scheduled",
                 captured_at="2026-12-24T07:00Z") for i,a,h,s in COHORT]


def test_all_five_and_pregame_only():
    rows=fixture_rows()
    now=pd.Timestamp("2026-12-24T22:50Z")
    assert fixtures_at(rows,now)==rows
    with pytest.raises(ValueError,match="incomplete"):
        fixtures_at(rows[:-1],now)
    with pytest.raises(ValueError,match="identity"):
        fixtures_at([dict(rows[0],home="BOS"),*rows[1:]],now)
    with pytest.raises(ValueError,match="pregame"):
        fixtures_at(rows,pd.Timestamp(COHORT[0][-1]))


def test_target_day_or_player_identity_refused():
    f=fixture_rows()[0]
    games=pd.DataFrame([dict(mac_id="old",tarih_utc=pd.Timestamp("2026-12-25T01:00Z"))])
    players=pd.DataFrame([dict(mac_id="old")])
    with pytest.raises(ValueError,match="crosses target"):
        forecast(games,players,f)
    players.loc[0,"mac_id"]="QUERY_"+f["event_id"]
    with pytest.raises(ValueError,match="Target input"):
        forecast(games,players,f)
