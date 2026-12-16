import json
from pathlib import Path

import pytest

from scripts.evaluate_lsb_coverage import audit, checked_fiba, decode_fiba


def game():
    return dict(fiba_game_id=131151, phase='D', start_utc='2026-10-24T23:10:00+00:00',
                home_id=7992, away_id=66713, home='Flamengo', away='Oberá')


def event(**overrides):
    return dict(dict(event_id='3241619', competition_id='2068', league_name='FIBA Liga Sudamericana, D grub',
                     home='Flamengo', away='Obera Tenis Club', pre_match=True, model_league=None,
                     start_utc='2026-10-24T23:10:00+00:00', captured_at_utc='2026-10-24T22:28:58.585928+00:00'),
                **overrides)


def snapshot(root, events, name='iddaa_sample.json'):
    path = root / name
    path.write_text(json.dumps({'events': events}), encoding='utf8')
    return path


def flight(*objects):
    return ''.join('<script>self.__next_f.push(' + json.dumps([1, json.dumps(o)]) +
                   ')</script>' for o in objects)


def test_original_flamengo_obera_identity_without_a_fake_model(tmp_path):
    src = snapshot(tmp_path, [event()])
    [match] = audit([game()], [src])
    assert match['fiba_game_id'] == 131151
    assert match['model_league'] is None
    assert match['capture_file'] == src.name and len(match['capture_sha256']) == 64


@pytest.mark.parametrize('change', [
    {'start_utc': '2026-10-25T23:10:00+00:00'},
    {'start_utc': '2026-10-24T23:11:00+00:00'},
    {'home': 'Obera Tenis Club', 'away': 'Flamengo'},
    {'home': 'Flamengo U20'},
    {'away': 'Obera'},
    {'competition_id': '2070', 'league_name': 'FIBA Liga Sudamericana, F Grub'},
])
def test_wrong_day_tip_team_orientation_or_phase_is_not_joined(change, tmp_path):
    [row] = audit([game()], [snapshot(tmp_path, [event(**change)])])
    assert row['fiba_game_id'] is None


@pytest.mark.parametrize('change', [
    {'competition_id': '1'},
    {'league_name': 'Brazil'},
    {'pre_match': False},
    {'captured_at_utc': '2026-10-24T23:10:00+00:00'},
    {'captured_at_utc': '2026-10-24T23:11:00+00:00'},
])
def test_other_competition_or_at_or_after_tip_not_counted(change, tmp_path):
    assert not audit([game()], [snapshot(tmp_path, [event(**change)])])


def test_offset_normalized_instead_of_treating_local_time_as_utc(tmp_path):
    [row] = audit([game()], [snapshot(tmp_path, [event(start_utc='2026-10-24T20:10:00-03:00')])])
    assert row['fiba_game_id'] == 131151


def test_naive_provider_timestamps_rejected(tmp_path):
    src = snapshot(tmp_path,[event(start_utc='2026-10-24T20:10:00')])
    with pytest.raises(ValueError, match='offset'):
        audit([game()], [src])


def test_multiple_snapshots_use_earliest_pregame_capture(tmp_path):
    late = snapshot(tmp_path,[event(captured_at_utc='2026-10-24T23:09:00+00:00')], 'iddaa_1.json')
    early = snapshot(tmp_path,[event()], 'iddaa_2.json')
    [row] = audit([game()], [late, early])
    assert row['capture_file'] == early.name


def test_conflicting_provider_event_not_silently_deduplicated(tmp_path):
    src = snapshot(tmp_path,[event(), event(away='Paisas Basktball')])
    with pytest.raises(ValueError, match='identity changed'):
        audit([game()], [src])


def test_two_provider_ids_claiming_one_fixture_fail_closed(tmp_path):
    src = snapshot(tmp_path,[event(),event(event_id='123')])
    with pytest.raises(ValueError, match='same FIBA'):
        audit([game()], [src])


def test_fiba_matches_can_be_decoded_without_executing_javascript():
    rows = [{'teamA': {}, 'gameId': 131151}]
    assert decode_fiba(flight({'games': rows})) == rows
    with pytest.raises(ValueError, match='exactly one'):
        decode_fiba(flight({'games': rows}, {'games': rows}))


def fiba_game():
    return dict(competition=dict(competitionId=209059, season=2026, gender='Men',
                ageCategory='Senior', competitionType='Clubs', discipline='Basketball'),
                gameId=131151, groupPairingCode='D',
                teamA=dict(organisationId=7992, shortName='Flamengo'),
                teamB=dict(organisationId=66713, shortName='Oberá'),
                gameDateTimeUTC='2026-10-24T23:10:00', gameDateTime='2026-10-24T20:10:00',
                ianaTimeZone='America/Sao_Paulo', utcOffset=-3, hasTimeGameDateTime=True,
                isPostponed=False, teamAScore=93, teamBScore=73, statusCode='VALID',
                gameResultStatusCode='VALID', liveGameStatus=999, currentPeriodStatus='E',
                isLive=False, venueName='Maracanazinho', hostCity='Rio de Janeiro')


@pytest.mark.parametrize('change,reason', [
    ({'gameDateTime': '2026-10-24T23:10:00'}, 'tip'),
    ({'hasTimeGameDateTime': False}, 'tip'),
    ({'liveGameStatus': 2}, 'Nonfinal'),
    ({'teamBScore': 93}, 'Nonfinal'),
    ({'teamBScore': 0}, 'Nonfinal'),
    ({'gameId': 0}, 'ID'),
])
def test_invalid_fiba_live_or_nonexact_rows_are_not_valid_results(change, reason):
    with pytest.raises(ValueError, match=reason):
        checked_fiba([dict(fiba_game(), **change)])


def test_fiba_competition_and_phase_completeness_are_required():
    row = fiba_game()
    with pytest.raises(ValueError, match='Incomplete'):
        checked_fiba([row])
    row['competition']['competitionId'] = 209060
    with pytest.raises(ValueError, match='Wrong'):
        checked_fiba([row])


def test_saved_official_audit_distinguishes_results_and_coverage():
    p = Path('docs/kanit/improvement/lsb-coverage/fiba-2026.json')
    facts = json.loads(p.read_text(encoding='utf8'))
    assert len(facts['games']) == 40
    assert len(facts['pregame_observations']) == 5
    assert all(f['fiba_game_id'] and f['model_league'] is None for f in facts['pregame_observations'])
