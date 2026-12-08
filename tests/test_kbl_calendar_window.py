"""Keep KBL fixture identity and coverage across KST/UTC New Year."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest

from bbtahmin import daily
from bbtahmin.veri import asia, korea

SEASON = dict(seasonCode=49, seasonName='2026-2027', seasonGrade=1, gameCode='01',
              glkey='S49G01', gamedateStart='20261003', gamedateEnd='20270409')
ARCHIVE = Path('data/asia/KBL.parquet')


def row(number, date, clock, *, final=False):
    return dict(seasonCode=49, seasonName1='2026-2027', glkey='S49G01',
                gmkey=f'S49G01N{number}', gameNo=number, seasonGrade=1, gameCode='01',
                gameDate=date, gameStart=clock, tcodeH='16', tcodeA='50',
                tnameH='DB', tnameA='LG', tnameFH='Wonju DB', tnameFA='Changwon LG',
                isStarted=int(final), isEnded=int(final), playingQuarter='X' if final else None,
                scoreH=80 if final else 0, scoreA=77 if final else 0)


def seed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    games, *_ = korea.parse([row(1, '20261003', '1900', final=True)], {49: SEASON},
                            '2026-10-04T00:00Z')
    asia.save('KBL', games, {}, {'sources': ['original']}, [])


def fake_source(monkeypatch, rows, requests):
    def get(path, refresh=False):
        assert refresh
        if path == 'season/list':
            return [SEASON]
        if path == 'common/teamList':
            return []
        bounds = parse_qs(urlsplit(path).query)
        requests.append(bounds)
        if isinstance(rows, Exception):
            raise rows
        return rows
    monkeypatch.setattr(korea, 'get', get)


def outputs():
    return {str(p): p.read_bytes() for base in ('data/asia', 'docs/kanit/asia_data')
            for p in Path(base).glob('*') if p.is_file()}


def test_daily_uses_kst_window_passes_horizon_and_preserves_final_archive(tmp_path, monkeypatch):
    seed(tmp_path, monkeypatch)
    before = ARCHIVE.read_bytes()
    calls = []
    fake_source(monkeypatch, [row(126, '20261231', '1900'), row(128, '20270101', '1400'),
                              row(129, '20270101', '1800')], calls)
    monkeypatch.setattr(korea, '_utc_now', lambda: pd.Timestamp('2026-12-31T06:30Z'), raising=False)
    report = daily.run(['KBL'], output='ledger', update=True, hours=24, threshold=1)
    assert report['sources']['KBL']['status'] == 'refreshed'
    assert calls == [{'fromDate': ['20260101'], 'toDate': ['20270101'], 'seasonGrade': ['1']}]
    fixtures, results = daily.source_facts('KBL')
    assert [f['event_id'] for f in fixtures] == ['KBL_S49G01N126', 'KBL_S49G01N128']
    assert [r['event_id'] for r in results] == ['KBL_S49G01N1']
    assert ARCHIVE.read_bytes() == before


def test_kst_new_year_starts_before_utc_year_and_filters_elapsed_tip(tmp_path, monkeypatch):
    seed(tmp_path, monkeypatch)
    calls = []
    fake_source(monkeypatch, [row(127, '20270101', '0000'), row(128, '20270101', '1400'),
                              row(129, '20270101', '1430')], calls)
    monkeypatch.setattr(korea, '_utc_now', lambda: pd.Timestamp('2026-12-31T15:00Z'))
    korea.collect_live(hours=14)
    assert calls == [{'fromDate': ['20261225'], 'toDate': ['20270101'], 'seasonGrade': ['1']}]
    fixtures, _ = daily.source_facts('KBL')
    assert [(f['event_id'], f['start_utc']) for f in fixtures] == [
        ('KBL_S49G01N128', '2027-01-01T05:00:00+00:00')]


@pytest.mark.parametrize('response, error', [
    ([], 'Empty or invalid'),
    ({'items': []}, 'Empty or invalid'),
    ([None], 'Malformed'),
    ([row(128, '20270102', '1400')], 'outside requested'),
    ([row(128, '20270101', '1400')] * 2, 'Duplicate KBL'),
    ([dict(row(128, '20270101', '1400'), isEnded=1)], 'Invalid KBL live status'),
    ([dict(row(128, '20270101', '1400'), gmkey='S49G01N130')], 'game/competition key conflict'),
    (TimeoutError('KBL upstream timed out'), 'timed out'),
])
def test_unusable_response_does_not_replace_snapshots(tmp_path, monkeypatch, response, error):
    seed(tmp_path, monkeypatch)
    before = outputs()
    fake_source(monkeypatch, response, [])
    monkeypatch.setattr(korea, '_utc_now', lambda: pd.Timestamp('2026-12-31T06:30Z'))
    report = daily.refresh(['KBL'], hours=24)
    assert report['KBL']['status'] == 'failed'
    assert error in report['KBL']['error']
    assert outputs() == before


def test_fixture_only_requires_existing_archive_and_explicit_kbl_opt_in(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    schedule = [row(128, '20270101', '1400')]
    fake_source(monkeypatch, schedule, [])
    monkeypatch.setattr(korea, '_utc_now', lambda: pd.Timestamp('2026-12-31T06:30Z'))
    assert daily.refresh(['KBL'], hours=24)['KBL']['status'] == 'failed'
    assert not outputs()
    seed(tmp_path, monkeypatch)
    before = outputs()
    with pytest.raises(ValueError, match='No verified final'):
        asia.save('KBL', [], {}, {}, schedule)
    with pytest.raises(ValueError, match='No verified final'):
        asia.save('JP_B1', [], {}, {}, schedule, allow_kbl_fixture_only=True)
    assert outputs() == before


def test_verified_final_and_schedule_are_published_together(tmp_path, monkeypatch):
    seed(tmp_path, monkeypatch)
    before = ARCHIVE.read_bytes()
    fake_source(monkeypatch, [row(2, '20261004', '1900', final=True),
                              row(3, '20261006', '1900')], [])
    monkeypatch.setattr(korea, '_utc_now', lambda: pd.Timestamp('2026-10-05T10:00Z'))
    korea.collect_live(hours=24)
    fixtures, results = daily.source_facts('KBL')
    assert [f['event_id'] for f in fixtures] == ['KBL_S49G01N3']
    assert [g['event_id'] for g in results] == ['KBL_S49G01N1', 'KBL_S49G01N2']
    assert ARCHIVE.read_bytes() != before
