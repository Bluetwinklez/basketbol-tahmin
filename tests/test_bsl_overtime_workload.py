import pandas as pd
import pytest

from scripts.evaluate_bsl_overtime import overtime_delta


def frame(*rows):
    return pd.DataFrame([
        dict(mac_id=str(i), lig='TR_BSL', tarih_utc=pd.Timestamp(day, tz='UTC'),
             ev=home, dep=away, ev_skor=100 if final else None, dep_skor=90 if final else None, overtime=ot)
        for i, (day, home, away, ot, final) in enumerate(rows)
    ])


def test_only_completed_earlier_days_add_overtime_weight_with_exact_seven_day_boundary():
    games = frame(
        ('2026-01-01T12:00', 'A', 'B', True, True),
        ('2026-01-01T18:00', 'A', 'C', False, True),
        ('2026-01-05', 'C', 'D', True, False),
        ('2026-01-08', 'C', 'A', False, True),
        ('2026-01-09', 'A', 'B', False, True),
    )
    assert overtime_delta(games.iloc[::-1]).tolist() == [0, -0.125, 0, 0, 0]


@pytest.mark.parametrize('unknown', [None, 1, 'False'])
def test_unknown_overtime_cannot_be_treated_as_regulation(unknown):
    with pytest.raises(ValueError, match='explicitly known'):
        overtime_delta(frame(('2026-01-01', 'A', 'B', unknown, True)))


def test_duplicate_games_cannot_double_overtime():
    single = frame(('2026-01-01', 'A', 'B', True, True))
    with pytest.raises(ValueError, match='Duplicate'):
        overtime_delta(pd.concat([single, single]))
