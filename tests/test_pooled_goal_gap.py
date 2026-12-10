import numpy as np

from scripts.evaluate_pooled_goal_gap import (
    arrays,
    apply_offset,
    fit_offset,
    training_rows,
)
from scripts.audit_pooled_draw_ledger import binary_report


def test_offset_preserves_away_ratio_and_draw_logodds():
    p = np.array([[0.52, 0.20, 0.28], [0.22, 0.31, 0.47]])
    x = np.array([[1.0, 0.3, 0.4], [1.0, -0.2, 0.1]])
    beta = np.array([0.11, 0.025, -0.09])
    adjusted = apply_offset(p, x, beta)
    np.testing.assert_allclose(adjusted.sum(axis=1), 1)
    np.testing.assert_allclose(adjusted[:, 0] / adjusted[:, 2], p[:, 0] / p[:, 2])
    odds = lambda v: v / (1 - v)
    np.testing.assert_allclose(odds(adjusted[:, 1]) / odds(p[:, 1]), np.exp(x @ beta))


def test_draw_features_symmetric_and_sparse_history_reverts():
    rows = [
        dict(p=[0.5, 0.2, 0.3], lh=h, la=a, y=1) for h, a in [(1.5, 0.75), (0.75, 1.5)]
    ]
    p, x = arrays(rows)
    np.testing.assert_allclose(x[0], x[1])
    np.testing.assert_allclose(apply_offset(p, x, fit_offset(rows)), p)


def test_cutoff_and_season_exclude_future_and_same_day():
    rows = [
        dict(season=s, day=d)
        for s, d in [
            ("2024-25", "2025-06-30"),
            ("2024-25", "2025-07-01"),
            ("2025-26", "2025-06-29"),
        ]
    ]
    assert training_rows(rows, "2025-26", "2025-07-01") == rows[:1]


def test_binary_majority_cannot_see_late_final():
    rows = [
        dict(
            league="EN2",
            known="2026-10-01T12:00:00+00:00",
            frozen="2026-09-01T00:00:00+00:00",
            over25=0.4,
            h=0,
            a=0,
        ),
        dict(
            league="EN2",
            known=None,
            frozen="2026-10-01T12:00:00+00:00",
            over25=0.5,
            h=2,
            a=1,
        ),
    ]
    result = binary_report(rows, "over25")
    assert result["cold_starts"] == 2 and result["historical_majority_correct"] == 1
    assert result["correct"] == 2
