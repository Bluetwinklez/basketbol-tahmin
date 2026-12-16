"""Official promotion membership and strict replay cutoff tests."""

from types import SimpleNamespace

import pandas as pd
import pytest

from scripts.evaluate_football_promotion import forecast, orientation

FREEZE = pd.Timestamp("2026-11-15", tz="UTC")


def game(probs=(0.45, 0.27, 0.28), outcome=2, known=None):
    return SimpleNamespace(frozen_at=FREEZE, known_at=known, probabilities=probs, outcome=outcome)


def test_exact_clubs_season_and_published_before_freeze():
    f = {"league": "TR1", "season": "2026-27", "home": "corum", "away": "besiktas"}
    assert orientation(f, FREEZE) == 0
    assert orientation(dict(f, home="besiktas", away="corum"), FREEZE) == 2
    assert orientation(dict(f, away="amed"), FREEZE) is None
    assert orientation(dict(f, season="2025-26"), FREEZE) is None
    assert orientation(dict(f, league="TR2"), FREEZE) is None
    assert orientation(f, pd.Timestamp("2026-06-01", tz="UTC")) is None


def test_same_time_future_and_unknown_results_excluded():
    earlier = FREEZE - pd.Timedelta(seconds=1)
    prior = [(game(known=earlier), 0)] * 11
    inadmissible = [(game(known=k), 0) for k in (None, FREEZE, FREEZE + pd.Timedelta(seconds=1))]
    assert forecast(game(), 0, prior + inadmissible) == (game().probabilities, 11)
    assert forecast(game(), None, prior + inadmissible) == (game().probabilities, 0)


def test_orientation_symmetric_and_conserves_mass():
    histories = [(game(known=FREEZE - pd.Timedelta(days=1)), 0)] * 12
    home, n = forecast(game(), 0, histories)
    away, _ = forecast(game(game().probabilities[::-1]), 2, histories)
    assert n == 12
    assert sum(home) == pytest.approx(1)
    assert home == pytest.approx(away[::-1])
    assert home[2] > game().probabilities[2]
