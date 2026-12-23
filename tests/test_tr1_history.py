import numpy as np

from scripts.evaluate_tr1_history import arms, forecasts, interval, verdict


def test_added_scores_join_in_memory_and_history_stays_before_the_game():
    frames, added, targets = arms()
    assert len(added) == 207
    assert (frames["added"].status == "final").sum() - (frames["stored"].status == "final").sum() == 207
    assert set(targets.season) == {"2026-27"} and max(row["date"] for row in added) < targets.date.min()
    # forecasts() raises if any history row is not dated before the game.
    assert forecasts(frames["added"], targets.head(3))


def test_interval_resamples_dates_and_is_seeded():
    dates = ["a", "a", "b", "c"]
    assert np.allclose(interval([-1, -1, -1, -1], dates), [-1, -1])
    first = interval([-1, 0, 1, 2], dates, resamples=200)
    assert first == interval([-1, 0, 1, 2], dates, resamples=200) and first[0] < first[1]


def test_bar_needs_both_conditions():
    def arm(rate):
        return dict(double_chance=dict(hit_rate=rate))
    assert verdict([-.2, -.1], arm(.7), arm(.7))["passed"]
    assert not verdict([-.2, .1], arm(.7), arm(.8))["passed"]
    assert not verdict([-.2, -.1], arm(.8), arm(.7))["passed"]
    assert not verdict([-.2, -.1], arm(None), arm(.7))["passed"]
