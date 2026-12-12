from datetime import date

import pytest

from bbtahmin.quality import timestamp
from scripts.audit_nba_freshness import confirmed_semis, dated_finals


def event(eid, tip, home, away, status='final', neutral=False):
    final = status == 'final'
    sides = [
        dict(homeAway='home', team=dict(abbreviation=home), score='114'),
        dict(homeAway='away', team=dict(abbreviation=away), score='102'),
    ]
    competition = dict(competitors=sides, neutralSite=neutral, status=dict(
        period=4, type=dict(state='post' if final else 'pre',
                            name='STATUS_FINAL' if final else 'STATUS_SCHEDULED', completed=final)))
    return dict(id=eid, date=tip, competitions=[competition], season=dict(year=2027, type=2))


def board(*events):
    return dict(leagues=[dict(abbreviation='NBA')], events=list(events))


def test_freshness_validates_eastern_date_and_neutral_regular_game():
    day = date(2026, 11, 7)
    clock = timestamp('2026-12-08T08:00Z')
    neutral = event('401909938', '2026-11-08T00:00Z', 'IND', 'DEN', neutral=True)
    content = dated_finals(board(neutral), day, 1, clock, clock)
    assert content[(day, 'IND', 'DEN')]['tarafsiz_saha'] is True
    assert content[(day, 'IND', 'DEN')]['source_event_id'] == '401909938'
    with pytest.raises(ValueError, match='Incorrect date'):
        dated_finals(board(neutral), date(2026, 11, 8), 1, clock, clock)


def test_freshness_rejects_truncation_and_bad_scores_before_analysis():
    day = date(2026, 11, 7)
    clock = timestamp('2026-12-08T08:00Z')
    good = event('401909938', '2026-11-08T00:00Z', 'IND', 'DEN')
    with pytest.raises(ValueError, match='Incomplete finals'):
        dated_finals(board(good), day, 2, clock, clock)
    with pytest.raises(ValueError, match='after research clock'):
        dated_finals(board(good), day, 1, '2026-12-10T00:00Z', clock)
    assert dated_finals(board(), day, 0, clock, clock) == {}
    good['competitions'][0]['competitors'][0]['score'] = '102'
    with pytest.raises(ValueError, match='Invalid final score'):
        dated_finals(board(good), day, 1, clock, clock)


def test_only_fresh_confirmed_host_semis_are_accepted():
    clock = timestamp('2026-12-08T08:00Z')
    captured = '2026-12-08T06:00Z'
    a = event('401937079', '2026-12-09T00:00Z', 'ATL', 'BOS', 'pre')
    b = event('401937080', '2026-12-09T02:30Z', 'MEM', 'SAS', 'pre')
    assert set(confirmed_semis(board(a, b), captured, clock)) == {'401937079', '401937080'}
    with pytest.raises(ValueError, match='stale'):
        confirmed_semis(board(a, b), '2026-12-07T07:00Z', clock)
    with pytest.raises(ValueError, match='Incomplete'):
        confirmed_semis(board(a), captured, clock)
    with pytest.raises(ValueError, match='not confirmed'):
        confirmed_semis(board(a, b), '2026-12-08T22:00Z', timestamp('2026-12-09T00:01Z'))
    b['competitions'][0]['neutralSite'] = True
    with pytest.raises(ValueError, match='not confirmed'):
        confirmed_semis(board(a, b), captured, clock)
