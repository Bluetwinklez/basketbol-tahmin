"""Audit 2026 Liga Sudamericana fixture identity; never produce predictions."""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from bs4 import BeautifulSoup

from bbtahmin.takim_ad import anahtar
from bbtahmin.veri.competitions import fetch

URL = 'https://www.fiba.basketball/en/events/liga-sudamericana-de-baloncesto-fiba-2026/games'
EXPECTED = {'A': 6, 'B': 6, 'C': 6, 'D': 6, 'E': 6, 'F': 6, '37': 1, '38': 1, '39': 1, '40': 1}
ODDS_PHASES = {'2068': ('D', 'FIBA Liga Sudamericana, D grub'),
               '2070': ('F', 'FIBA Liga Sudamericana, F Grub')}
# Explicit identifiers, checked against FIBA's club names. No fuzzy matching.
CLUBS = {
    'Flamengo': 7992,
    'Obera Tenis Club': 66713,
    'Paisas Basktball': 89856,
    'Defensor Sporting': 59866,
    'Boca Juniors': 2905,
}


def utc(value, *, tagged):
    time = datetime.fromisoformat(value)
    if tagged and time.utcoffset() is None:
        raise ValueError('Provider observation must include an offset')
    return time.replace(tzinfo=timezone.utc) if time.utcoffset() is None else time.astimezone(timezone.utc)


def decode_fiba(html):
    scripts = BeautifulSoup(html, 'html.parser').select('script')
    payloads = []
    prefix = 'self.__next_f.push('
    for s in scripts:
        text = s.get_text().strip()
        if text.startswith(prefix) and text.endswith(')'):
            value = json.loads(text[len(prefix):-1])
            if isinstance(value, list) and len(value) == 2 and value[0] == 1 and isinstance(value[1], str):
                payloads.append(value[1])
    stream = ''.join(payloads)
    candidates = []
    for m in re.finditer(r'"games"\s*:\s*(?=\[)', stream):
        rows, _ = json.JSONDecoder().raw_decode(stream[m.end():])
        if isinstance(rows, list) and rows and isinstance(rows[0], dict) and 'teamA' in rows[0]:
            candidates.append(rows)
    if len(candidates) != 1:
        raise ValueError('Need exactly one FIBA schedule payload')
    return candidates[0]


def checked_fiba(rows):
    games, ids = [], set()
    for row in rows:
        comp = row['competition']
        if (comp['competitionId'], comp['season'], comp['gender'], comp['ageCategory'],
            comp['competitionType'], comp['discipline']) != (209059, 2026, 'Men', 'Senior', 'Clubs', 'Basketball'):
            raise ValueError('Wrong FIBA competition')
        gid, code = row['gameId'], row['groupPairingCode']
        home, away = row['teamA'], row['teamB']
        team_ids = [i['organisationId'] for i in (home, away)]
        if type(gid) is not int or gid <= 0 or gid in ids or any(
            type(n) is not int or n <= 0 for n in team_ids
        ) or team_ids[0] == team_ids[1]:
            raise ValueError('Invalid FIBA game or club ID')
        ids.add(gid)
        start = utc(row['gameDateTimeUTC'], tagged=False)
        local = datetime.fromisoformat(row['gameDateTime'])
        try:
            zone = ZoneInfo(row['ianaTimeZone'])
        except ZoneInfoNotFoundError as exc:
            raise ValueError('Unknown FIBA venue timezone') from exc
        if not row['hasTimeGameDateTime'] or row['isPostponed'] or local.utcoffset() is not None or (
                start.astimezone(zone).replace(tzinfo=None) != local
                or start.astimezone(zone).utcoffset().total_seconds() != row['utcOffset'] * 3600
                or not datetime(2026, 10, 2, tzinfo=timezone.utc) <= start < datetime(2026, 12, 8, tzinfo=timezone.utc)):
            raise ValueError('Invalid or inconsistent FIBA tip')
        a, b = row['teamAScore'], row['teamBScore']
        if (row['statusCode'], row['gameResultStatusCode'], row['liveGameStatus'], row['currentPeriodStatus'],
            row['isLive']) != ('VALID', 'VALID', 999, 'E', False) or any(
                type(n) is not int or n <= 0 for n in (a, b)) or a == b:
            raise ValueError('Nonfinal or invalid FIBA result')
        games.append(dict(fiba_game_id=gid, phase=code, start_utc=start.isoformat(),
                          home_id=team_ids[0], away_id=team_ids[1], home=home['shortName'], away=away['shortName'],
                          venue=row['venueName'], city=row['hostCity'], home_score=a, away_score=b))
    if Counter(g['phase'] for g in games) != EXPECTED or len(
            {i for g in games for i in (g['home_id'], g['away_id'])}) != 16:
        raise ValueError('Incomplete 2026 FIBA schedule')
    return sorted(games, key=lambda d: (d['start_utc'], d['fiba_game_id']))


def audit(games, snapshots):
    club_ids = {anahtar(k): v for k, v in CLUBS.items()}
    index = {}
    for game in games:
        k = (game['phase'], game['start_utc'], game['home_id'], game['away_id'])
        if k in index:
            raise ValueError('Ambiguous fixture key in FIBA')
        index[k] = game
    seen = {}
    for path in sorted(snapshots):
        source = path.read_bytes()
        digest = hashlib.sha256(source).hexdigest()
        for event in json.loads(source)['events']:
            phase = ODDS_PHASES.get(str(event.get('competition_id')))
            if not phase or event.get('league_name') != phase[1] or event.get('pre_match') is not True:
                continue
            start = utc(event['start_utc'], tagged=True)
            captured = utc(event['captured_at_utc'], tagged=True)
            if captured >= start:
                continue
            home, away = map(anahtar, (event['home'], event['away']))
            k = (phase[0], start.isoformat(), club_ids.get(home), club_ids.get(away))
            event_id = str(event['event_id'])
            old = seen.get(event_id)
            item = dict(provider_event_id=event_id, phase=k[0], start_utc=k[1],
                        provider_home=event['home'], provider_away=event['away'],
                        model_league=event.get('model_league'), earliest_capture_utc=captured.isoformat(),
                        capture_file=path.name, capture_sha256=digest)
            game = index.get(k)
            item['fiba_game_id'] = game['fiba_game_id'] if game else None
            if old:
                old_teams = tuple(map(anahtar, (old['provider_home'], old['provider_away'])))
                fixed = ('phase', 'start_utc', 'fiba_game_id', 'model_league')
                if old_teams != (home, away) or any(old[f] != item[f] for f in fixed):
                    raise ValueError('Provider event identity changed across captures')
            if old is None or item['earliest_capture_utc'] < old['earliest_capture_utc']:
                seen[event_id] = item
    matches = [e['fiba_game_id'] for e in seen.values() if e['fiba_game_id'] is not None]
    if len(set(matches)) != len(matches):
        raise ValueError('Multiple provider events claim the same FIBA game')
    return sorted(seen.values(), key=lambda e: (e['start_utc'],e['provider_event_id']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--html', type=Path, help='Use saved official HTML instead of fetching')
    p.add_argument('--snapshots', type=Path, default=Path('data/observations/odds'))
    args = p.parse_args()
    html = args.html.read_bytes().decode('utf8') if args.html else fetch(URL, cache=False)
    games = checked_fiba(decode_fiba(html))
    events = audit(games, args.snapshots.glob('iddaa_*.json'))
    print(json.dumps(dict(source=URL, source_sha256=hashlib.sha256(html.encode('utf8')).hexdigest(),
                          season=2026, competition_id=209059, games=games, pregame_observations=events),
                     indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()
