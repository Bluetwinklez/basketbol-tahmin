from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from scripts import evaluate_football_surprise_form as experiment


def test_form_only_uses_recent_strictly_earlier_matches():
    same_and_later = [(20, 90), (21, 90)]
    older = [(16, 1), (17, 1), (18, 1)]
    assert experiment.form_value(older + same_and_later, 20) is None
    assert experiment.form_value(older + [(19, 1)] + same_and_later, 20) == 4/12
    assert experiment.form_value(older + [(19, 1)], 111) is None


def archive(goals_on_day_five):
    day_season = [(f"2025-08-{i:02}", "2025-26", "A", "B") for i in range(1, 7)] + [
        ("2025-08-05", "2025-26", "A", "B"), ("2026-08-01", "2026-27", "A", "B")]
    return pd.DataFrame([dict(league="EN1", status="final", event_id=str(i), date=day, season=season,
                              home=h, away=a, home_goals=goals_on_day_five if day.endswith("-05") else 2,
                              away_goals=1) for i, (day, season, h, a) in enumerate(day_season)])


def test_replay_same_day_scores_do_not_change_other_fixtures_and_season_resets(monkeypatch):
    def fit(frame, league, stamp, variant):
        return SimpleNamespace(history=frame[frame.date < stamp], predict=lambda *_: dict(
            probabilities=dict(home=.40, draw=.25, away=.35), training_cutoff_exclusive=stamp))

    frame = archive(2)
    # Provide older training history, not included in the form window.
    monkeypatch.setattr(experiment, "fit", lambda f, l, s, v: fit(pd.concat([
        pd.DataFrame([dict(date="2023-01-01")]), f]), l, s, v))
    left, right = experiment.replay(frame, "EN1"), experiment.replay(archive(0), "EN1")
    assert len(left) == len(right) == 8
    assert [r["x"] for r in left[:4]] == [None]*4
    assert left[4]["x"] == left[5]["x"] == right[4]["x"] == right[5]["x"]
    assert left[6]["x"] != right[6]["x"]
    assert left[7]["x"] is None
    with pytest.raises(ValueError, match="Duplicate"):
        experiment.replay(pd.concat([frame, frame.iloc[:1]]), "EN1")


def test_fit_only_uses_two_prior_seasons():
    rows = []
    for season, stamp in zip(experiment.SEASONS, ("2023-08-01", "2024-08-01", "2025-08-01", "2026-08-01"),
                             strict=True):
        rows.extend(dict(season=season, day=stamp, event_id=f"{season}/{i}",
                         y=i%3, p=[.48, .25, .27], x=.30) for i in range(100))
    coef, _ = experiment.learn(rows, "2025-26")
    for row in rows[200:]:
        row.update(y=0, x=-1., p=[.85, .10, .05])
    changed, _ = experiment.learn(rows, "2025-26")
    np.testing.assert_array_equal(coef, changed)
    with pytest.raises(ValueError, match="overlap"):
        rows[200]["event_id"] = rows[0]["event_id"]
        experiment.learn(rows, "2025-26")


def test_missing_form_preserves_reference_and_present_form_normalizes():
    baseline = [.41, .29, .30]
    assert experiment.forecast(dict(p=baseline, x=None), np.ones(2)) == baseline
    p = experiment.forecast(dict(p=baseline, x=.4), np.array([.2, .15]))
    assert sum(p) == pytest.approx(1)
    assert p[0] > baseline[0] and p[2] < baseline[2]
