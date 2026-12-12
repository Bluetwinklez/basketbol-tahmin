import numpy as np
import pandas as pd
import pytest
from scipy.stats import skellam

from scripts.evaluate_football_venue_residual import adjusted_goals, cutoff_day, replay, summarize


def fixture_data():
    return pd.DataFrame([
        dict(league="EN1", season="2024-25", status="final",
             date=day.date().isoformat(), event_id=str(i),
             home="alpha" if i % 2 else "beta", away="beta" if i % 2 else "alpha",
             home_goals=1 + i % 3, away_goals=i % 2)
        for i, day in enumerate(pd.date_range("2024-07-01", periods=120, freq="3D"))
    ] + [
        dict(league="EN1", season="2025-26", status="final", date="2025-08-15",
             event_id="target", home="alpha", away="beta", home_goals=1, away_goals=1),
    ])


def test_cutoff_is_prior_monday_even_for_monday_target():
    assert cutoff_day("2025-08-18") == "2025-08-11"
    assert cutoff_day("2025-08-19") == "2025-08-18"


def test_future_and_cutoff_day_scores_cannot_change_target_probabilities():
    frame = fixture_data()
    rows = replay(frame, "EN1")["2025-26"]
    example = frame.iloc[-1].to_dict()
    altered = pd.concat([frame, pd.DataFrame([
        dict(example, event_id="cutoff", date="2025-08-11", home_goals=21, away_goals=0),
        dict(example, event_id="future", date="2025-08-16", home_goals=99, away_goals=0),
    ])], ignore_index=True)
    altered.loc[altered.event_id == "target", "away_goals"] = 8
    new = [r for r in replay(altered, "EN1")["2025-26"] if r["event_id"] == "EN1/target"]
    assert len(new) == len(rows) == 2
    assert [r["p"] for r in rows] == [r["p"] for r in new]
    assert [r["y"] for r in rows] == [1, 1]
    assert [r["y"] for r in new] == [2, 2]


def test_shift_preserves_expected_total_and_caps_effect():
    assert adjusted_goals(1.4, 0.8, 0) == pytest.approx((1.4, .8))
    lh, la = adjusted_goals(1.4, .8, 10)
    assert (lh, la) == adjusted_goals(1.4, .8, .25)
    assert lh > 1.4 and la < .8 and lh + la == pytest.approx(2.2)
    assert np.sum([skellam.sf(0, lh, la), skellam.pmf(0, lh, la),
                   skellam.cdf(-1, lh, la)]) == pytest.approx(1.0)


def test_cohort_cannot_be_changed_or_duplicated():
    frame = fixture_data()
    rows = replay(frame, "EN1")["2025-26"]
    assert summarize(rows)["venue_residual"]["games"] == 1
    with pytest.raises(ValueError, match="Duplicate evaluation fixture"):
        replay(pd.concat([frame, frame.tail(1)], ignore_index=True), "EN1")
