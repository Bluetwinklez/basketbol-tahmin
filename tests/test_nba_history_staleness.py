import pandas as pd
import pytest

from bbtahmin.quality import assess


def diagnostic(code, age, month=12):
    now = pd.Timestamp(year=2026, month=month, day=10, tz='UTC')
    data = pd.DataFrame([
        dict(lig=code, sezon='2026-27', ev='PHI', dep='DET',
             tarih_utc=now - pd.Timedelta(days=age + i))
        for i in range(5)
    ])
    p = dict(lig=code, ev='PHI', dep='DET', tarih_utc=(now + pd.Timedelta(hours=26)).isoformat(),
             ev_kazanir=.7, ev_skor=110., dep_skor=100., toplam=210., fark=10.,
             toplam_80=(190., 230.), fark_80=(-10., 30.))
    return assess(p, data, now=now)


def test_nba_in_season_opening_only_inputs_are_not_quality_eligible():
    q = diagnostic('NBA', 50)
    assert not q['diagnostic_gate_passed']
    assert len(q['blocking_issues']) == 2
    assert all('30 days' in note for note in q['blocking_issues'])


@pytest.mark.parametrize(('league', 'age', 'month', 'eligible'), [
    ('NBA', 30, 12, True), ('NBA', 31, 12, False), ('NBA', 31, 4, False),
    ('NBA', 31, 10, True), ('NBA', 31, 5, True), ('NBA', 61, 5, False),
    ('TR_BSL', 50, 12, True), ('TR_BSL', 61, 12, False),
])
def test_nba_guard_does_not_change_other_seasons_or_leagues(league, age, month, eligible):
    assert diagnostic(league, age, month)['diagnostic_gate_passed'] is eligible
