from bbtahmin.refresh_health import transitions


def report(status='partial', errors=None):
    return dict(status=status, errors=errors or [])


def test_new_continuing_and_resolved_keep_identity_and_latest_error():
    a=dict(league='A',error='503'); b=dict(league='B',error='timeout')
    fresh=dict(league='A',error='IncompleteRead'); c=dict(league='C',error='404')
    r=transitions({'basketball':report(errors=[a,b])},{'basketball':report(errors=[fresh,c])})['sports']['basketball']
    assert r['new_failures']==[c] and r['continuing_failures']==[fresh]
    assert r['no_longer_reported']==[b] and r['comparison_available']


def test_missing_or_failed_sport_does_not_clear_failures():
    error=dict(league='A',error='503')
    for current in ({}, {'basketball':dict(status='failed',error='offline')}):
        r=transitions({'basketball':report(errors=[error])},current)['sports']['basketball']
        assert r['no_longer_reported']==[] and r['unresolved_unobserved']==[error]
        assert not r['comparison_available']


def test_first_observation_is_baseline_not_new_outage():
    error=dict(league='A',error='503')
    r=transitions({}, {'football':report(errors=[error])})['sports']['football']
    assert r['baseline_failures']==[error] and r['new_failures']==[]
    assert not r['comparison_available']


def test_season_and_collector_are_distinct_and_input_unchanged():
    a=dict(league='A',season='2025',collector='one',error='missing')
    b=dict(a,season='2026'); c=dict(a,collector='two')
    old={'football':report(errors=[a,b,c])}
    r=transitions(old,{'football':report('succeeded')})['sports']['football']
    assert len(r['no_longer_reported'])==3 and old['football']['errors']==[a,b,c]


def test_backfill_and_active_failures_remain_distinct():
    a=dict(league='A',stage='historical_backfill',error='offline')
    b=dict(league='A',error='offline')
    r=transitions({'basketball':report(errors=[a,b])},{'basketball':report(errors=[b])})['sports']['basketball']
    assert r['no_longer_reported']==[a] and r['continuing_failures']==[b]


def test_duplicate_identity_is_rejected_not_silently_overwritten():
    import pytest
    a=dict(league='A',error='offline')
    with pytest.raises(ValueError): transitions({}, {'football':report(errors=[a,a])})


def test_summarize_refresh_health_and_cli(tmp_path, capsys):
    import json
    from datetime import date
    from bbtahmin.refresh_health import summarize_refresh_health
    from scripts.check_refresh_health import main

    known = [
        dict(sport='basketball', league='PBA_GOV', reason='offline', review_by='2026-12-08'),
        dict(sport='football', league='NO1', reason='offseason', review_by='2026-12-25'),
    ]
    (tmp_path / 'known_missing.json').write_text(json.dumps(known), encoding='utf8')
    snap = dict(
        basketball=dict(status='partial', errors=[dict(league='PBA_GOV', error='404')],
                        known_missing=[dict(league='PBA_GOV', error='404')], unexpected=[], skipped_auto_disabled=[]),
        football=dict(status='succeeded', errors=[], known_missing=[], unexpected=[], skipped_auto_disabled=[]),
    )
    (tmp_path / '20261206T010000Z.json').write_text(json.dumps(snap), encoding='utf8')

    summary = summarize_refresh_health(tmp_path, today=date(2026, 12, 6), warn_within_days=7)
    assert summary['exit_code'] == 0
    assert summary['known_missing']['total'] == 2
    assert summary['known_missing']['expired_count'] == 0
    assert summary['known_missing']['expiring_soon_count'] == 1
    assert summary['known_missing']['earliest_review_by'] == '2026-12-08'
    assert summary['known_missing']['days_until_earliest_review'] == 2

    rc_json = main(['--directory', str(tmp_path), '--json', '--today', '2026-12-06'])
    assert rc_json == 0
    out_json = json.loads(capsys.readouterr().out)
    assert out_json['spec'] == 'refresh-health-summary-v1'

    rc_expiring = main(['--directory', str(tmp_path), '--warn-days', '3650', '--fail-on-expiring', '--today', '2026-12-06'])
    assert rc_expiring == 2
    out_text = capsys.readouterr().out
    assert 'Expiring soon:' in out_text
    assert 'PBA_GOV' in out_text
