from datetime import date

import pytest

from scripts.audit_nba_rest_calendar import candidate_window, instant, matched_day

DAY = date(2026, 12, 14)


def boards():
    tip = '2026-12-15T00:00:00Z'
    official = dict(hasError=False, selectedDate=DAY.isoformat(), gameCardFeed={'modules': [{'cards': [
        dict(cardType='game', cardData=dict(
            leagueId='00', gameId='0022600355', gameTimeUtc=tip, seasonType='Regular Season',
            gameStatus=1, homeTeam={'teamTricode': 'CHA'}, awayTeam={'teamTricode': 'TOR'}, isNeutral=False))
    ]}]})
    competitor = dict(competitors=[
        dict(homeAway='away', team={'abbreviation': 'TOR'}),
        dict(homeAway='home', team={'abbreviation': 'CHA'}),
    ], neutralSite=False, status={'type': {'name': 'STATUS_SCHEDULED'}})
    espn = dict(leagues=[{'abbreviation': 'NBA'}], events=[
        dict(id='401910104', date=tip, competitions=[competitor])])
    return official, espn


def test_exact_timezone_and_ordered_club_join():
    nba, espn = boards()
    espn['events'][0]['date'] = '2026-12-14T19:00:00-05:00'
    assert matched_day(DAY, nba, espn) == [dict(
        nba_id='0022600355', espn_id='401910104', tip='2026-12-15T00:00:00+00:00',
        home='CHO', away='TOR', regular=True, neutral=False, scheduled=True)]


@pytest.mark.parametrize('damage', ['missing_event', 'shifted_tip', 'neutral', 'duplicate_id', 'postponed'])
def test_disagreement_or_invalid_schedule_is_rejected(damage):
    nba, espn = boards()
    event = espn['events'][0]
    if damage == 'missing_event':
        espn['events'].clear()
    elif damage == 'shifted_tip':
        event['date'] = '2026-12-15T00:01:00Z'
    elif damage == 'neutral':
        event['competitions'][0]['neutralSite'] = True
    elif damage == 'postponed':
        event['competitions'][0]['status']['type']['name'] = 'STATUS_POSTPONED'
    else:
        espn['events'].append(event)
    with pytest.raises(ValueError):
        matched_day(DAY, nba, espn)


def entry(n, tip, home, away, neutral=False):
    return dict(nba_id=str(n), espn_id=str(100+n), tip=tip, home=home, away=away,
                regular=True, neutral=neutral, scheduled=True)


def test_workload_uses_earlier_scheduled_regular_games_only():
    cutoff = instant('2026-12-11T01:53:00Z')
    rows = [
        entry(1, '2026-12-13T00:00:00Z', 'CHO', 'WAS'),
        entry(2, '2026-12-13T20:30:00Z', 'TOR', 'DAL'),
        entry(3, '2026-12-14T01:00:00Z', 'CHO', 'DAL', neutral=True),
        entry(4, '2026-12-15T00:00:00Z', 'CHO', 'TOR'),
        entry(5, '2026-12-15T02:00:00Z', 'WAS', 'CHI'),
    ]
    found = candidate_window(rows[::-1], DAY, DAY, cutoff)
    assert found['targets'] == 2 and found['unknown_prior'] == ['5']
    [candidate] = found['candidates']
    assert candidate['short_rest_side'] == 'away'
    assert (candidate['home_hours'], candidate['away_hours']) == (48, 27.5)
    assert candidate['home_prior']['nba_id'] == '1'
    assert candidate['away_prior']['nba_id'] == '2'


def test_same_club_cannot_have_overlapping_starts():
    cutoff = instant('2026-12-11T01:53:00Z')
    rows = [entry(1, '2026-12-15T00:00:00Z', 'CHO', 'TOR'),
            entry(2, '2026-12-15T01:00:00Z', 'CHO', 'WAS')]
    with pytest.raises(ValueError, match='Conflicting NBA team schedule'):
        candidate_window(rows, DAY, DAY, cutoff)


def test_already_started_target_is_not_counted():
    rows = [entry(1, '2026-12-15T00:00:00Z', 'CHO', 'TOR')]
    assert candidate_window(rows, DAY, DAY, instant('2026-12-15T00:00:00Z'))['targets'] == 0
