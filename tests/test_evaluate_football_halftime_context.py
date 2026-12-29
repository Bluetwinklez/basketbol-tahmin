import pandas as pd
import pytest

from scripts.evaluate_football_halftime_context import features, source_rows


def test_half_time_invalid_and_duplicate():
    row = {"date":"2024-01-01","team1":"A","team2":"B","score":{"ft":[1,0],"ht":[2,0]}}
    with pytest.raises(ValueError, match="exceeds"):
        source_rows({"matches":[row]}, "EN1", "2023-24")
    row["score"]["ht"] = [1,0]
    with pytest.raises(ValueError, match="Duplicate"):
        source_rows({"matches":[row,row]}, "EN1", "2023-24")


def test_same_day_outcomes_cannot_change_features_and_missing_is_not_zero():
    games = pd.DataFrame([
        dict(event_id=str(i),league="EN2",date=f"2024-01-0{min(i+1,4)}",
             home="A",away="B",home_goals=2,away_goals=1)
        for i in range(5)
    ])
    halves = {"0":(1,0),"1":(0,0),"2":(0,1),"3":(2,0),"4":(0,1)}
    a = features(games, halves).set_index("event_id")
    b = features(games, dict(halves, **{"3":(0,0),"4":(2,0)})).set_index("event_id")
    pd.testing.assert_frame_equal(a,b)
    assert bool(a.loc["3","eligible"]) and bool(a.loc["4","eligible"])
    assert a.loc["3","ht_net_home"] == 0
    assert a.loc["3","ht_draw_home"] == pytest.approx(1/3)
    c = features(games, dict(halves, **{"1":None})).set_index("event_id")
    assert not bool(c.loc["3","eligible"])
    assert c.loc["3","ht_draw_home"] == 0
