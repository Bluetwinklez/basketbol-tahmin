"""Timestamped NBA fixtures and finals from ESPN's dated scoreboards."""
import json
from datetime import timedelta

import pandas as pd

from ..live_feed import CODES, ESPN
from ..quality import timestamp
from .http import CachedHTTP
from .nba_kutu import ESPN_KOD


# Canonical ev/dep values in data/maclar.parquet (NBA rows).
ARCHIVE_CODES = frozenset('''ATL BOS BRK CHI CHO CLE DAL DEN DET GSW HOU IND LAC LAL MEM
                            MIA MIL MIN NOP NYK OKC ORL PHI PHO POR SAC SAS TOR UTA WAS'''.split())
ESPN_CODES = {**ESPN_KOD, **CODES}
WINDOW_DAYS = 7
# Dated boards per run when older results are missing; at the shared pace about two minutes.
BACKFILL_CAP = 20


def _status(status):
    state, name = status.get('state'), status.get('name')
    if state == 'pre' and name in (None, 'STATUS_SCHEDULED') and status.get('completed') is not True:
        return 'scheduled'
    if state == 'post' and name in (None, 'STATUS_FINAL') and status.get('completed') is True:
        return 'final'
    return 'other'


def _counts(event, game):
    """Preseason (season type 1) and All-Star games are not league results."""
    return (event.get('season', {}).get('type') != 1
            and game.get('type', {}).get('abbreviation') != 'ALLSTAR')


def _future_cup_placeholder(event, game, home, away, tricodes, status, captured):
    """Recognize ESPN's empty future NBA Cup bracket, not a real fixture."""
    if (tricodes != ['TBD', 'TBD'] or status.get('state') != 'pre'
            or status.get('name') != 'STATUS_SCHEDULED' or status.get('completed') is not False
            or game.get('timeValid') is not True):
        return False
    ids = {home['team'].get('id'), away['team'].get('id')}
    if ids != {'-1', '-2'} or any(
        side.get('id') != side['team'].get('id') or side.get('score') != '0'
        for side in (home, away)
    ):
        return False
    notes = game.get('notes')
    return (isinstance(notes, list) and any(
        isinstance(note, dict) and note.get('type') == 'event' and note.get('headline') == 'NBA Cup Championship'
        for note in notes
    ) and timestamp(event['date']) > timestamp(captured))


def parse_espn(payload, captured_at, source_url):
    """Return scheduled fixtures and completed results; ignore other states."""
    if not any(league.get('abbreviation') == 'NBA' for league in payload.get('leagues', [])):
        raise ValueError('Wrong ESPN scoreboard league; expected NBA')
    events = payload.get('events')
    if not isinstance(events, list):
        raise ValueError('Missing ESPN NBA scoreboard events')
    captured = timestamp(captured_at).isoformat()
    fixtures, results = [], []
    unknown, seen = set(), set()
    for event in events:
        event_id = event['id']
        if not event_id or event_id in seen:
            raise ValueError(f'Missing or duplicate ESPN NBA event ID: {event_id!r}')
        seen.add(event_id)
        competitions = event.get('competitions', [])
        if len(competitions) != 1:
            raise ValueError(f'Ambiguous ESPN NBA competition for {event_id}')
        game = competitions[0]
        if not _counts(event, game):
            continue
        competitors = game.get('competitors', [])
        sides = {team['homeAway']: team for team in competitors}
        if len(competitors) != 2 or set(sides) != {'home', 'away'}:
            raise ValueError(f'Invalid ESPN NBA competitors for {event_id}')
        home, away = sides['home'], sides['away']
        tricodes = [side['team']['abbreviation'] for side in (home, away)]
        status_type = game.get('status', event.get('status', {})).get('type', {})
        if _future_cup_placeholder(event, game, home, away, tricodes, status_type, captured):
            continue
        codes = [ESPN_CODES.get(code, code) for code in tricodes]
        invalid = [code for code, mapped in zip(tricodes, codes) if mapped not in ARCHIVE_CODES]
        if invalid:
            unknown.update(invalid)
            continue
        if codes[0] == codes[1]:
            raise ValueError(f'Identical ESPN NBA teams for {event_id}')
        status = _status(status_type)
        if status == 'other' or game.get('timeValid') is False:
            continue
        row = dict(event_id=event_id, league='NBA', home=codes[0], away=codes[1],
                   home_name=home['team'].get('displayName') or codes[0],
                   away_name=away['team'].get('displayName') or codes[1],
                   start_utc=timestamp(event['date']).isoformat(), captured_at=captured,
                   source_url=source_url, status=status)
        # ESPN's designated home team is not a venue assignment. The
        # championship note is independently useful if the venue flag is absent
        # or contradicts the tournament's published neutral-site format.
        notes = game.get('notes')
        cup_final = isinstance(notes, list) and any(
            isinstance(note, dict) and note.get('type') == 'event'
            and note.get('headline') == 'NBA Cup Championship' for note in notes
        )
        if game.get('neutralSite') is True or cup_final:
            row['neutral_site'] = True
        if status == 'final':
            row.update(home_score=int(home['score']), away_score=int(away['score']))
            if 'type' in event.get('season', {}):
                row['season_type'] = event['season']['type']
            period = game.get('status', event.get('status', {})).get('period')
            if type(period) is int and period >= 4:
                row['overtime'] = period > 4
            results.append(row)
        else:
            fixtures.append(row)
    if unknown:
        raise ValueError(f'Unknown ESPN NBA team tricodes: {", ".join(sorted(unknown))}')
    return fixtures, results


