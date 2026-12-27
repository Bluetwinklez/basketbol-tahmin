import pandas as pd
import pytest

from scripts.evaluate_football_central_shots import central_shot, features, prior_shots


def test_geometry_and_tags_not_used():
    base = {"eventId": 10, "positions": [{"x": 84, "y": 21}], "tags": []}
    assert central_shot(base)
    assert central_shot(dict(base, tags=[{"id": 101}]))
    assert not central_shot(dict(base, eventId=3))
    assert not central_shot(dict(base, positions=[{"x": 83, "y": 50}]))
    assert not central_shot(dict(base, positions=[{"x": 90, "y": 80}]))
    with pytest.raises(ValueError, match="invalid"):
        central_shot(dict(base, positions=[{"x": 101, "y": 50}]))


def test_missing_history_falls_back():
    assert prior_shots([(1, 5), (3, 7), (-1, 3)]) == (1, 5)
    assert prior_shots([(1, 5), None, (3, 7)]) is None
    assert prior_shots([(1, 5)]) is None


def test_target_game_events_do_not_leak():
    games = pd.DataFrame(
        [
            dict(
                date=f"2017-09-0{i}",
                event_id=str(i),
                league="EN1",
                home="a",
                away="b",
                home_goals=1,
                away_goals=0,
            )
            for i in range(1, 5)
        ]
    )
    hist = {str(i): {"home": (i, i + 3), "away": (-i, i + 3)} for i in range(1, 5)}
    before = features(games, hist)
    hist["4"] = {"home": (999, 999), "away": (-999, 999)}
    after = features(games, hist)
    assert before.equals(after)
    assert before.loc[3, "known"]
    assert before.loc[3, "central_net_home"] == 2
    assert before.loc[3, "central_total_home"] == 5
