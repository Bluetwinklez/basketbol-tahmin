"""Verify actual prior games and the pre-tip window for a frozen rest cohort."""

import argparse
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

from scripts.audit_nba_rest_calendar import ET, NEXT, SHORT, candidate_window, instant, matched_day, ordered_dates

MAX_AGE = timedelta(minutes=90)


def day_for(event):
    return instant(event['tip']).astimezone(ET).date()


def find_exact(expected, rows):
    relevant = [r for r in rows if r['nba_id'] == expected['nba_id'] or r['espn_id'] == expected['espn_id']]
    if len(relevant) != 1:
        raise ValueError(f'Missing or ambiguous fixture {expected["nba_id"]}')
    [row] = relevant
    for key in ('nba_id', 'espn_id', 'home', 'away', 'regular', 'neutral'):
        if row[key] != expected[key]:
            raise ValueError(f'Changed fixture identity, teams or venue: {expected["nba_id"]}')
    if instant(row['tip']) != instant(expected['tip']):
        raise ValueError(f'Changed scheduled tip: {expected["nba_id"]}')
    return row


def verify_prior(nba, espn, scheduled_tip, captures, cutoff):
    status = espn['status']['type']
    if (nba['gameStatus'] != 3 or status['name'] != 'STATUS_FINAL' or status['completed'] is not True):
        raise ValueError('Earlier rest fixture is not final at both providers')
    start, end = [instant(nba[key]) if nba.get(key) else None
                  for key in ('actualStartTimeUTC', 'actualEndTimeUTC')]
    if (start is None or end is None or not scheduled_tip - timedelta(hours=1) <= start < end
            <= min(captures) <= max(captures) <= cutoff):
        raise ValueError('Earlier fixture actual tip or final time is unverified')
    espn_scores = {club['homeAway']: int(club['score']) for club in espn['competitors']}
    scores = [nba[key + 'Team']['score'] for key in ('home', 'away')]
    if (any(type(score) is not int or score <= 0 for score in scores) or scores[0] == scores[1]
            or scores != [espn_scores['home'], espn_scores['away']]):
        raise ValueError('Earlier fixture final scores do not corroborate')
    # Return timing evidence only, not result scores or an adjusted probability.
    return dict(actual_tip=start.isoformat(), actual_end=end.isoformat())


def verify_candidate(candidate, boards, cutoff):
    event = candidate['event']
    tip = instant(event['tip'])
    board = boards[day_for(event)]
    if tip <= cutoff or not find_exact(event, board['joined'])['scheduled']:
        raise ValueError('Target fixture is not jointly scheduled after the cutoff')
    prior, hours = {}, {}
    for side in ('home', 'away'):
        expected = candidate[side + '_prior']
        past = boards[day_for(expected)]
        if event[side] not in (expected['home'], expected['away']):
            raise ValueError('Earlier fixture does not contain the target club')
        find_exact(expected, past['joined'])
        e = past['espn'][expected['espn_id']]
        n = past['nba'][expected['nba_id']]
        timing = verify_prior(n, e, instant(expected['tip']), past['captures'], cutoff)
        prior[side] = dict(nba_id=expected['nba_id'], espn_id=expected['espn_id'], **timing)
        hours[side] = (tip - instant(timing['actual_tip'])).total_seconds() / 3600
        if hours[side] < SHORT[0]:
            raise ValueError('Unusable gap between prior actual and target scheduled tip')
    short = [side for side, gap in hours.items() if SHORT[0] <= gap <= SHORT[1]]
    if short != [candidate['short_rest_side']]:
        raise ValueError('Actual prior tips change the planned short-rest group')
    return dict(event=event, verified_priors=prior, hours=hours, short_rest_side=short[0])


def get_board(directory, day, cutoff):
    suffix = f'{day:%Y%m%d}'
    files = [directory / f'nba-{suffix}.html', directory / f'espn-{suffix}.json']
    captures = [instant(p.with_suffix('.time').read_text(encoding='utf8').strip()) for p in files]
    if any(not cutoff - MAX_AGE <= t <= cutoff for t in captures):
        raise ValueError(f'Stale or future-stamped source board: {day}')
    raw = [p.read_bytes() for p in files]
    match = NEXT.search(raw[0].decode())
    if not match:
        raise ValueError(f'Missing official board for {day}')
    nba = json.loads(match[1])['props']['pageProps']
    espn = json.loads(raw[1])
    return dict(
        joined=matched_day(day, nba, espn), captures=captures,
        nba={c['cardData']['gameId']: c['cardData'] for m in nba['gameCardFeed']['modules']
             for c in m.get('cards', []) if c.get('cardType') == 'game'},
        espn={e['id']: e['competitions'][0] for e in espn['events']},
        sources=[dict(name=label, captured=t.isoformat(), sha256=sha256(blob).hexdigest())
                 for label, t, blob in zip(('nba.com', 'espn'), captures, raw, strict=True)],
    )


def preflight(directory, source, day, cutoff):
    data = source.read_bytes()
    plan = json.loads(data)
    if plan['evidence_kind'] != 'prospective_schedule_only_not_forecasts' or not (
        instant(plan['capture_completed_utc']) < cutoff and cutoff.astimezone(ET).date() <= day
    ):
        raise ValueError('Not a previously captured prospective calendar')
    cohort = [x for x in plan['candidates'] if day_for(x['event']) == day]
    if not cohort:
        raise ValueError(f'No preselected candidates for {day}')
    dates = {day_for(game[key]) for game in cohort for key in ('event', 'home_prior', 'away_prior')}
    boards = {d: get_board(directory, d, cutoff) for d in ordered_dates(min(dates), day)}
    schedule = [row for board in boards.values() for row in board['joined']]
    current = candidate_window(schedule, day, day, cutoff)
    eligible = {x['event']['nba_id']: x for x in current['candidates']}
    for planned in cohort:
        event_id = planned['event']['nba_id']
        if event_id not in eligible or any(
            eligible[event_id][key]['nba_id'] != planned[key]['nba_id']
            for key in ('home_prior', 'away_prior')
        ):
            raise ValueError(f'Latest scheduled priors have changed for {event_id}')
    verified = [verify_candidate(game, boards, cutoff) for game in cohort]
    return dict(evidence_kind='preflight_only_not_forecast', cutoff=cutoff.isoformat(),
                plan_sha256=sha256(data).hexdigest(), candidates=verified,
                sources={d.isoformat(): board['sources'] for d, board in boards.items()})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('manifest', type=Path)
    cli.add_argument('day', type=date.fromisoformat)
    cli.add_argument('--output', required=True, type=Path)
    args = cli.parse_args()
    # Use the wall clock for live runs. The core function takes a clock for tests.
    outcome = preflight(args.directory, args.manifest, args.day, datetime.now(UTC))
    with args.output.open('x', encoding='utf8') as f:
        f.write(json.dumps(outcome, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
