"""Fixture + standings refresh is all-or-nothing for malformed provider data."""
import copy
import json
from pathlib import Path
from urllib.error import URLError

import pandas as pd
import pytest

from bbtahmin import daily
from bbtahmin.veri import competitions, turkey


def page(year, data):
    payload = {'props': {'pageProps': {
        'slug': 'basketbol-super-ligi',
        'orgData': {'activeOrganization': {'id': 393}, 'activeRound': {'addtoStandings': False},
                    'activeSeason': {'name': f'{year}/{year+1}'}},
        'data': data,
    }}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'


def tables():
    team_ids = list(turkey.BEIN_IDS)
    rows = [dict(team={'id': i, 'name': str(i)}, sportId=23,
                 position=n, played=0, won=0, lost=0, point=0, lastMatches=[])
            for n, i in enumerate(team_ids, 1)]
    return dict(statusCode='ok', errCode='0', round=1,
                general=copy.deepcopy(rows), home=copy.deepcopy(rows), away=copy.deepcopy(rows))


@pytest.fixture
def provider(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    now = pd.Timestamp.now(tz='UTC')
    year = now.year if now.month >= 7 else now.year - 1
    home, away = list(turkey.BEIN_IDS)[:2]
    fixture = dict(id=111, league={'id': 393, 'sportId': 23},
                   homeTeam={'id': home, 'name': 'Home'}, awayTeam={'id': away, 'name': 'Away'},
                   liteMatchStatus='preMatch', matchDate=(now + pd.Timedelta(hours=2)).isoformat())
    root = Path('data/competitions')
    root.mkdir(parents=True)
    pd.DataFrame([dict(mac_id='TR_BSL_T7', lig='TR_BSL', sezon=f'{year-1}-{str(year)[-2:]}',
                       tarih_utc=pd.Timestamp(f'{year}-01-01T00:00Z'), ev='TR_BSL_81', dep='TR_BSL_1',
                       ev_skor=80, dep_skor=75)]).to_parquet(root/'TR_BSL.parquet')
    (root/'TR_BSL_fixture_ids.json').write_text(json.dumps({f'{year}:111': 'TR_BSL_legacy'}))
    inputs = {'fikstur': [fixture], 'puan-durumu': tables()}
    def fetch(url, *, refresh, cache):
        assert refresh and not cache
        data = inputs[url.rsplit('/', 1)[-1]]
        if isinstance(data, Exception):
            raise data
        return data if isinstance(data, str) else page(year, data)
    monkeypatch.setattr(turkey, 'fetch', fetch)
    return root, inputs


def test_valid_refresh_publishes_table_and_preserves_event_identity(provider):
    root, _ = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    table = json.loads((root/'TR_BSL_standings.json').read_text(encoding='utf8'))
    assert table['round'] == 1 and len(table['tables']['general']) == 16
    fixtures, results = daily.source_facts('TR_BSL')
    assert fixtures[0]['event_id'] == 'TR_BSL_legacy'
    assert fixtures[0]['status'] == 'scheduled' and results == []


@pytest.mark.parametrize(('endpoint', 'bad', 'category'), [
    ('fikstur', 'no script', 'provider_payload'),
    ('fikstur', '<script id="__NEXT_DATA__">{broken</script>', 'provider_payload'),
    ('fikstur', [], 'provider_payload'),
    ('puan-durumu', {}, 'provider_payload'),
    ('puan-durumu', 'no script', 'provider_payload'),
    ('puan-durumu', URLError('synthetic outage'), 'transport'),
])
def test_invalid_refresh_reports_failure_and_keeps_all_snapshots(provider, endpoint, bad, category):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    previous = {p: p.read_bytes() for p in root.iterdir()}
    inputs[endpoint] = bad
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert previous == {p: p.read_bytes() for p in root.iterdir()}
    report = json.loads(Path('docs/kanit/competitions/TR_BSL_collection.json').read_text(encoding='utf8'))
    assert report['errors'][0]['category'] == category
    assert report['errors'][0]['source'].endswith(endpoint)


def test_one_incomplete_standings_split_rejected(provider):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    before = (root/'TR_BSL_standings.json').read_bytes()
    home = inputs['puan-durumu']['home']
    home.pop()
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert (root/'TR_BSL_standings.json').read_bytes() == before


def test_invalid_local_registry_is_not_misreported_as_provider_outage(provider):
    root, _ = provider
    (root/'TR_BSL_fixture_ids.json').write_text('{broken')
    result = daily.refresh(['TR_BSL'])['TR_BSL']
    assert result['status'] == 'failed'
    assert result['error'].startswith('JSONDecodeError:')
    assert not (root/'TR_BSL_standings.json').exists()


def test_atomic_write_keeps_target_when_serializer_fails(tmp_path):
    target = tmp_path/'standing.json'
    target.write_text('old')
    def fail(path):
        path.write_text('incomplete')
        raise OSError('synthetic write failure')
    with pytest.raises(OSError):
        competitions.atomic_write(target, fail)
    assert target.read_text(encoding='utf8') == 'old'
    assert list(tmp_path.iterdir()) == [target]


def regular_board(provider, monkeypatch):
    root, inputs = provider
    original_fetch = turkey.fetch
    first = inputs['fikstur'][0]
    teams = [entry['team']['id'] for entry in inputs['puan-durumu']['general']]
    inputs['fikstur'] = [
        dict(first, id=111 + i, round=11, stage={'id': 444},
             homeTeam={'id': h, 'name': str(h)}, awayTeam={'id': a, 'name': str(a)})
        for i, (h, a) in enumerate(zip(teams[::2], teams[1::2], strict=True))
    ]
    stage = {'id': 444, 'name': 'Regular Season', 'roundInfo': {'currentRoundForFixture': 11}}

    def decorated_fetch(url, **kwargs):
        html = original_fetch(url, **kwargs)
        if url.endswith('/fikstur'):
            opening, data = html.split('>', 1)
            doc = json.loads(data.removesuffix('</script>'))
            doc['props']['pageProps']['orgData'].update(
                activeStage=stage, activeRound={'round': 11, 'stageId': 444, 'addtoStandings': True})
            html = f'{opening}>{json.dumps(doc)}</script>'
        return html

    monkeypatch.setattr(turkey, 'fetch', decorated_fetch)
    return root, inputs['fikstur'], stage


@pytest.mark.parametrize('damage', ['missing', 'repeated-team', 'wrong-round', 'wrong-stage'])
def test_regular_default_board_preserves_previous_snapshot(provider, monkeypatch, damage):
    root, rows, _ = regular_board(provider, monkeypatch)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    assert len(daily.source_facts('TR_BSL')[0]) == 8
    previous = {p: p.read_bytes() for p in root.iterdir()}
    if damage == 'missing':
        rows.pop()
    elif damage == 'repeated-team':
        rows[-1]['awayTeam'] = rows[0]['homeTeam']
    elif damage == 'wrong-round':
        rows[-1]['round'] = 10
    elif damage == 'wrong-stage':
        rows[-1]['stage'] = {'id': 445}

    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert previous == {p: p.read_bytes() for p in root.iterdir()}
    report = json.loads(Path('docs/kanit/competitions/TR_BSL_collection.json').read_text(encoding='utf8'))
    assert report['errors'][0]['category'] == 'provider_payload'
    assert report['errors'][0]['source'].endswith('/fikstur')


def test_playoff_default_board_does_not_require_every_standings_team(provider, monkeypatch):
    _, rows, stage = regular_board(provider, monkeypatch)
    stage['name'] = 'Playoffs'
    del rows[1:]
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    assert len(daily.source_facts('TR_BSL')[0]) == 1


def test_matching_but_truncated_standings_keep_every_last_good_file(provider):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    previous = {p: p.read_bytes() for p in root.iterdir()}
    for split in ('general', 'home', 'away'):
        inputs['puan-durumu'][split].pop()
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert previous == {p: p.read_bytes() for p in root.iterdir()}
    report = json.loads(Path('docs/kanit/competitions/TR_BSL_collection.json').read_text(encoding='utf8'))
    assert report['errors'][0]['category'] == 'provider_payload'


def lookahead_page(year, rows):
    page_text = page(year, rows)
    opening, data = page_text.split('>', 1)
    doc = json.loads(data.removesuffix('</script>'))
    org = doc['props']['pageProps']['orgData']
    org['activeSeason']['id'] = 777
    org['activeStage'] = {'id': 444, 'roundInfo': {'roundCount': 30}}
    org['activeRound'] = {'round': 10, 'stageId': 444, 'addtoStandings': True}
    org['rounds'] = [dict(org['activeRound']), {'round': 11, 'stageId': 444, 'addtoStandings': True}]
    return f'{opening}>{json.dumps(doc)}</script>'


def setup_next_round(provider, monkeypatch, variant=None):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    registry_path = root/'TR_BSL_fixture_ids.json'
    registry = json.loads(registry_path.read_text(encoding='utf8'))
    registry.update({key.rsplit(':', 1)[0] + ':112': 'TR_BSL_next_legacy' for key in registry if key.endswith(':111')})
    registry_path.write_text(json.dumps(registry), encoding='utf8')
    before = {p: p.read_bytes() for p in root.iterdir()}
    now = pd.Timestamp.now(tz='UTC')
    year = now.year if now.month >= 7 else now.year - 1
    old = dict(inputs['fikstur'][0], round=10, liteMatchStatus='matchEnded',
               matchDate=(now - pd.Timedelta(hours=12)).isoformat())
    rows = [dict(old, id=112+i, round=11, stage={'id': 444}, liteMatchStatus='preMatch',
                 matchDate=(now + pd.Timedelta(hours=12+i)).isoformat(),
                 homeTeam={'id': home, 'name': str(home)}, awayTeam={'id': away, 'name': str(away)})
            for i, (home, away) in enumerate(zip(list(turkey.BEIN_IDS)[::2], list(turkey.BEIN_IDS)[1::2]))]
    delegate = turkey.fetch
    calls = []
    def fetch(url, **kwargs):
        calls.append(url)
        if url.endswith('/fikstur'):
            html = lookahead_page(year, [old])
            return html.replace('"round": 11', '"round": 12') if variant == 'missing-round' else html
        if '/api/fixture?' not in url:
            return delegate(url, **kwargs)
        if variant == 'transport':
            raise URLError('temporary outage')
        if variant == 'bad-json':
            return '{"Da'
        if variant == 'wrong-round':
            return json.dumps({'Data': [dict(r, round=10) for r in rows]})
        if variant == 'missing-team':
            return json.dumps({'Data': rows[:-1]})
        if variant == 'reused-id':
            return json.dumps({'Data': [dict(rows[0], id=111), *rows[1:]]})
        if variant == 'unscheduled':
            return json.dumps({'Data': [dict(r, liteMatchStatus='matchEnded') for r in rows]})
        if variant == 'wrong-stage':
            return json.dumps({'Data': [dict(r, stage={'id': 555}) for r in rows]})
        return json.dumps({'Data': rows})
    monkeypatch.setattr(turkey, 'fetch', fetch)
    return root, before, calls


def test_expired_default_week_advances_to_verified_next_round(provider, monkeypatch):
    root, _, calls = setup_next_round(provider, monkeypatch)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    fixtures, _ = daily.source_facts('TR_BSL')
    assert len(fixtures) == 8 and all(f['status'] == 'scheduled' for f in fixtures)
    assert fixtures[0]["event_id"] == "TR_BSL_next_legacy"
    assert fixtures[0]['source_url'] == 'https://beinsports.com.tr/api/fixture?a=l&o=393&s=777&r=11&st=0'
    assert sum('/api/fixture?' in c for c in calls) == 1
    assert json.loads((root/'TR_BSL_standings.json').read_text(encoding='utf8'))['round'] == 1


@pytest.mark.parametrize('variant, category', [
    ('transport', 'transport'), ('bad-json', 'provider_payload'), ('wrong-round', 'provider_payload'),
    ('missing-team', 'provider_payload'), ('wrong-stage', 'provider_payload'),
    ('reused-id', 'provider_payload'), ('unscheduled', 'provider_payload'),
    ('missing-round', 'provider_payload'),
])
def test_failed_lookahead_does_not_overwrite_any_existing_snapshot(provider, monkeypatch, variant, category):
    root, before, _ = setup_next_round(provider, monkeypatch, variant)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert {p: p.read_bytes() for p in root.iterdir()} == before
    report = json.loads(Path('docs/kanit/competitions/TR_BSL_collection.json').read_text(encoding='utf8'))
    assert report['errors'][0]['category'] == category
    assert report['errors'][0]['source'].endswith('/fikstur' if variant == 'missing-round' else '&r=11&st=0')


def finished(inputs):
    fixture = inputs['fikstur'][0]
    now = pd.Timestamp.now(tz='UTC')
    tip = now - pd.Timedelta(hours=5)
    fixture.update(liteMatchStatus='matchEnded', matchDate=tip.isoformat(),
                   matchStarted=tip.isoformat(), score={'homeScore': 80, 'awayScore': 87})
    result = dict(homeTeamName='Home', awayTeamName='Away', homeTeamScore=80,
                  awayTeamScore=87, homeTeamLogo=f"/B{fixture['homeTeam']['id']}.png",
                  awayTeamLogo=f"/B{fixture['awayTeam']['id']}.png")
    months = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
              'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
    local = tip.tz_convert('Europe/Istanbul')
    result['niceDate'] = f'{local.day} {months[local.month-1]} {local.year}'
    inputs['puan-durumu']['general'][0]['lastMatches'] = [result]
    return fixture, result


def test_confirmed_exact_final_keeps_existing_fixture_identity(provider):
    root, inputs = provider
    fixture, _ = finished(inputs)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    _, finals = daily.source_facts('TR_BSL')
    assert len(finals) == 1
    [final] = finals
    assert final['event_id'] == 'TR_BSL_legacy'
    assert final['start_utc'] == fixture['matchDate']
    assert (final['home_score'], final['away_score']) == (80, 87)
    assert final['status'] == 'final'
    assert 'TR_BSL_legacy' not in set(pd.read_parquet(root/'TR_BSL.parquet')['mac_id'])
    before = (root/'TR_BSL_finals.json').read_bytes()
    inputs['fikstur'][0]['liteMatchStatus'] = 'preMatch'
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    assert (root/'TR_BSL_finals.json').read_bytes() == before


@pytest.mark.parametrize('damage', ['wrong_score', 'no_corroboration', 'date_only', 'different_start', 'live', 'future'])
def test_unconfirmed_fixture_does_not_become_a_final(provider, damage):
    root, inputs = provider
    fixture, result = finished(inputs)
    if damage == 'wrong_score':
        result['homeTeamScore'] = 81
    elif damage == 'no_corroboration':
        inputs['puan-durumu']['general'][0]['lastMatches'] = []
    elif damage == 'date_only':
        fixture['matchDate'] = fixture['matchDate'][:10]
        fixture['matchStarted'] = fixture['matchDate']
    elif damage == 'different_start':
        fixture['matchStarted'] = (pd.Timestamp(fixture['matchDate']) + pd.Timedelta(hours=1)).isoformat()
    elif damage == 'live':
        fixture['liteMatchStatus'] = 'liveMatch'
    elif damage == 'future':
        fixture['matchDate'] = (pd.Timestamp.now(tz='UTC') + pd.Timedelta(hours=5)).isoformat()
        fixture['matchStarted'] = fixture['matchDate']
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    assert daily.source_facts('TR_BSL')[1] == []
    assert not (root/'TR_BSL_finals.json').exists()


def test_changed_confirmed_final_cannot_replace_original(provider):
    root, inputs = provider
    fixture, result = finished(inputs)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    before = {p: p.read_bytes() for p in root.iterdir()}
    fixture['score']['homeScore'] = result['homeTeamScore'] = 82
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'failed'
    assert {p: p.read_bytes() for p in root.iterdir()} == before


@pytest.mark.parametrize('truncated', [False, True])
def test_previous_round_when_provider_advances(provider, monkeypatch, truncated):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    first, _ = finished(inputs)
    first.update(round=1, stage={'id': 50})
    played = [first]
    teams = [r['team']['id'] for r in inputs['puan-durumu']['general']]
    for index, (home, away) in enumerate(zip(teams[2::2], teams[3::2]), 1):
        played.append(dict(first, id=111+index, liteMatchStatus='postponed',
                           homeTeam={'id': home, 'name': 'Other Home'},
                           awayTeam={'id': away, 'name': 'Other Away'}))
    current = dict(first, id=301, round=2, liteMatchStatus='preMatch',
                   matchDate=(pd.Timestamp.now(tz='UTC')+pd.Timedelta(hours=2)).isoformat())
    # A regular-season default board must cover every standings team.
    board = [current] + [dict(current, id=301+index, homeTeam={'id': home, 'name': 'Next Home'},
                              awayTeam={'id': away, 'name': 'Next Away'})
                         for index, (home, away) in enumerate(zip(teams[2::2], teams[3::2]), 1)]
    clock = pd.Timestamp.now(tz='UTC')
    year = clock.year if clock.month >= 7 else clock.year - 1
    base_fetch = turkey.fetch
    def fetch(url, **kwargs):
        if url.endswith('/fikstur'):
            html = page(year, board)
            prefix, content = html.split('>', 1)
            payload = json.loads(content.removesuffix('</script>'))
            payload['props']['pageProps']['orgData'].update(
                activeRound={'round': 2, 'stageId': 50}, activeStage={'id': 50, 'name': 'Regular Season'})
            payload['props']['pageProps']['orgData']['activeSeason'].update(
                id=123, beinSportsFixtureWeekList=[{'round': 1, 'stageId': 50}])
            return prefix+'>'+json.dumps(payload)+'</script>'
        if url == 'https://beinsports.com.tr/api/fixture?a=l&o=393&s=123&r=1&st=0':
            return json.dumps({'Data': played[:-1] if truncated else played})
        return base_fetch(url, **kwargs)
    before = {p: p.read_bytes() for p in root.iterdir()}
    monkeypatch.setattr(turkey, 'fetch', fetch)
    result = daily.refresh(['TR_BSL'])['TR_BSL']
    if truncated:
        assert result['status'] == 'failed'
        assert before == {p: p.read_bytes() for p in root.iterdir()}
    else:
        assert result['status'] == 'refreshed'
        fixtures, finals = daily.source_facts('TR_BSL')
        assert len(fixtures) == len(board)
        assert f'TR_BSL_BID{year}_301' in {f['event_id'] for f in fixtures}
        assert [f['event_id'] for f in finals] == ['TR_BSL_legacy']
        assert finals[0]['source_url'] == 'https://beinsports.com.tr/api/fixture?a=l&o=393&s=123&r=1&st=0'


def test_daily_scores_verified_final_without_rewriting_frozen_forecast(provider):
    from bbtahmin.prospective import freeze

    _, inputs = provider
    finished(inputs)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    [fixtures], _ = daily.source_facts('TR_BSL')
    tip = pd.Timestamp(fixtures['start_utc'])
    pregame = dict(fixtures, status='scheduled', captured_at=(tip-pd.Timedelta(hours=2)).isoformat())
    prediction = dict(lig='TR_BSL', ev=pregame['home'], dep=pregame['away'],
                      tarih_utc=pregame['start_utc'], model='synthetic-baseline',
                      ev_kazanir=.4, ev_skor=83., dep_skor=86., fark=-3., toplam=169.,
                      fark_80=[-10.,4.], toplam_80=[158.,180.], selection_eligible=False)
    path = daily.record_path(Path('rapor/daily'), pregame)
    freeze([prediction], [pregame], path, now=tip-pd.Timedelta(hours=1))
    old = path.read_bytes()
    report = daily.run(['TR_BSL'])
    assert report['performance']['settled_games'] == 1
    assert report['performance']['winner_accuracy'] == 1
    assert path.read_bytes() == old
