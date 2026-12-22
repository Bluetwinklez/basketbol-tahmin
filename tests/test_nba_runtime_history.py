import json
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin import daily, runtime_history as history, tahmin
from bbtahmin.prospective import dataset_hashes
from bbtahmin.veri import nba_schedule

SOURCE = f'{nba_schedule.ESPN}?dates=20261021'
CODES = {'NY': 'NYK', 'SA': 'SAS', 'PHX': 'PHO'}


def final(event_id='1', start='2026-10-22T00:00:00+00:00', home='BOS', away='NYK', score=(110, 100),
          captured='2026-10-22T12:00:00+00:00', **changes):
    return dict(event_id=event_id, league='NBA', home=home, away=away, start_utc=start, captured_at=captured,
                source_url=SOURCE, status='final', home_score=score[0], away_score=score[1],
                season_type=2, overtime=False) | changes


def archive_row(mac_id='NBA_202610200SAS', start='2026-10-21T01:30Z', home='SAS', away='OKC', score=(104, 116), lig='NBA'):
    return dict(mac_id=mac_id, lig=lig, sezon='2026-27', tarih_utc=pd.Timestamp(start), ev=home, dep=away,
                ev_skor=score[0], dep_skor=score[1], uzatma=False, tarafsiz_saha=False, asama='normal', kaynak='archive')


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    pd.DataFrame([archive_row()]).to_parquet('data/maclar.parquet', index=False)


def event(event_id, start, codes=('BOS', 'NY'), scores=(110, 100), season=2, kind='STD', period=4,
          state='post', name='STATUS_FINAL'):
    teams = [dict(homeAway=side, score=str(score), team=dict(abbreviation=code, displayName=code))
             for side, code, score in zip(('home', 'away'), codes, scores)]
    return dict(id=event_id, date=start, season=dict(year=2027, type=season), competitions=[dict(
        type=dict(abbreviation=kind), competitors=teams,
        status=dict(period=period, type=dict(state=state, name=name, completed=name == 'STATUS_FINAL')))])


def board(*events):
    return dict(leagues=[dict(abbreviation='NBA')], events=list(events))


@pytest.fixture
def boards(project, monkeypatch):
    """Serve dated boards; unlisted dates are empty. Returns (boards, requested dates)."""
    served, calls = {}, []

    class Clock(pd.Timestamp):
        @classmethod
        def now(cls, tz=None):
            return pd.Timestamp('2026-11-24T15:00:00Z').tz_convert(tz)

    class Http:
        def get(self, url, nba=False, refresh=False):
            assert nba and refresh
            day = url[-8:]
            calls.append(f'{day[:4]}-{day[4:6]}-{day[6:]}')
            value = served.get(calls[-1], board())
            if isinstance(value, Exception):
                raise value
            return json.dumps(value).encode()

    monkeypatch.setattr(pd, 'Timestamp', Clock)
    monkeypatch.setattr(nba_schedule, 'CachedHTTP', Http)
    return served, calls


def test_overlay_row_follows_archive_conventions(project):
    history.refresh_nba([final(start='2027-05-02T00:30:00+00:00', captured='2027-05-02T05:00:00+00:00',
                               season_type=3, overtime=True, neutral_site=True)], set(), '2026-10-20')
    row = history.load().set_index('mac_id').loc['NBA_202705010BOS']
    assert (row.lig, row.sezon, row.ev, row.dep, row.ev_skor, row.dep_skor) == ('NBA', '2026-27', 'BOS', 'NYK', 110, 100)
    assert row.uzatma and row.tarafsiz_saha and row.asama == 'playoff'


def test_as_of_uses_capture_time(project):
    history.refresh_nba([final(), final('2', '2026-10-23T00:00:00+00:00', captured='2026-10-24T09:00:00+00:00')],
                        set(), '2026-10-20')
    visible = lambda moment: set(history.load(as_of=moment).mac_id) - {'NBA_202610200SAS'}
    assert visible('2026-10-22T11:59:59Z') == set()
    assert visible('2026-10-22T12:00:00Z') == {'NBA_202610210BOS'}
    assert visible('2026-10-24T09:00:00Z') == {'NBA_202610210BOS', 'NBA_202610220BOS'}
    assert len(history.load()) == 3


def test_opener_with_other_tipoff_is_counted_once_and_archive_is_untouched(project):
    before = Path('data/maclar.parquet').read_bytes()
    opener = final('0', '2026-10-21T01:50:00+00:00', 'SAS', 'OKC', (104, 116))
    report = history.refresh_nba([opener, final()], set(), '2026-10-20')
    games = history.load()
    assert report['games'] == 1 and len(games) == 2 and games.mac_id.is_unique
    assert games.set_index('mac_id').tarih_utc['NBA_202610200SAS'] == pd.Timestamp('2026-10-21T01:30Z')
    assert Path('data/maclar.parquet').read_bytes() == before


