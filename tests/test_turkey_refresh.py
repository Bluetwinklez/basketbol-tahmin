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
            extra = {'activeStage': stage, 'activeRound': {'round': 11, 'stageId': 444,
                                                           'addtoStandings': True}}
            html = html.replace('"orgData": {', '"orgData": {' + json.dumps(extra)[1:-1] + ',')
        return html

    monkeypatch.setattr(turkey, 'fetch', decorated_fetch)
    return root, inputs['fikstur'], stage


@pytest.mark.parametrize('damage', ['missing', 'repeated-team', 'wrong-round', 'wrong-stage'])
def test_regular_default_board_preserves_previous_snapshot(provider, monkeypatch, damage):
    root, rows, _ = regular_board(provider, monkeypatch)
    assert daily.refresh(['TR_BSL'])['TR_BSL']['status'] == 'refreshed'
    assert len(daily.source_facts('TR_BSL')[0]) == 4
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
