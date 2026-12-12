from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from scripts import evaluate_football_goal_shape as experiment


def test_shape_keeps_zeros_and_ordered_outcomes():
    prior = np.zeros(experiment.SUPPORT)
    prior[0] = 1.
    home = [(2, 0)] * 16
    away = [(0, 2)] * 16
    probs = experiment.match_shape(home, away, prior, prior)
    assert np.isclose(probs.sum(), 1.)
    assert probs[0] > probs[1] > probs[2]
    assert np.allclose(experiment.match_shape(away, home, prior, prior), probs[::-1])


def test_missing_history_keeps_exact_reference():
    p = np.array([.4, .3, .3])
    assert experiment.match_shape([(1, 0)] * 5, [(0, 0)] * 8, None, None) is None
    assert experiment.predict({"p": p, "q": None}, .8) is p


def test_run_cannot_use_other_same_day_finals(monkeypatch):
    def fit(_frame, _league, day, _method):
        return SimpleNamespace(
            history=SimpleNamespace(date=pd.Series(["2024-07-01"])),
            predict=lambda *_: {
                "training_cutoff_exclusive": day,
                "probabilities": {"home": .4, "draw": .3, "away": .3},
            },
        )

    def game(event, date, home, away, score):
        return dict(event_id=event, date=date, league="EN1", season="2024-25", status="final",
                    home=home, away=away, home_goals=score, away_goals=0)

    games = [game(f"old{i}", f"2024-08-{i+1:02d}", "A", "B", 1) for i in range(6)]
    games += [game("a", "2024-08-10", "A", "B", 1), game("b", "2024-08-10", "A", "B", 2),
              game("c", "2024-08-11", "A", "B", 1)]
    monkeypatch.setattr(experiment, "fit", fit)
    rows = experiment.replay(pd.DataFrame(games), "EN1")
    changes = [dict(g, home_goals=9) if g["event_id"] == "a" else g for g in games]
    altered = experiment.replay(pd.DataFrame(changes), "EN1")
    assert np.array_equal(rows[-2]["q"], altered[-2]["q"])
    assert not np.array_equal(rows[-1]["q"], altered[-1]["q"])


def test_target_labels_do_not_influence_weight():
    def row(season, day, y):
        return dict(event_id=day, season=season, day=day, y=y,
                    p=np.array([.5, .3, .2]), q=np.array([.25, .55, .2]))
    prior = [row("2023-24", "2024-02-01", 1), row("2024-25", "2025-02-01", 1)]
    target = row("2025-26", "2025-08-01", 0)
    assert experiment.fit_weight(prior + [target], "2025-26") == (
        experiment.fit_weight(prior + [dict(target, y=2)], "2025-26")
    ) == (1., 2)
    with pytest.raises(ValueError, match="ordered"):
        experiment.fit_weight(prior + [dict(target, day="2025-02-01")], "2025-26")


def test_summary_serializes_counts_and_counts_regressions():
    import json

    arms = [
        dict(event_id=event, day=day, y=y, variant=arm, active=True, p=np.array(p))
        for event, day, y, base, candidate in [
            ("a", "2025-08-01", 1, [.4, .35, .25], [.25, .50, .25]),
            ("b", "2025-08-02", 0, [.5, .25, .25], [.3, .40, .30]),
        ]
        for arm, p in zip(experiment.ARMS, (base, candidate), strict=True)
    ]
    result = json.loads(json.dumps(experiment.summary(arms), allow_nan=False))
    assert result["outcome_flips"]["draw"]["wrong_to_right"] == 1
    assert result["outcome_flips"]["home"]["right_to_wrong"] == 1
