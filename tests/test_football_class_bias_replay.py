from types import SimpleNamespace

import numpy as np

from scripts.evaluate_football_class_bias import MIN_PRIORS, adjust


def game(frozen, known, label=1):
    return SimpleNamespace(frozen_at=frozen, known_at=known, probabilities=(.45, .25, .30), outcome=label)


def test_correction_excludes_equal_future_and_unobserved_results():
    target = game(100, 120, 2)
    earlier = [game(1, 2) for _ in range(MIN_PRIORS)]
    other = [game(1, 100, 0), game(1, 101, 0), game(1, None, 0)]
    arms = [adjust([target, *earlier])[0], adjust([*other, target, *earlier])[len(other)]]
    for p, prior in arms:
        assert prior == MIN_PRIORS
        assert np.isclose(p.sum(), 1)
        assert p[1] > target.probabilities[1]
    np.testing.assert_array_equal(arms[0][0], arms[1][0])


def test_insufficient_evidence_preserves_all_frozen_probabilities():
    target = game(100, None)
    cohort = [game(1, 2) for _ in range(MIN_PRIORS - 1)] + [target]
    p, count = adjust(cohort)[-1]
    assert count == MIN_PRIORS - 1
    np.testing.assert_array_equal(p, target.probabilities)
