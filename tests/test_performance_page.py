import json
import threading
import urllib.error
import urllib.request

import pytest

from bbtahmin.app import AppServer, AppState


def _sample_scorecard():
    return {
        'spec': 'live-scorecard-v1',
        'data_cutoff_utc': '2026-11-23T18:40:38+00:00',
        'definitions': {'cohort': 'Test cohort'},
        'sports': {
            'basketball': {
                'cutoff_utc': '2026-11-23T18:39:45+00:00',
                'class_order': ['home', 'away'],
                'total': {},
                'leagues': {},
            },
            'football': {
                'cutoff_utc': '2026-11-23T18:40:38+00:00',
                'class_order': ['home', 'draw', 'away'],
                'total': {},
                'leagues': {},
            },
        },
    }


@pytest.fixture
def local_app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    state = AppState(tmp_path / 'ledger', runner=lambda **kwargs: {})
    server = AppServer(port=0, state=state)
    thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=.01), daemon=True)
    thread.start()
    yield server, tmp_path
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


def _request(server, path, headers=None):
    req = urllib.request.Request(f'http://127.0.0.1:{server.server_port}{path}', headers=headers or {})
    try:
        response = urllib.request.urlopen(req, timeout=3)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read()


def test_performance_page_and_script_are_served(local_app):
    server, _ = local_app
    status, headers, html = _request(server, '/performance')
    assert status == 200
    assert 'text/html' in headers['Content-Type']
    assert "frame-ancestors 'none'" in headers['Content-Security-Policy']
    assert b'/performance.js' in html
    assert b'/app.css' in html
    assert b'Baselines are on the same games. This is not evidence of beating the market.' in html

    js_status, js_headers, js_body = _request(server, '/performance.js')
    assert js_status == 200
    assert 'text/javascript' in js_headers['Content-Type']
    assert b'/api/performance' in js_body


def test_api_performance_returns_404_when_scorecard_missing_or_invalid(local_app):
    server, tmp_path = local_app
    status, _, body = _request(server, '/api/performance')
    assert status == 404
    assert 'error' in json.loads(body)

    scorecard_path = tmp_path / 'docs' / 'kanit' / 'live_scorecard' / 'scorecard.json'
    scorecard_path.parent.mkdir(parents=True, exist_ok=True)
    scorecard_path.write_text('{not valid json', encoding='utf8')
    assert _request(server, '/api/performance')[0] == 404

    scorecard_path.write_text(json.dumps({'spec': 'wrong-spec'}), encoding='utf8')
    assert _request(server, '/api/performance')[0] == 404


def test_api_performance_serves_valid_scorecard_json(local_app):
    server, tmp_path = local_app
    scorecard_path = tmp_path / 'docs' / 'kanit' / 'live_scorecard' / 'scorecard.json'
    scorecard_path.parent.mkdir(parents=True, exist_ok=True)
    expected = _sample_scorecard()
    scorecard_path.write_text(json.dumps(expected), encoding='utf8')

    status, headers, body = _request(server, '/api/performance')
    assert status == 200
    assert 'application/json' in headers['Content-Type']
    assert json.loads(body) == expected


def test_performance_routes_reject_bad_host(local_app):
    server, _ = local_app
    for route in ('/performance', '/api/health', '/api/performance', '/api/performance/export.json',
                  '/api/performance/export.md', '/api/experiments', '/api/refresh-health'):
        assert _request(server, route, headers={'Host': 'attacker.example'})[0] == 403


def test_health_exports_experiments_and_refresh_health_endpoints(local_app):
    server, tmp_path = local_app
    st_h, _, body_h = _request(server, '/api/health')
    assert st_h == 200
    health_check = json.loads(body_h)
    assert health_check['status'] == 'ok' and health_check['basketball_leagues_count'] >= 12
    assert health_check['scorecard_available'] is False

    assert _request(server, '/api/performance/export.json')[0] == 404
    assert _request(server, '/api/performance/export.md')[0] == 404
    assert _request(server, '/api/experiments')[0] == 404
    assert _request(server, '/api/refresh-health')[0] == 404

    scorecard_dir = tmp_path / 'docs' / 'kanit' / 'live_scorecard'
    scorecard_dir.mkdir(parents=True, exist_ok=True)
    expected_sc = _sample_scorecard()
    (scorecard_dir / 'scorecard.json').write_text(json.dumps(expected_sc), encoding='utf8')
    (scorecard_dir / 'scorecard.md').write_text('# Live scorecard\n', encoding='utf8')

    st_j, hdr_j, body_j = _request(server, '/api/performance/export.json')
    assert st_j == 200 and 'live-scorecard.json' in hdr_j['Content-Disposition']
    assert json.loads(body_j) == expected_sc

    st_m, hdr_m, body_m = _request(server, '/api/performance/export.md')
    assert st_m == 200 and 'live-scorecard.md' in hdr_m['Content-Disposition']
    assert body_m.startswith(b'# Live scorecard')

    exp_dir = tmp_path / 'docs' / 'kanit' / 'experiment_status'
    exp_dir.mkdir(parents=True, exist_ok=True)
    exp_doc = {'spec': 'paired-forward-status-v1', 'active_experiment_id': 'abc', 'experiments': []}
    (exp_dir / 'status.json').write_text(json.dumps(exp_doc), encoding='utf8')
    st_e, _, body_e = _request(server, '/api/experiments')
    assert st_e == 200 and json.loads(body_e) == exp_doc

    refresh_dir = tmp_path / 'data' / 'refresh'
    refresh_dir.mkdir(parents=True, exist_ok=True)
    (refresh_dir / 'known_missing.json').write_text(json.dumps([
        {'sport': 'basketball', 'league': 'NBA', 'reason': 'HTTP 403', 'review_by': '2099-12-31'}
    ]), encoding='utf8')
    (refresh_dir / '20261126T184750Z.json').write_text(json.dumps({
        'basketball': {'status': 'partial', 'errors': [{'league': 'NBA'}],
                       'known_missing': [{'league': 'NBA'}], 'unexpected': [],
                       'skipped_auto_disabled': [{'league': 'PBA_GOV', 'failure_count': 5, 'last_failure': '2026-11-23'}]}
    }), encoding='utf8')
    st_r, _, body_r = _request(server, '/api/refresh-health')
    assert st_r == 200
    health = json.loads(body_r)
    assert health['spec'] == 'refresh-health-summary-v1'
    assert health['exit_code'] == 0
    assert health['sports']['basketball']['known_missing_count'] == 1
    assert health['known_missing']['earliest_review_by'] == '2099-12-31'
    assert health['known_missing']['expiring_soon_count'] == 0
