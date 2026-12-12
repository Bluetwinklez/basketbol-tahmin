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
        'orgData': {'activeOrganization': {'id': 393},
                    'activeSeason': {'name': f'{year}/{year+1}'}},
        'data': data,
    }}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'


def tables():
    team_ids = list(turkey.BEIN_IDS)[:8]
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
    assert table['round'] == 1 and len(table['tables']['general']) == 8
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


def test_mismatched_standings_coverage_rejected(provider):
    root, inputs = provider
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    before = (root/'TR_BSL_standings.json').read_bytes()
    home = inputs['puan-durumu']['home']
    home[-1]['team']['id'] = list(turkey.BEIN_IDS)[8]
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
            for i, (home, away) in enumerate(zip(list(turkey.BEIN_IDS)[:8:2], list(turkey.BEIN_IDS)[1:8:2]))]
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
    assert len(fixtures) == 4 and all(f['status'] == 'scheduled' for f in fixtures)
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
