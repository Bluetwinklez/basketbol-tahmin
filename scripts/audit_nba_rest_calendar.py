"""Find prospective NBA short-rest candidates from two matching dated schedules."""

import argparse
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from bbtahmin.veri.nba_schedule import ARCHIVE_CODES, ESPN_CODES

ET = ZoneInfo('America/New_York')
SHORT = (6, 30)
NBA_ID = re.compile(r'[0-9]{10}')
ESPN_ID = re.compile(r'[0-9]+')
NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def instant(value):
    moment = datetime.fromisoformat(value)
    if moment.utcoffset() is None:
        raise ValueError('NBA schedule timestamps must include their UTC offset')
    return moment


def ordered_dates(first, last):
    if first > last:
        raise ValueError('Reversed NBA date window')
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def matched_day(day, nba, espn):
    """Join by exact tip and ordered clubs, not by position or display names."""
    if nba.get('hasError') is not False or nba.get('selectedDate') != day.isoformat():
        raise ValueError(f'Wrong or unavailable NBA.com board for {day}')
    if not any(league.get('abbreviation') == 'NBA' for league in espn['leagues']):
        raise ValueError(f'Wrong ESPN league for {day}')

    def key(tip, clubs):
        t = instant(tip)
        pair = tuple(ESPN_CODES.get(code, code) for code in clubs)
        if t.astimezone(ET).date() != day or len(set(pair)) != 2 or not set(pair) <= ARCHIVE_CODES:
            raise ValueError(f'Invalid ordered teams or tip for {day}')
        return (t, *pair)

    def insert(board, k, match_id, neutral, kind, scheduled):
        if k in board or any(row[0] == match_id for row in board.values()) or type(neutral) is not bool:
            raise ValueError(f'Duplicate NBA event or missing venue status for {day}')
        board[k] = (match_id, neutral, kind, scheduled)

    official, independent = {}, {}
    for module in nba['gameCardFeed']['modules']:
        for card in module.get('cards', []):
            if card.get('cardType') != 'game':
                continue
            g = card['cardData']
            if g['leagueId'] != '00' or not NBA_ID.fullmatch(g['gameId']):
                raise ValueError(f'Invalid NBA.com event for {day}')
            k = key(g['gameTimeUtc'], [g['homeTeam']['teamTricode'], g['awayTeam']['teamTricode']])
            if g['gameStatus'] not in (1, 2, 3):
                raise ValueError(f'Unusable NBA.com schedule status for {day}')
            insert(official, k, g['gameId'], g['isNeutral'], g['seasonType'], g['gameStatus'] == 1)
    for event in espn['events']:
        games = event['competitions']
        if len(games) != 1 or not ESPN_ID.fullmatch(event['id']):
            raise ValueError(f'Invalid ESPN event for {day}')
        g = games[0]
        sides = {c['homeAway']: c['team']['abbreviation'] for c in g['competitors']}
        if len(g['competitors']) != 2 or set(sides) != {'home', 'away'} or g.get('timeValid') is False:
            raise ValueError(f'Invalid ESPN teams or tip for {day}')
        k = key(event['date'], [sides['home'], sides['away']])
        status = g['status']['type']
        if status.get('name') not in ('STATUS_SCHEDULED', 'STATUS_FINAL', 'STATUS_IN_PROGRESS', 'STATUS_HALFTIME',
                                      'STATUS_END_PERIOD'):
            raise ValueError(f'Unusable ESPN schedule status for {day}')
        insert(independent, k, event['id'], g['neutralSite'], None, status['name'] == 'STATUS_SCHEDULED')

    if official.keys() != independent.keys() or any(
        row[1] != independent[k][1] for k, row in official.items()
    ):
        raise ValueError(f'NBA.com and ESPN disagree on teams, tips or venues for {day}')
    return [
        dict(nba_id=row[0], espn_id=independent[k][0], home=k[1], away=k[2],
             tip=k[0].isoformat(), regular=row[2] == 'Regular Season', neutral=row[1],
             scheduled=row[3] and independent[k][3])
        for k, row in sorted(official.items())
    ]


def candidate_window(schedule, start, end, captured):
    """Use only earlier regular-season scheduled tips; never read outcomes."""
    earlier, ids, slots = {}, [set(), set()], set()
    unknown_prior, targets, candidates = [], 0, []
    for game in sorted(schedule, key=lambda row: instant(row['tip'])):
        for id_key, seen in zip(('nba_id', 'espn_id'), ids, strict=True):
            if game[id_key] in seen:
                raise ValueError('Duplicate source ID across NBA days')
            seen.add(game[id_key])
        if not game['regular'] or game['neutral']:
            continue
        tip = instant(game['tip'])
        day = tip.astimezone(ET).date()
        clubs = game['home'], game['away']
        prior = [earlier.get(team) for team in clubs]
        gaps = [None if p is None else (tip - instant(p['tip'])).total_seconds() / 3600 for p in prior]
        for club in clubs:
            if (club, tip) in slots or (earlier.get(club) and
               (tip - instant(earlier[club]['tip'])).total_seconds() < 3600 * SHORT[0]):
                raise ValueError('Conflicting NBA team schedule')
            slots.add((club, tip))
            earlier[club] = game
        if not (start <= day <= end and tip > captured):
            continue
        if not game['scheduled']:
            raise ValueError('Target NBA fixture is not scheduled at both sources')
        targets += 1
        if None in gaps:
            unknown_prior.append(game['nba_id'])
            continue
        short = [SHORT[0] <= gap <= SHORT[1] for gap in gaps]
        if sum(short) == 1:
            candidates.append(dict(
                event=game, short_rest_side='home' if short[0] else 'away',
                home_hours=gaps[0], away_hours=gaps[1],
                home_prior=prior[0], away_prior=prior[1],
            ))
    return dict(targets=targets, unknown_prior=unknown_prior, candidates=candidates)


def audit(directory, start, end, captured):
    capture = instant(captured)
    if start <= capture.astimezone(ET).date():
        raise ValueError('The prospective window must start after the capture date')
    schedule, daily = [], {}
    # Include four full days before the target window; never guess missing priors.
    for day in ordered_dates(start - timedelta(days=4), end):
        nba_raw = (directory / f'nba-{day:%Y%m%d}.html').read_bytes()
        espn_raw = (directory / f'espn-{day:%Y%m%d}.json').read_bytes()
        match = NEXT.search(nba_raw.decode())
        if match is None:
            raise ValueError(f'Missing NBA.com embedded schedule for {day}')
        nba = json.loads(match[1])['props']['pageProps']
        matched = matched_day(day, nba, json.loads(espn_raw))
        schedule.extend(matched)
        daily[day.isoformat()] = dict(
            matches=len(matched), nba_sha256=sha256(nba_raw).hexdigest(), espn_sha256=sha256(espn_raw).hexdigest())
    return dict(
        evidence_kind='prospective_schedule_only_not_forecasts',
        capture_completed_utc=capture.isoformat(), target_days_et=[start.isoformat(), end.isoformat()],
        short_rest_hours=list(SHORT), daily=daily, **candidate_window(schedule, start, end, capture),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('start', type=date.fromisoformat)
    parser.add_argument('end', type=date.fromisoformat)
    parser.add_argument('--captured', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = audit(args.directory, args.start, args.end, args.captured)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