@pytest.mark.parametrize('changed', [
    dict(home='SAS', away='OKC', score=(105, 116)), dict(home='OKC', away='SAS', score=(116, 104)),
    dict(home='SAS', away='BOS', score=(104, 116))])
def test_archive_conflict_raises_and_writes_nothing(project, changed):
    with pytest.raises(ValueError, match='conflicts'):
        history.refresh_nba([final('0', '2026-10-21T01:50:00+00:00', **changed)], set(), '2026-10-20')
    assert not history.NBA_PATH.exists()


def test_later_archive_conflict_is_not_hidden(project):
    history.refresh_nba([final()], set(), '2026-10-20')
    pd.DataFrame([archive_row('NBA_202610210BOS', '2026-10-22T00:00Z', 'BOS', 'NYK', (111, 100))]).to_parquet(
        'data/maclar.parquet', index=False)
    with pytest.raises(ValueError, match='conflicts'):
        history.load()


def test_repeat_keeps_first_capture_and_changed_score_raises(project):
    history.refresh_nba([final()], set(), '2026-10-20')
    stored = history.NBA_PATH.read_bytes()
    history.refresh_nba([final(captured='2026-10-23T12:00:00+00:00')], {'2026-10-21'}, '2026-10-20')
    assert history.NBA_PATH.read_bytes() == stored
    assert history.nba_complete_dates() == {'2026-10-21'}
    with pytest.raises(ValueError, match='conflicts'):
        history.refresh_nba([final(score=(112, 100))], set(), '2026-10-20')
    assert history.NBA_PATH.read_bytes() == stored


@pytest.mark.parametrize('changes', [
    dict(season_type=1), dict(season_type=None), dict(status='scheduled'), dict(home_score=100),
    dict(away_score=0), dict(captured_at='2026-10-22T00:00:00+00:00'), dict(overtime=None)])
def test_invalid_finals_are_rejected(project, changes):
    with pytest.raises(ValueError, match='Invalid NBA final'):
        history.refresh_nba([final(**changes)], set(), '2026-10-20')


def test_changed_overlay_invalidates_recorded_dates(project):
    history.refresh_nba([final()], {'2026-10-21'}, '2026-10-20')
    history.NBA_PATH.unlink()
    assert history.nba_complete_dates() == set()


def test_preseason_and_all_star_games_are_excluded():
    payload = board(event('1', '2026-10-05T23:00Z', season=1, codes=('BOS', 'REAL')),
                    event('2', '2027-02-14T22:00Z', kind='ALLSTAR', codes=('STARS', 'WORLD')),
                    event('3', '2027-04-14T23:30Z', season=5, period=5))
    fixtures, results = nba_schedule.parse_espn(payload, '2027-04-15T12:00Z', SOURCE)
    assert not fixtures and [(r['event_id'], r['season_type'], r['overtime']) for r in results] == [('3', 5, True)]


def test_backfill_is_capped_newest_first_and_resumes(boards, monkeypatch):
    served, calls = boards
    monkeypatch.setattr(nba_schedule, 'BACKFILL_CAP', 20)
    served['2026-11-01'] = board(event('1', '2026-11-02T00:00Z'))
    served['2026-10-25'] = board(event('2', '2026-10-26T00:00Z', codes=('PHX', 'NY')))
    served['2026-11-20'] = board(event('3', '2026-11-21T00:00Z'))
    first = daily.refresh(['NBA'])['NBA']
    assert first['status'] == 'refreshed' and len(calls) == 14 + 20
    assert calls[14] == '2026-11-17' and calls[-1] == '2026-10-29'
    assert first['history']['games'] == 2 and first['history']['missing_dates'][0] == '2026-10-28'
    assert 'still missing' in daily.nba_history_warnings([], first)[0]
    calls.clear()
    second = daily.refresh(['NBA'])['NBA']
    assert calls[14:] == [f'2026-10-{day}' for day in range(28, 19, -1)]
    assert second['history']['games'] == 3 and second['history']['missing_dates'] == []
    calls.clear()
    assert daily.refresh(['NBA'])['NBA']['history']['boards_backfilled'] == 0 and len(calls) == 14


def test_unfinished_board_is_read_again(boards):
    served, calls = boards
    served['2026-11-10'] = board(event('1', '2026-11-11T00:00Z', state='in', name='STATUS_IN_PROGRESS'),
                                event('2', '2026-11-11T00:00Z', codes=('PHX', 'SA'), name='STATUS_POSTPONED'))
    served['2026-11-11'] = board(event('3', '2026-11-12T00:00Z', name='STATUS_POSTPONED'))
    results, complete, error = nba_schedule.backfill(['2026-11-11', '2026-11-10'])
    assert (results, complete, error) == ([], {'2026-11-11'}, None)