def _finished(payload):
    """Every league game on the board is final, postponed or canceled."""
    for event in payload['events']:
        game = event['competitions'][0]
        status = game.get('status', event.get('status', {})).get('type', {})
        if (_counts(event, game) and _status(status) != 'final'
                and status.get('name') not in ('STATUS_POSTPONED', 'STATUS_CANCELED')):
            return False
    return True


def backfill(days):
    """Read past boards one at a time: (finals, finished dates, error). Keep what arrived first."""
    http, results, complete = CachedHTTP(), [], set()
    for day in days:
        url = f"{ESPN}?dates={day.replace('-', '')}"
        try:
            payload = json.loads(http.get(url, nba=True, refresh=True))
            _, finals = parse_espn(payload, pd.Timestamp.now(tz='UTC'), url)
        except Exception as exc:
            return results, complete, f'{day}: {type(exc).__name__}: {exc}'
        results.extend(finals)
        if _finished(payload):
            complete.add(day)
    return results, complete, None


def collect(complete=None):
    """Fetch seven dated boards through today for finals and seven ahead for fixtures.

    Past dates whose games are all finished are added to complete when a set is given.
    """
    today = pd.Timestamp.now(tz='America/New_York').date()
    http = CachedHTTP()
    fixtures, results = {}, {}
    for offset in range(1 - WINDOW_DAYS, 8):
        day = today + timedelta(days=offset)
        url = f'{ESPN}?dates={day:%Y%m%d}'
        raw = http.get(url, nba=True, refresh=True)
        captured = pd.Timestamp.now(tz='UTC')
        payload = json.loads(raw)
        scheduled, finals = parse_espn(payload, captured, url)
        if complete is not None and offset < 0 and _finished(payload):
            complete.add(f'{day:%Y-%m-%d}')
        for fixture in scheduled if offset >= -1 else ():
            if timestamp(fixture['start_utc']) > captured:
                fixtures[fixture['event_id']] = fixture
        if offset <= 0:
            for row in finals:
                event_id = row['event_id']
                previous = results.get(event_id)
                identity = ('home', 'away', 'start_utc', 'home_score', 'away_score')
                if previous is not None and any(previous[key] != row[key] for key in identity):
                    raise ValueError(f'Conflicting NBA finals across dated boards: {event_id}')
                results.setdefault(event_id, row)
    return [row for event_id, row in fixtures.items() if event_id not in results], list(results.values())
