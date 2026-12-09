import pandas as pd
import pytest

from scripts.audit_nba_rest_adjustment import add_adjustment, fit_prior, workload


def calendar(rows):
    frame = pd.DataFrame(rows, columns=['mac_id', 'tarih_utc', 'ev', 'dep'])
    return frame.assign(tarih_utc=pd.to_datetime(frame.tarih_utc, utc=True))


def test_rest_counts_only_past_tip_times_and_never_scores():
    rows = calendar([
        ('away-short', '2025-12-01 03:00', 'AWAY', 'OTHER1'),
        ('home-rested', '2025-11-30 00:00', 'HOME', 'OTHER2'),
        ('target', '2025-12-02 03:00', 'HOME', 'AWAY'),
        ('future', '2025-12-02 15:00', 'HOME', 'AWAY'),
    ])
    assert workload(rows, ['target'])['target'] == 1
    assert workload(rows.iloc[:3].assign(ev_skor=999), ['target'])['target'] == 1
    assert add_adjustment(.6, 1, .2) > .6
    assert add_adjustment(.6, -1, .2) < .6
    assert add_adjustment(.6, 0, .2) == pytest.approx(.6)


def test_simultaneous_or_overlapping_games_are_not_inferred():
    rows = calendar([
        ('a', '2025-12-02 00:00', 'HOME', 'OTHER2'),
        ('b', '2025-12-01 03:00', 'AWAY', 'OTHER1'),
        ('target', '2025-12-02 03:00', 'HOME', 'AWAY'),
    ])
    with pytest.raises(ValueError, match='Too-short interval'):
        workload(rows, ['target'])
    rows.loc[0, 'tarih_utc'] = rows.loc[2, 'tarih_utc']
    with pytest.raises(ValueError, match='Simultaneous'):
        workload(rows, ['target'])


def test_evaluation_outcomes_do_not_enter_fit():
    old = pd.DataFrame({'p': [.5, .5, .6], 'x': [1, -1, 0], 'home_win': [1, 0, 1]})
    recent = old.assign(home_win=1-old.home_win)
    expected = fit_prior({2022: old, 2023: old})
    assert expected > 0
    assert fit_prior({2022: old, 2023: old, 2024: recent, 2025: recent}) == expected