def test_failed_backfill_is_reported_keeps_progress_and_snapshot(boards):
    served, _ = boards
    served['2026-11-17'] = board(event('1', '2026-11-18T00:00Z'))
    served['2026-11-16'] = RuntimeError('sample outage')
    outcome = daily.refresh(['NBA'])['NBA']
    assert outcome['status'] == 'failed' and '2026-11-16: RuntimeError: sample outage' in outcome['error']
    assert len(history.load()) == 2 and '2026-11-17' in history.nba_complete_dates()
    assert Path('data/schedules/NBA.json').exists()


def test_overlay_failure_does_not_block_other_leagues(boards, monkeypatch):
    from bbtahmin.veri import korea
    monkeypatch.setattr(korea, 'collect_live', lambda hours: None)
    monkeypatch.setattr(history, 'refresh_nba', lambda *a: (_ for _ in ()).throw(ValueError('sample conflict')))
    outcomes = daily.refresh(['NBA', 'KBL'])
    assert outcomes['KBL']['status'] == 'refreshed'
    assert outcomes['NBA'] == dict(status='failed', error='ValueError: sample conflict')


def test_stale_history_is_a_visible_warning(project):
    Path('data/schedules').mkdir()
    recent = final('9', '2026-10-24T02:00:00+00:00', captured='2026-10-24T09:00:00+00:00')
    ordinary = final('8', '2026-10-23T02:00:00+00:00', captured='2026-10-23T09:00:00+00:00')
    assert daily.nba_history_warnings([ordinary]) == []
    Path('data/schedules/NBA.json').write_text(json.dumps(dict(fixtures=[], results=[recent])), encoding='utf8')
    report = daily.run(['NBA'], now='2026-10-24T12:00Z')
    assert report['warnings'][0]['league'] == 'NBA' and 'stale' in report['warnings'][0]['reason']
    assert 'Warning (NBA)' in Path('rapor/daily/latest.md').read_text(encoding='utf8')
    history.refresh_nba([recent], set(), '2026-10-20')
    assert 'warnings' not in daily.run(['NBA'], now='2026-10-24T12:00Z')


def test_nba_model_reads_overlay_and_forecast_records_its_hash(project, monkeypatch):
    history.refresh_nba([final()], set(), '2026-10-20')

    def features(data, **kwargs):
        assert 'NBA_202610210BOS' in set(data.mac_id)
        raise RuntimeError('Overlay reached the model')

    monkeypatch.setattr(tahmin, 'parametreler', lambda *a, **k: (dict(k=20, home_advantage=50, shrink=.25), .2))
    monkeypatch.setattr(tahmin, 'build_features', features)
    with pytest.raises(RuntimeError, match='Overlay reached'):
        tahmin._tahmin_et('NBA', [('BOS', 'NYK')], '2026-10-25T00:00Z')
    assert 'data/recent/NBA.parquet' in dataset_hashes()


def test_euroleague_rows_do_not_depend_on_nba_overlay(project):
    pd.DataFrame([archive_row(), archive_row('E1', '2026-10-15T18:00Z', 'OLY', 'ULK', (80, 70), 'E')]).to_parquet(
        'data/maclar.parquet', index=False)
    Path('data/recent').mkdir()
    extra = archive_row('E2', '2026-10-16T18:00Z', 'ULK', 'OLY', (81, 70), 'E')
    pd.DataFrame([extra | dict(captured_at_utc=pd.Timestamp('2026-10-17T09:00Z'))]).to_parquet(history.PATH, index=False)
    euro = lambda **k: history.load(**k).query("lig == 'E'")[['mac_id', 'tarih_utc', 'ev', 'dep', 'ev_skor']].reset_index(drop=True)
    alone = euro(), euro(as_of='2026-10-16T20:00Z')
    history.refresh_nba([final()], set(), '2026-10-20')
    pd.testing.assert_frame_equal(alone[0], euro())
    pd.testing.assert_frame_equal(alone[1], euro(as_of='2026-10-16T20:00Z'))
    assert alone[0].mac_id.tolist() == ['E1', 'E2'] and alone[1].mac_id.tolist() == ['E1']


def test_replay_uses_only_games_finished_before_the_freeze():
    from scripts.evaluate_nba_fresh_history import finished_before
    overlay = pd.DataFrame([dict(mac_id=str(hour), tarih_utc=pd.Timestamp(f'2026-12-09T{hour}:00Z')) for hour in (16, 17, 18)])
    assert finished_before(overlay, '2026-12-09T21:00:00Z').mac_id.tolist() == ['16', '17']
    assert finished_before(overlay, '2026-12-09T20:59:59Z').mac_id.tolist() == ['16']
