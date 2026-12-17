"""Use only known pre-freeze labels and keep all fallback rows."""

import pandas as pd
import pytest

from bbtahmin.live_scorecard import Game
from scripts.evaluate_football_shared_goals import MIN_PRIOR, Row, adjusted, earlier_covariance

FREEZE = pd.Timestamp("2026-12-17T08:00:00Z")


def row(i, known=None, final=(1, 1), expected=(1.3, 1.3), league="EN1"):
    g = Game(league, str(i), FREEZE, known, 1, (.38, .32, .30), None)
    return Row(g, expected, final)


def test_excludes_target_equal_future_and_unknown_receipts():
    prior = FREEZE - pd.Timedelta(seconds=1)
    rows = [row(i, prior) for i in range(MIN_PRIOR - 1)]
    rows += [row(99, prior), row(100, FREEZE), row(101, FREEZE + pd.Timedelta(seconds=1)), row(102)]
    target = row(99)
    assert adjusted(target, rows) == (target.game.probabilities, MIN_PRIOR - 1, 0.)


def test_pooled_shared_component_increases_draw_and_preserves_mass():
    prior = FREEZE - pd.Timedelta(seconds=1)
    roster = [row(i, prior, final=(i % 2 * 3,) * 2, league="EN2") for i in range(MIN_PRIOR)]
    target = row(99)
    p, used, shared = adjusted(target, roster)
    assert shared == .30 and used == MIN_PRIOR
    assert sum(p) == pytest.approx(1.)
    assert p[1] > target.game.probabilities[1]


def test_negative_residual_covariance_keeps_reference():
    prior = FREEZE - pd.Timedelta(seconds=1)
    roster = [row(i, prior, final=(i % 2 * 3, (1 - i % 2) * 3)) for i in range(MIN_PRIOR)]
    target = row(99)
    assert earlier_covariance(target, roster) == (0., MIN_PRIOR)
    assert adjusted(target, roster)[0] == target.game.probabilities
