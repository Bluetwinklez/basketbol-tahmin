from datetime import date

import pandas as pd
import pytest

from scripts.evaluate_football_league_rest import learn, predict, replay, rest_features, target_rows


def test_rest_feature_is_a_domestic_date_proxy_and_requires_two_dates():
    day = date(2025, 8, 18)
    assert rest_features(day, "a", "b", {"a": date(2025, 8, 15), "b": date(2025, 8, 14)}) == (1, .5)
    assert rest_features(day, "a", "b", {"a": day, "b": date(2025, 8, 14)}) is None
    assert rest_features(day, "a", "b", {"a": date(2025, 8, 15)}) is None
    assert rest_features(day, "a", "b", {"a": date(2025, 8, 1), "b": date(2025, 8, 14)}) is None


def test_chronology_excludes_every_same_date_score():
    frame = pd.DataFrame([
        dict(league="EN1", season="2024-25", status="final", date=d.date().isoformat(),
             event_id=str(i), home="a", away="b", home_goals=1 + i % 3, away_goals=i % 2)
        for i, d in enumerate(pd.date_range("2024-09-01", periods=122, freq="3D"))
    ])
    frame.loc[120:, "season"] = "2025-26"
    frame.loc[121, "date"] = frame.loc[120, "date"]
    one = replay(frame, "EN1", ("2025-26",))
    frame.loc[120:, "home_goals"] = 19
    two = replay(frame, "EN1", ("2025-26",))
    assert len(one) == 2
    assert [r["x"] for r in one] == [(0, 1), (0, 1)]
    assert [r["p"] for r in one] == [r["p"] for r in two]


def test_target_results_cannot_refit_and_unknown_gap_does_not_remove_games():
    rows = [
        dict(event_id=f"{season}-{i}", day=day, season=season, x=(1, .5),
             goals=(1, 2), rates=(1.3, 1.2), p=[.4, .3, .3])
        for season, day in (("2023-24", "2023-09-01"), ("2024-25", "2024-09-01"))
        for i in range(100)
    ]
    target = dict(event_id="target", day="2025-09-01", season="2025-26", x=None,
                  goals=(2, 1), rates=(1.3, 1.2), p=[.4, .3, .3])
    rows.append(target)
    fit_one, counts = learn(rows, "2025-26")
    target["goals"] = (0, 13)
    fit_two, _ = learn(rows, "2025-26")
    assert fit_one.tolist() == fit_two.tolist()
    assert counts == {"2023-24": 100, "2024-25": 100}
    assert predict(target, fit_one) == target["p"]
    result = target_rows(rows, "2025-26", fit_one)
    assert len(result) == 2
    assert result[0]["p"] == result[1]["p"]
    target["day"] = "2024-01-01"
    with pytest.raises(ValueError, match="must precede"):
        learn(rows, "2025-26")
