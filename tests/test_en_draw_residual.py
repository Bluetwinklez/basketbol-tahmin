import numpy as np
import pytest

from scripts.evaluate_en_draw_residual import adjust, club_residuals, fit_offset


def fixture(i, day, home, away, result):
    return dict(event_id=i, day=day, home=home, away=away, y=result, p=[.45, .25, .30])


def test_never_uses_current_or_previous_day_results_and_shrinks_one_club():
    r = [
        fixture(1, '2026-01-01', 'A', 'B', 1),
        fixture(2, '2026-01-01', 'A', 'C', 2),
        fixture(3, '2026-01-02', 'A', 'C', 0),
        fixture(4, '2026-01-03', 'A', 'D', 0),
    ]
    x = club_residuals(r[::-1])
    assert [x[i] for i in (1, 2, 3)] == [0, 0, 0]
    assert x[4] == pytest.approx((.75-.25) / 14 / 2)
    r[-1]['y'] = 1
    assert club_residuals(r) == x


def test_expired_match_does_not_enter_club_form():
    a = fixture(1, '2024-01-01', 'A', 'B', 1)
    b = fixture(2, '2025-01-02', 'A', 'C', 0)
    assert club_residuals([a, b])[2] == 0
    with pytest.raises(ValueError, match='Duplicate'):
        club_residuals([a, a])


def test_adjustment_preserves_home_away_odds_and_normalization():
    p = [.45, .25, .30]
    c = adjust(p, .2)
    assert sum(c) == pytest.approx(1)
    assert c[0] / c[2] == pytest.approx(p[0] / p[2])
    assert c[1] > p[1]
    assert adjust(p, 0) == pytest.approx(p)


def test_fitting_a_fixed_prior_sample_is_deterministic():
    rows = [fixture(i, '2026-01-01', 'A', 'B', i % 2) for i in range(10)]
    signal = {i: (i % 2) * .03 for i in range(10)}
    p = fit_offset(rows, signal)
    assert np.all(np.isfinite(p)) and len(p) == 2
    assert p == pytest.approx(fit_offset(rows, signal))
