"""Reject leakage and avoid turning a revised provider listing into two games."""
import json
from pathlib import Path

import pytest

from scripts.audit_basketball_bulletin import audit


def sample(path, captured, *rows):
    path.write_text(json.dumps(dict(captured_at_utc=captured, events=[
        dict(league_name='Target league', competition_id='12', event_id='42',
             home='Home', away='Away', start_utc='2026-10-25T00:30:00Z',
             model_league=None, captured_at_utc=captured, pre_match=True)
        | row for row in rows])), encoding='utf8')
    return path


def test_reschedule_and_reversed_sides_are_not_fresh_matches(tmp_path):
    a = sample(tmp_path / 'a.json', '2026-10-23T06:00:00Z',
               dict(start_utc='2026-10-24T23:00:00Z'), dict(event_id='43'))
    b = sample(tmp_path / 'b.json', '2026-10-24T21:00:00Z', {},
               dict(event_id='43', home='Away', away='Home'))
    report = audit([a, b, a], 'Target league', '2026-10-24T22:00:00Z')
    assert report['capture_files_read'] == 2
    assert report['provider_identities'] == 2
    assert report['stable_unmapped'] == 0
    assert [(x['event_id'], x['reason']) for x in report['identity_review']] == [
        ('42', 'start_time_changed'), ('43', 'ordered_teams_changed')]


def test_capture_cutoff_exact_tip_and_league_scope(tmp_path):
    a = sample(tmp_path / 'a.json', '2026-10-24T22:00:00Z', {},
               dict(event_id='43', model_league='X'),
               dict(event_id='44', league_name='Different league'))
    b = sample(tmp_path / 'b.json', '2026-10-25T00:30:00Z',
               dict(pre_match=False), dict(event_id='44', start_utc='2026-10-26T22:00:00Z'))
    before = audit([a, b], 'Target league', '2026-10-24T22:00:00Z')
    assert before['capture_files_read'] == 1 and before['provider_identities'] == 2
    assert before['stable_unmapped'] == before['stable_model_mapped'] == 1
    after = audit([a, b], 'Target league', '2026-10-25T01:00:00Z')
    assert after['provider_identities'] == 3 and after['not_prematch_rows'] == 1
    assert after['stable_unmapped'] == 2


@pytest.mark.parametrize('row, pattern', [
    (dict(captured_at_utc='2026-10-21T01:00:00Z'), 'capture timestamp'),
    (dict(start_utc='2026-10-25T00:30:00'), 'timezone'),
    (dict(pre_match=False), 'pregame flag'),
])
def test_invalid_capture_fails_loudly(tmp_path, row, pattern):
    p = sample(tmp_path / 'a.json', '2026-10-24T22:00:00Z', row)
    with pytest.raises(ValueError, match=pattern):
        audit([p], 'Target league', '2026-10-24T22:00:00Z')


def test_real_snapshot_keeps_user_target_unmapped():
    path = Path('data/observations/odds/iddaa_20261024T222858585928Z.json')
    report = audit([path], 'Uruguay Basketbol Ligi', '2026-10-24T22:29:00Z')
    target = [x for x in report['stable_events'] if x['event_id'] == '3304645']
    assert len(target) == 1 and target[0]['model_league'] is None
    assert target[0]['home'] == 'Hebraica Macabi' and target[0]['away'] == 'Urunday Universitario'
    assert target[0]['start_utc'] == '2026-10-25T00:30:00+00:00'
