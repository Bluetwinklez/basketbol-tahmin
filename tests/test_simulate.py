import json
import threading
import urllib.error
import urllib.request

import pytest

from bbtahmin.app import AppServer, AppState, list_teams, simulate_matchup


def _request(url, method='GET', body=None, headers=None):
    data = json.dumps(body).encode('utf8') if body is not None else None
    hdrs = dict(headers or {})
    if data is not None and 'Content-Type' not in hdrs:
        hdrs['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            return res.status, res.headers, res.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read()


@pytest.fixture
def live_server(tmp_path):
    state = AppState(directory=str(tmp_path / 'daily'))
    server = AppServer(port=0, state=state)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server, f'http://127.0.0.1:{server.server_port}', state.token
    server.shutdown()
    server.server_close()


def test_simulate_page_and_script_served_with_csrf_and_csp(live_server):
    _, base, token = live_server
    status, headers, raw = _request(f'{base}/simulate')
    assert status == 200
    html = raw.decode('utf8')
    assert token in html
    assert '__CSRF_TOKEN__' not in html
    assert "script-src 'self'" in headers.get('Content-Security-Policy', '')

    status_js, _, raw_js = _request(f'{base}/simulate.js')
    assert status_js == 200
    assert b'/api/simulate' in raw_js

    bad_status, _, _ = _request(f'{base}/simulate', headers={'Host': 'evil.example:8765'})
    assert bad_status == 403


def test_list_teams_endpoint_and_validation(live_server):
    _, base, _ = live_server
    status, _, raw = _request(f'{base}/api/teams?sport=basketball&league=E')
    assert status == 200
    bb = json.loads(raw)
    assert bb['sport'] == 'basketball' and bb['league'] == 'E'
    assert len(bb['teams']) >= 10
    assert all('code' in t and 'name' in t for t in bb['teams'])

    status_fb, _, raw_fb = _request(f'{base}/api/teams?sport=football&league=EN1')
    assert status_fb == 200
    fb = json.loads(raw_fb)
    assert fb['sport'] == 'football' and fb['league'] == 'EN1'
    assert len(fb['teams']) >= 10

    bad_sport, _, _ = _request(f'{base}/api/teams?sport=tennis&league=E')
    assert bad_sport == 400
    bad_league, _, _ = _request(f'{base}/api/teams?sport=basketball&league=UNKNOWN')
    assert bad_league == 400


def test_simulate_basketball_and_odds_comparison(live_server, tmp_path):
    _, base, token = live_server
    teams = list_teams('basketball', 'E')['teams']
    home, away = teams[0]['code'], teams[1]['code']
    status, _, raw = _request(
        f'{base}/api/simulate',
        method='POST',
        body=dict(sport='basketball', league='E', home=home, away=away, home_odds=1.8, away_odds=2.1),
        headers={'X-App-Token': token, 'Origin': base},
    )
    assert status == 200
    data = json.loads(raw)
    assert data['spec'] == 'matchup-simulation-v1'
    assert data['read_only'] is True
    assert 0.0 < data['prediction']['ev_kazanir'] < 1.0
    assert data['market_comparison'] is not None
    assert data['market_comparison']['no_vig_home'] + data['market_comparison']['no_vig_away'] == pytest.approx(1.0)
    assert isinstance(data['total_estimates'], list)
    # Read-only: never creates daily ledger files
    assert not (tmp_path / 'daily').exists()


def test_simulate_football_variants(live_server):
    _, base, token = live_server
    teams = list_teams('football', 'EN1')['teams']
    home, away = teams[0]['code'], teams[1]['code']
    for variant in ('opponent', 'baseline'):
        status, _, raw = _request(
            f'{base}/api/simulate',
            method='POST',
            body=dict(sport='football', league='EN1', home=home, away=away, model_variant=variant),
            headers={'X-App-Token': token, 'Origin': base},
        )
        assert status == 200
        data = json.loads(raw)
        assert data['spec'] == 'matchup-simulation-v1'
        assert data['model_variant'] == variant
        assert data['read_only'] is True
        probs = data['prediction']['probabilities']
        assert sum(probs.values()) == pytest.approx(1.0, abs=1e-5)
        assert data['double_chance']['1X'] == pytest.approx(probs['home'] + probs['draw'])


def test_simulate_security_and_input_validation(live_server):
    _, base, token = live_server
    body = dict(sport='football', league='EN1', home='arsenal', away='chelsea')
    # Missing CSRF token -> 403
    s1, _, _ = _request(f'{base}/api/simulate', method='POST', body=body, headers={'Origin': base})
    assert s1 == 403
    # Bad Origin -> 403
    s2, _, _ = _request(f'{base}/api/simulate', method='POST', body=body,
                        headers={'X-App-Token': token, 'Origin': 'http://evil.example'})
    assert s2 == 403
    # Same team -> 400
    s3, _, _ = _request(f'{base}/api/simulate', method='POST',
                        body=dict(sport='football', league='EN1', home='arsenal', away='Arsenal'),
                        headers={'X-App-Token': token, 'Origin': base})
    assert s3 == 400
    # Past date -> 400
    s4, _, _ = _request(f'{base}/api/simulate', method='POST',
                        body=dict(sport='football', league='EN1', home='arsenal', away='chelsea', date='2020-01-01'),
                        headers={'X-App-Token': token, 'Origin': base})
    assert s4 == 400
    # One-sided odds -> 400
    with pytest.raises(ValueError, match='both home_odds and away_odds'):
        simulate_matchup(dict(sport='basketball', league='E', home='ULK', away='MAD', home_odds=1.9))
    # Invalid odds -> 400
    with pytest.raises(ValueError, match='between 1.01 and 1000'):
        simulate_matchup(dict(sport='basketball', league='E', home='ULK', away='MAD', home_odds=0.9, away_odds=2.0))
    # Unknown variant -> 400
    with pytest.raises(ValueError, match='Model variant'):
        simulate_matchup(dict(sport='football', league='EN1', home='arsenal', away='chelsea', model_variant='invalid'))
    # Unknown option -> 400
    with pytest.raises(ValueError, match='Unknown simulation options'):
        simulate_matchup(dict(sport='football', league='EN1', home='arsenal', away='chelsea', extra=1))
