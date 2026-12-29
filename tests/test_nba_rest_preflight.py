import copy
from datetime import date

import pytest

from scripts.audit_nba_rest_calendar import instant
from scripts.preflight_nba_rest_shadow import get_board, verify_candidate, verify_prior

SCHEDULED = instant('2026-12-13T20:30:00Z')
CAPTURES = [instant('2026-12-14T22:40:00Z'), instant('2026-12-14T22:42:00Z')]
CUTOFF = instant('2026-12-14T22:47:00Z')


def finals():
    nba = dict(gameStatus=3, actualStartTimeUTC='2026-12-13T20:40:00Z',
               actualEndTimeUTC='2026-12-13T22:41:00Z',
               homeTeam={'score': 106}, awayTeam={'score': 95})
    espn = dict(status={'type': {'name': 'STATUS_FINAL', 'completed': True}},
                competitors=[{'homeAway': 'away', 'score': '95'}, {'homeAway': 'home', 'score': '106'}])
    return nba, espn


def test_verified_prior_uses_actual_start_not_scheduled_tip():
    result = verify_prior(*finals(), SCHEDULED, CAPTURES, CUTOFF)
    assert result['actual_tip'] == '2026-12-13T20:40:00+00:00'
    assert not any('score' in key for key in result)


@pytest.mark.parametrize('damage', ['nba_live', 'espn_live', 'missing_tip', 'early_final', 'post_capture', 'scores'])
def test_unverified_prior_does_not_make_an_eligible_pair(damage):
    nba, espn = finals()
    if damage == 'nba_live':
        nba['gameStatus'] = 2
    if damage == 'espn_live':
        espn['status']['type']['completed'] = False
    if damage == 'missing_tip':
        nba['actualStartTimeUTC'] = None
    if damage == 'early_final':
        nba['actualEndTimeUTC'] = '2026-12-13T20:39:00Z'
    if damage == 'post_capture':
        nba['actualEndTimeUTC'] = '2026-12-14T22:41:00Z'
    if damage == 'scores':
        nba['homeTeam']['score'] = 105
    with pytest.raises(ValueError):
        verify_prior(nba, espn, SCHEDULED, CAPTURES, CUTOFF)


def sample():
    def event(i, h, a, tip, pending):
        return dict(nba_id=str(i), espn_id=str(i+100), home=h, away=a, regular=True, neutral=False,
                    tip=tip, scheduled=pending)

    target = event(1, 'CHO', 'TOR', '2026-12-15T00:00:00Z', True)
    home = event(2, 'CHO', 'WAS', '2026-12-13T00:00:00Z', False)
    away = event(3, 'TOR', 'DAL', '2026-12-13T20:30:00Z', False)
    n, e = finals()
    home_final = dict(n, actualStartTimeUTC='2026-12-13T00:05:00Z', actualEndTimeUTC='2026-12-13T02:00:00Z')
    boards = {
        date(2026, 12, 12): dict(joined=[home], nba={'2': home_final}, espn={'102': e}, captures=CAPTURES),
        date(2026, 12, 13): dict(joined=[away], nba={'3': n}, espn={'103': copy.deepcopy(e)}, captures=CAPTURES),
        date(2026, 12, 14): dict(joined=[dict(target)], captures=CAPTURES),
    }
    return dict(event=target, home_prior=home, away_prior=away, short_rest_side='away'), boards


def test_candidate_accepts_only_pregame_and_keeps_paired_research_identity():
    c, boards = sample()
    result = verify_candidate(c, boards, CUTOFF)
    assert result['short_rest_side'] == 'away'
    assert result['verified_priors']['away']['nba_id'] == '3'
    assert result['hours']['away'] == pytest.approx(27 + 1/3)
    with pytest.raises(ValueError, match='after the cutoff'):
        verify_candidate(c, boards, instant(c['event']['tip']))


def test_target_tip_change_rejects_original_pair():
    c, boards = sample()
    boards[date(2026, 12, 14)]['joined'][0]['tip'] = '2026-12-15T00:25:00Z'
    with pytest.raises(ValueError, match='Changed scheduled tip'):
        verify_candidate(c, boards, CUTOFF)


def test_board_capture_freshness_checked_before_payload(tmp_path):
    (tmp_path / 'nba-20261214.time').write_text('2026-12-14T20:00:00Z', encoding='utf8')
    (tmp_path / 'espn-20261214.time').write_text('2026-12-14T22:35:00Z', encoding='utf8')
    with pytest.raises(ValueError, match='Stale or future-stamped'):
        get_board(tmp_path, date(2026, 12, 14), CUTOFF)
