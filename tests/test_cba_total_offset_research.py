import pandas as pd
import pytest
from pandas.testing import assert_series_equal

from scripts.evaluate_cba_total_offset import add_prior_offset, metrics


def sample():
    return pd.DataFrame({
        "mac_id": ["a", "b", "c", "d", "e"],
        "sezon": ["2025-26"] * 4 + ["2026-27"],
        "tarih_utc": [
            "2025-12-12T00:00:00Z", "2025-12-12T00:00:00Z", "2025-12-13T00:00:00Z",
            "2025-12-14T00:00:00Z", "2026-10-16T00:00:00Z",
        ],
        "total": [200, 210, 160, 190, 190],
        "total_prediction": [180, 180, 180, 180, 180],
        "p": [0.5, 0.6, 0.7, 0.8, 0.9],
        "y": [1, 0, 1, 1, 0],
    })


def test_causal_shrinkage_and_new_season_reset():
    frame = sample()
    got = add_prior_offset(frame)
    assert got.total_offset.tolist() == pytest.approx([0, 0, 50/42, 30/43, 0])
    assert_series_equal(got.p, frame.p)
    assert_series_equal(got.total_prediction, frame.total_prediction)
    assert metrics(got)["winner_correct_both"] == 3


def test_same_date_future_changes_cannot_change_earlier_output():
    frame = sample()
    first = add_prior_offset(frame)
    frame.loc[2:, "total"] += 700
    second = add_prior_offset(frame.sample(frac=1, random_state=14)).sort_index()
    assert_series_equal(first.candidate_total.loc[:2], second.candidate_total.loc[:2])
    assert first.candidate_total[3] != second.candidate_total[3]
    assert first.candidate_total[4] == second.candidate_total[4]


def test_china_day_boundary_blocks_utc_different_same_day():
    frame = sample()
    frame.loc[0, "tarih_utc"] = "2025-12-11T17:00:00Z"
    got = add_prior_offset(frame)
    assert got.total_offset[:3].tolist() == pytest.approx([0, 0, 50/42])


@pytest.mark.parametrize("kind", ["duplicate", "missing_score", "missing_date"])
def test_invalid_input_refused(kind):
    frame = sample()
    if kind == "duplicate":
        frame.loc[0, "mac_id"] = frame.loc[1, "mac_id"]
    elif kind == "missing_score":
        frame.loc[0, "total"] = float("nan")
    else:
        frame.loc[0, "tarih_utc"] = None
    with pytest.raises(ValueError):
        add_prior_offset(frame)
