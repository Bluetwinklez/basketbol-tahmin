import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from bbtahmin import daily, tahmin
from bbtahmin.veri import nba_schedule


NOW = '2026-11-24T01:00:00Z'
SOURCE = f'{nba_schedule.ESPN}?dates=20261123'
SNAPSHOT = Path('data/schedules/NBA.json')


def event(event_id, date, state, name, completed=False, codes=('BKN', 'PHX'), scores=(None, None)):
    competitors = [
        dict(homeAway='away', team=dict(abbreviation=codes[1], displayName='Away Team')),
        dict(homeAway='home', team=dict(abbreviation=codes[0], displayName='Home Team')),
    ]
    if scores[0] is not None:
        competitors[0]['score'], competitors[1]['score'] = map(str, reversed(scores))
    return dict(id=event_id, date=date, competitions=[dict(
        competitors=competitors, status=dict(type=dict(state=state, name=name, completed=completed)))])


def scoreboard(*events):
    return dict(leagues=[dict(abbreviation='NBA')], events=list(events))


def scheduled():
    return event('401001', '2026-11-24T02:00Z', 'pre', 'STATUS_SCHEDULED')


def final():
    return event('401002', '2026-11-23T00:00Z', 'post', 'STATUS_FINAL',
                 completed=True, codes=('GS', 'NY'), scores=(112, 107))


def test_parse_scheduled_and_final_event_provenance():
    live = event('401003', '2026-11-24T00:30Z', 'in', 'STATUS_IN_PROGRESS', scores=(41, 34))
    postponed = event('401004', '2026-11-24T03:00Z', 'pre', 'STATUS_POSTPONED')
    fixtures, results = nba_schedule.parse_espn(scoreboard(scheduled(), final(), live, postponed), NOW, SOURCE)
    assert fixtures == [dict(event_id='401001', league='NBA', home='BRK', away='PHO',
                             home_name='Home Team', away_name='Away Team',
                             start_utc='2026-11-24T02:00:00+00:00', captured_at='2026-11-24T01:00:00+00:00',
                             source_url=SOURCE, status='scheduled')]
    assert results == [dict(event_id='401002', league='NBA', home='GSW', away='NYK',
                            home_name='Home Team', away_name='Away Team',
                            start_utc='2026-11-23T00:00:00+00:00', captured_at='2026-11-24T01:00:00+00:00',
                            source_url=SOURCE, status='final', home_score=112, away_score=107)]


@pytest.mark.parametrize('neutral,notes', [
    (True, []),
    (None, [dict(type='event', headline='NBA Cup Championship')]),
    (False, [dict(type='event', headline='NBA Cup Championship')]),
])
def test_neutral_nba_fixture_does_not_use_ordinary_home_model(tmp_path, monkeypatch, neutral, notes):
    clock = '2026-12-08T22:00Z'
    semi = event('401937079', '2026-12-09T00:00Z', 'pre', 'STATUS_SCHEDULED',
                 codes=('ATL', 'BOS'))
    semi['competitions'][0].update(neutralSite=False, notes=[
        dict(type='event', headline='NBA Cup - Semifinals')])
    cup = event('401909456', '2026-12-12T01:00Z', 'pre', 'STATUS_SCHEDULED',
                codes=('MEM', 'ATL'))
    cup['competitions'][0]['notes'] = notes
    if neutral is not None:
        cup['competitions'][0]['neutralSite'] = neutral
    fixtures, results = nba_schedule.parse_espn(scoreboard(semi, cup), clock, SOURCE)
    assert len(fixtures) == 2 and not results

    monkeypatch.chdir(tmp_path)
    SNAPSHOT.parent.mkdir(parents=True)
    SNAPSHOT.write_text(json.dumps(dict(fixtures=fixtures, results=results)), encoding='utf8')
    calls = []

    def predict(league, teams, start):
        calls.append((league, teams, start))
        home, away = teams[0]
        return [dict(lig=league, ev=home, dep=away, tarih_utc=start, model='test',
                     ev_kazanir=.7, ev_skor=110., dep_skor=100., fark=10., toplam=210.,
                     fark_80=[-5., 25.], toplam_80=[180., 240.], selection_eligible=True)]

    monkeypatch.setattr(tahmin, 'tahmin_et', predict)
    report = daily.run(['NBA'], now=clock, hours=96)
    assert calls == [('NBA', [('ATL', 'BOS')], '2026-12-09T00:00:00+00:00')]
    assert fixtures[1]['neutral_site'] is True
    assert report['upcoming'][0]['record_status'] == 'new_immutable'
    assert len(list(Path('rapor/daily/forecasts').glob('*.json'))) == 1
    assert report['skipped'] == [dict(
        league='NBA', event_id='401909456',
        reason='Neutral NBA venue; ordinary home-court forecast not recorded')]


