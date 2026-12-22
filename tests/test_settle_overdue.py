"""Settlement of finished games that left the current source view."""
import hashlib
import json
from pathlib import Path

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
    (START, 1, []), ('2026-11-10T23:00:00+00:00', 1, []),
    ('2026-11-10T23:01:00+00:00', 0, ['start_moved'])])
def test_changed_source_id_settles_inside_the_start_tolerance(monkeypatch, tmp_path, start, settled, reason):
    freeze(tmp_path / 'ledger', fixture('UKR'))
    result = final('other', 'UKR')
    result['start_utc'] = start
    report = run(monkeypatch, tmp_path, 'UKR', [result])
    assert report['performance']['settled_games'] == settled
    assert [r['reason'] for r in report['overdue']] == reason


@pytest.mark.parametrize('second_frozen, results', [
    (False, ['x', 'y']), (True, ['x'])])
def test_ambiguous_changed_id_stays_pending(monkeypatch, tmp_path, second_frozen, results):
    freeze(tmp_path / 'ledger', fixture('UKR'))
    if second_frozen:
        freeze(tmp_path / 'ledger', fixture('UKR', '2', start_utc='2026-11-10T18:00:00+00:00'))
    report = run(monkeypatch, tmp_path, 'UKR', [final(i, 'UKR') for i in results])
    assert report['performance']['settled_games'] == 0
    assert {r['reason'] for r in report['overdue']} == {'ambiguous_identity'}


def test_duplicate_of_a_settled_forecast_is_not_counted_twice(monkeypatch, tmp_path):
    freeze(tmp_path / 'ledger', fixture('UKR'))
    freeze(tmp_path / 'ledger', fixture('UKR', '2'))
    report = run(monkeypatch, tmp_path, 'UKR', [final('2', 'UKR')])
    assert report['performance']['settled_games'] == 1
    assert [(r['event_id'], r['reason'], r['known']) for r in report['overdue']] == [('1', 'duplicate_forecast', True)]


@pytest.mark.parametrize('league, start, waits', [
    ('UKR', '2027-01-08T22:00:00+00:00', True), ('UKR', '2027-01-09T15:00:00+00:00', False),
    ('ARG_LNB', '2027-01-09T03:00:00+00:00', True), ('ARG_LNB', '2027-01-09T00:00:00+00:00', False),
    ('ABA', '2027-01-08T22:00:00+00:00', False)])
def test_placeholder_start(league, start, waits):
    assert daily.placeholder_start(league, start) is waits


def test_placeholder_fixture_is_skipped_with_a_reason_and_not_frozen(monkeypatch, tmp_path):
    f = fixture('UKR', status='time_unconfirmed', captured_at=CLOCK.isoformat(),
                start_utc='2026-12-01T22:00:00+00:00')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(daily, 'source_facts', lambda code: ([f], []))
    report = daily.run(leagues=['UKR'], output='ledger', now=CLOCK)
    assert 'Placeholder start' in report['skipped'][0]['reason']
    assert not list((tmp_path / 'ledger').glob('forecasts/*.json'))


@pytest.mark.parametrize('counts, code', [([4], 0), ([3, 2], 1), ([5], 1)])
def test_only_many_unexplained_games_of_one_league_fail(counts, code):
    overdue = [dict(league='ABA', reason=str(i), known=False, count=n) for i, n in enumerate(counts)]
    overdue += [dict(league=league, reason='no_result', known=False, count=4) for league in ('E', 'UKR')]
    overdue += [dict(league='ABA', reason='start_moved', known=True, count=50)]
    results = dict(basketball=dict(status='succeeded', unexpected=[], overdue=overdue))
    assert refresh_exit_code(results, [], CLOCK.date()) == code


def test_overdue_is_summarised_and_warned(monkeypatch, tmp_path, capsys):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / 'scripts'))
    from refresh_sports import report_overdue
    monkeypatch.setenv('GITHUB_STEP_SUMMARY', str(tmp_path / 'summary.md'))
    report_overdue(dict(basketball=dict(overdue=[dict(league='ABA', reason='no_result', known=False, count=2)])))
    assert '| ABA | no_result | no | 2 |' in (tmp_path / 'summary.md').read_text(encoding='utf8')
    assert '::warning::ABA: 2 ' in capsys.readouterr().out


def test_unexplained_overdue_warns_until_acknowledged(monkeypatch, tmp_path):
    freeze(tmp_path / 'ledger', fixture('ABA'))
    rows = run(monkeypatch, tmp_path, 'ABA', [])['overdue']
    assert [(r['reason'], r['known']) for r in rows] == [('no_result', False)]
    daily.KNOWN_OVERDUE.parent.mkdir(parents=True)
    daily.KNOWN_OVERDUE.write_text(json.dumps([dict(league='ABA', event_id='1', reason='postponed')]))
    rows = run(monkeypatch, tmp_path, 'ABA', [])['overdue']
    assert rows[0]['known']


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
