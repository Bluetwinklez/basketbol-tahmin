"""Settlement of finished games that left the current source view."""
import hashlib
import json

import pandas as pd
import pytest

from bbtahmin import daily, prospective
from bbtahmin.refresh_health import refresh_exit_code
from bbtahmin.veri import turkey

START = '2026-11-10T17:00:00+00:00'
CLOCK = pd.Timestamp('2026-12-01T00:00:00Z')


def fixture(league='NBA', event_id='1', **changes):
    return dict(dict(event_id=event_id, league=league, home='AAA', away='BBB', start_utc=START), **changes)


def final(event_id='1', league='NBA', **changes):
    return dict(fixture(league, event_id), status='final', home_score=80, away_score=70,
                captured_at='2026-11-11T00:00:00+00:00', source_url='https://example.org/r', **changes)


def freeze(root, f):
    prediction = dict(ev_kazanir=.7, ev_skor=82, dep_skor=72, toplam=154, fark=10,
                      toplam_80=[130, 180], fark_80=[-5, 25])
    payload = dict(spec='prospective-v1', recorded_at_utc='2026-11-09T00:00:00+00:00',
                   forecasts=[dict(fixture=f, prediction=prediction)])
    payload['payload_sha256'] = hashlib.sha256(prospective.canonical(payload)).hexdigest()
    path = daily.record_path(root, f)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def run(monkeypatch, tmp_path, league, results):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(daily, 'source_facts', lambda code: ([], results))
    monkeypatch.setattr(daily, 'nba_history_warnings', lambda *a: [])
    return daily.run(leagues=[league], output='ledger', now=CLOCK)


def test_recorded_final_survives_leaving_the_source_window(monkeypatch, tmp_path):
    freeze(tmp_path / 'ledger', fixture())
    first = run(monkeypatch, tmp_path, 'NBA', [final()])
    later = run(monkeypatch, tmp_path, 'NBA', [])
    assert later['settlements'][0]['games'] == first['settlements'][0]['games']
    assert later['performance']['settled_games'] == 1 and later['overdue'] == []


def test_nba_overlay_settles_a_game_never_seen_final(monkeypatch, tmp_path):
    freeze(tmp_path / 'ledger', fixture())
    (tmp_path / 'data/recent').mkdir(parents=True)
    pd.DataFrame([dict(source_event_id='1', ev='AAA', dep='BBB', tarih_utc=pd.Timestamp(START),
                       captured_at_utc=pd.Timestamp('2026-11-11T00:00:00Z'), kaynak='https://example.org/r',
                       ev_skor=80, dep_skor=70)]).to_parquet(tmp_path / 'data/recent/NBA.parquet')
    assert run(monkeypatch, tmp_path, 'NBA', [])['performance']['settled_games'] == 1


@pytest.mark.parametrize('start,settled,reason', [
    (START, 1, []), ('2026-11-10T18:00:00+00:00', 0, ['start_moved'])])
def test_changed_source_id_needs_exact_teams_and_start(monkeypatch, tmp_path, start, settled, reason):
    freeze(tmp_path / 'ledger', fixture('UKR'))
    result = final('other', 'UKR')
    result['start_utc'] = start
    report = run(monkeypatch, tmp_path, 'UKR', [result])
    assert report['performance']['settled_games'] == settled
    assert [r['reason'] for r in report['overdue']] == reason


def test_unexplained_overdue_fails_until_acknowledged(monkeypatch, tmp_path):
    freeze(tmp_path / 'ledger', fixture('ABA'))
    rows = run(monkeypatch, tmp_path, 'ABA', [])['overdue']
    assert [(r['reason'], r['known']) for r in rows] == [('no_result', False)]
    results = dict(basketball=dict(status='succeeded', unexpected=[], overdue=daily.overdue_summary(rows)))
    assert refresh_exit_code(results, [], CLOCK.date()) == 1
    daily.KNOWN_OVERDUE.parent.mkdir(parents=True)
    daily.KNOWN_OVERDUE.write_text(json.dumps([dict(league='ABA', event_id='1', reason='postponed')]))
    rows = run(monkeypatch, tmp_path, 'ABA', [])['overdue']
    results['basketball']['overdue'] = daily.overdue_summary(rows)
    assert rows[0]['known'] and refresh_exit_code(results, [], CLOCK.date()) == 0


def test_bsl_backfill_reads_earlier_rounds_until_found(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    asked = []

    def fetch(url, **kwargs):
        asked.append(url)
        return json.dumps(dict(Data=[dict(round=int(url.split('&r=')[1].split('&')[0]))]))

    monkeypatch.setattr(turkey, 'fetch', fetch)
    monkeypatch.setattr(turkey, 'fixtures', lambda *a: [])
    monkeypatch.setattr(turkey, 'exact_finals',
                        lambda raw, *a: [dict(event_id='wanted')] if raw[0]['round'] == 3 else [])
    assert turkey.backfill_finals({'wanted'}, 5, 1, 2026, {}, []) == [dict(event_id='wanted')]
    assert len(asked) == 2