def test_unknown_tricodes_are_reported_together():
    unknown = event('401005', '2026-11-24T02:00Z', 'pre', 'STATUS_SCHEDULED', codes=('ZZZ', 'XYZ'))
    with pytest.raises(ValueError, match='Unknown ESPN NBA team tricodes: XYZ, ZZZ'):
        nba_schedule.parse_espn(scoreboard(scheduled(), unknown), NOW, SOURCE)


def test_refresh_fetches_dated_boards_and_keeps_snapshot_on_failure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    clock = pd.Timestamp(NOW)
    monkeypatch.setattr(nba_schedule, 'pd', SimpleNamespace(
        Timestamp=SimpleNamespace(now=lambda tz: clock.tz_convert(tz))))
    calls = []

    def get(self, url, nba=False, robots=True, refresh=False):
        assert nba and robots and refresh
        calls.append(url)
        if url.endswith('20261117'):
            # An older completed game should be found after an interrupted refresh.
            stale_fixture = event('401099', '2026-11-26T00:00Z', 'pre', 'STATUS_SCHEDULED')
            older = final()
            older['date'] = '2026-11-18T00:00Z'
            payload = scoreboard(older, stale_fixture)
        elif url == SOURCE:
            payload = scoreboard(scheduled())
        else:
            payload = scoreboard()
        return json.dumps(payload).encode()

    monkeypatch.setattr(nba_schedule.CachedHTTP, 'get', get)
    # The model overlay has its own tests in test_nba_runtime_history.py.
    monkeypatch.setattr(daily, 'refresh_nba_history', lambda results, complete: {})
    assert daily.refresh(['NBA'])['NBA']['status'] == 'refreshed'
    assert calls == [f'{nba_schedule.ESPN}?dates={day}' for day in (
        '20261117', '20261118', '20261119', '20261120', '20261121',
        '20261122', '20261123', '20261124', '20261125', '20261126',
        '20261127', '20261128', '20261129', '20261130')]
    fixtures, results = daily.source_facts('NBA')
    assert [row['source_url'] for row in fixtures + results] == [SOURCE, calls[0]]
    original = SNAPSHOT.read_bytes()

    def fail(self, url, **kwargs):
        if url.endswith('20261130'):
            raise RuntimeError('sample provider failure')
        return get(self, url, **kwargs)

    monkeypatch.setattr(nba_schedule.CachedHTTP, 'get', fail)
    assert daily.refresh(['NBA'])['NBA']['status'] == 'failed'
    assert SNAPSHOT.read_bytes() == original
    assert list(SNAPSHOT.parent.iterdir()) == [SNAPSHOT]


