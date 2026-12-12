import pandas as pd
import pytest

from scripts.evaluate_basketball_margin_cap import CAP, compare, trajectory


def example():
    return pd.DataFrame([
        dict(mac_id=key, tarih_utc=pd.Timestamp(day, tz="UTC"), lig="E", sezon="2025-26",
             ev="A", dep="B", ev_skor=home, dep_skor=away, tarafsiz_saha=neutral)
        for key, day, home, away, neutral in (
            ("a", "2025-09-27 14:00", 117, 70, False),
            ("b", "2025-09-27 19:00", 80, 85, False),
            ("c", "2025-09-28 17:00", 91, 82, True),
        )
    ])


def test_candidate_cannot_see_same_day_or_future_scores():
    frame = example()
    before = trajectory(frame, CAP)
    frame.loc[0, "ev_skor"] = 69
    frame.loc[2, "dep_skor"] = 110
    after = trajectory(frame, CAP)
    assert before["a"] == after["a"]
    assert before["b"] == after["b"]
    assert before["c"] != after["c"]
    frame.loc[2, "dep_skor"] = 50
    assert trajectory(frame, CAP)["c"] == after["c"]


def test_cap_changes_only_update_size_and_preserves_winner():
    frame = example()
    assert trajectory(frame)["c"] > trajectory(frame, CAP)["c"] > .5
    frame.loc[0, "ev_skor"] = 95
    assert trajectory(frame) == trajectory(frame, CAP)
    assert len(compare(frame, "E")["2025-26"]) == 6


@pytest.mark.parametrize("bad_cap", [0, -5, 9.5, True])
def test_invalid_cap_is_rejected(bad_cap):
    with pytest.raises(ValueError, match="positive integer"):
        trajectory(example(), bad_cap)
