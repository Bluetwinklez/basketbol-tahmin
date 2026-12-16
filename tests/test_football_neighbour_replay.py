"""Time and orientation contracts for the research-only neighbour replay."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np

from scripts.evaluate_football_neighbours import adjust


T = datetime(2026, 12, 1, tzinfo=timezone.utc)


def game(p, label=1, known=None):
    return SimpleNamespace(probabilities=p, outcome=label, known_at=known, frozen_at=T)


def test_equal_or_future_capture_cannot_fill_minimum():
    target = game((.40, .30, .30))
    priors = [game((.40, .30, .30), known=T - timedelta(seconds=1)) for _ in range(29)]
    invalid = [game((.40, .30, .30), known=t)
               for t in (T, T + timedelta(seconds=1), None)]
    adjusted, n = adjust([target, *priors, *invalid])[0]
    assert n == 29
    np.testing.assert_array_equal(adjusted, target.probabilities)


def test_mirror_orientation_preserves_favourite_labels():
    prior = T - timedelta(seconds=1)
    priors = [game((.40, .30, .30), 0, prior) for _ in range(15)]
    priors += [game((.30, .30, .40), 2, prior) for _ in range(15)]
    left, right = game((.40, .30, .30)), game((.30, .30, .40))
    (a, n), (b, m) = adjust([left, right, *priors])[:2]
    assert n == m == 30
    assert a[0] > .40
    np.testing.assert_allclose(a, b[::-1])
    np.testing.assert_allclose(a.sum(), 1)


def test_distant_favourites_cannot_fill_minimum():
    target = game((.40, .30, .30))
    priors = [game((.80, .10, .10), known=T - timedelta(seconds=1)) for _ in range(40)]
    adjusted, n = adjust([target, *priors])[0]
    assert n == 0
    np.testing.assert_array_equal(adjusted, target.probabilities)


def test_equal_sides_keep_reference():
    target = game((.35, .30, .35))
    priors = [game((.36, .30, .34), known=T - timedelta(seconds=1)) for _ in range(40)]
    adjusted, n = adjust([target, *priors])[0]
    assert n == 0
    np.testing.assert_array_equal(adjusted, target.probabilities)