def test_daily_includes_nba_when_snapshot_exists_and_settles_only_final(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []

    def predict(league, teams, start):
        calls.append((league, teams, start))
        home, away = teams[0]
        return [dict(lig=league, ev=home, dep=away, tarih_utc=start, model='test',
                     ev_kazanir=.7, ev_skor=110., dep_skor=100., fark=10., toplam=210.,
                     fark_80=[-5., 25.], toplam_80=[180., 240.], selection_eligible=True)]

    monkeypatch.setattr(tahmin, 'tahmin_et', predict)
    assert 'NBA' in daily.LEAGUES
    missing = daily.run(['NBA'], now=NOW)
    assert not missing['upcoming'] and not calls
    assert missing['skipped'] == [dict(league='NBA', reason='No NBA schedule snapshot; run with --guncelle')]

    SNAPSHOT.parent.mkdir(parents=True)

    def write_capture(payload, captured):
        fixtures, results = nba_schedule.parse_espn(payload, captured, SOURCE)
        SNAPSHOT.write_text(json.dumps(dict(fixtures=fixtures, results=results)), encoding='utf8')
        assert daily.source_facts('NBA') == (fixtures, results)

    write_capture(scoreboard(scheduled()), '2026-11-22T23:00Z')
    stale = daily.run(['NBA'], now=NOW)
    assert not stale['upcoming'] and not calls
    assert 'stale' in stale['skipped'][0]['reason']

    write_capture(scoreboard(scheduled()), NOW)
    first = daily.run(['NBA'], now=NOW)
    assert [entry['record_status'] for entry in first['upcoming']] == ['new_immutable']
    assert calls == [('NBA', [('BRK', 'PHO')], '2026-11-24T02:00:00+00:00')]

    write_capture(scoreboard(event('401001', '2026-11-24T02:00Z', 'in', 'STATUS_IN_PROGRESS',
                                   scores=(41, 34))), '2026-11-24T03:00Z')
    live_report = daily.run(['NBA'], now='2026-11-24T03:00Z')
    assert not live_report['upcoming']
    assert live_report['performance']['pending_games'] == 1

    write_capture(scoreboard(event('401001', '2026-11-24T02:00Z', 'post', 'STATUS_FINAL',
                                   completed=True, scores=(112, 107))), '2026-11-24T05:00Z')
    final_report = daily.run(['NBA'], now='2026-11-24T05:00Z')
    assert final_report['performance']['settled_games'] == 1


@pytest.mark.parametrize('conflict', [False, True])
def test_collect_cross_board_duplicate_final(monkeypatch, conflict):
    clock = pd.Timestamp(NOW)
    monkeypatch.setattr(nba_schedule, 'pd', SimpleNamespace(
        Timestamp=SimpleNamespace(now=lambda tz: clock.tz_convert(tz))))

    def get(self, url, **kwargs):
        if url.endswith('20261123') and conflict:
            payload = scoreboard(event('401002', '2026-11-23T00:00Z', 'post', 'STATUS_FINAL',
                                       completed=True, codes=('GS', 'NY'), scores=(111, 107)))
        elif url.endswith(('20261122', '20261123')):
            payload = scoreboard(final())
        else:
            payload = scoreboard()
        return json.dumps(payload).encode()

    monkeypatch.setattr(nba_schedule.CachedHTTP, 'get', get)
    if conflict:
        with pytest.raises(ValueError, match='Conflicting NBA finals across dated boards: 401002'):
            nba_schedule.collect()
    else:
        fixtures, results = nba_schedule.collect()
        assert not fixtures
        assert [row['event_id'] for row in results] == ['401002']
        assert results[0]['source_url'].endswith('20261122')


def cup_placeholder():
    row = event('401909456', '2026-11-28T01:00Z', 'pre', 'STATUS_SCHEDULED',
                codes=('TBD', 'TBD'), scores=(0, 0))
    game = row['competitions'][0]
    game['timeValid'] = True
    game['notes'] = [dict(type='event', headline='NBA Cup Championship')]
    for side, identifier in zip(game['competitors'], ('-1', '-2')):
        side['id'] = side['team']['id'] = identifier
    return row


def test_cup_placeholder_does_not_discard_real_fixtures_or_results():
    real = scoreboard(scheduled(), final())
    mixed = scoreboard(scheduled(), cup_placeholder(), final())
    assert nba_schedule.parse_espn(mixed, NOW, SOURCE) == nba_schedule.parse_espn(real, NOW, SOURCE)


@pytest.mark.parametrize('variant', ['real_team', 'wrong_ids', 'in_progress', 'final', 'missing_note',
                                    'nonzero', 'past_tip', 'duplicate_id', 'unknown_other'])
def test_only_evidenced_future_cup_placeholders_are_ignored(variant):
    placeholder = cup_placeholder()
    game = placeholder['competitions'][0]
    teams = game['competitors']
    more = []
    if variant == 'real_team':
        teams[1]['team']['abbreviation'] = 'NY'
    elif variant == 'wrong_ids':
        teams[1]['team']['id'] = '102'
    elif variant == 'final':
        game['status']['type'] = dict(state='post', name='STATUS_FINAL', completed=True)
    elif variant == 'in_progress':
        game['status']['type'] = dict(state='in', name='STATUS_IN_PROGRESS', completed=False)
    elif variant == 'missing_note':
        game.pop('notes')
    elif variant == 'nonzero':
        teams[1]['score'] = '3'
    elif variant == 'past_tip':
        placeholder['date'] = NOW
    elif variant == 'duplicate_id':
        placeholder['id'] = scheduled()['id']
    else:
        more.append(event('555', '2026-11-26T02:00Z', 'pre', 'STATUS_SCHEDULED', codes=('GS', 'ZZZ')))

    reason = {'duplicate_id': 'duplicate ESPN NBA event ID',
              'unknown_other': 'NBA team tricodes: ZZZ'}.get(variant, 'NBA team tricodes: TBD')
    with pytest.raises(ValueError, match=reason):
        nba_schedule.parse_espn(scoreboard(scheduled(), placeholder, *more), NOW, SOURCE)
