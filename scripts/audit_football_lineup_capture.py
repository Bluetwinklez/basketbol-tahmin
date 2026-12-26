"""Research-only T-30 lineup availability capture on the fixed 19-game England slate."""
import argparse
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

RECEIPT = 'c103b93d957ee6f9b9410ebc71d389e75f279a7a512c19da9aae6c27d0cd5e56'
LEAGUES = {'EN1': 'eng.1', 'EN2': 'eng.2'}
SCHEDULED = ('pre', 'STATUS_SCHEDULED', False)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def instant(s):
    t = datetime.fromisoformat(s)
    if t.utcoffset() != timedelta(0):
        raise ValueError('Expected UTC timestamp')
    return t


def status(c):
    s = c['status']['type']
    return s['state'], s['name'], s['completed']


def competition(event):
    c, = event['competitions']
    if event['id'] != c['id'] or instant(event['date']) != instant(c['date']):
        raise ValueError('Event/competition disagrees')
    return c


def identity(c):
    teams = c['competitors']
    if len(teams) != 2 or {t['homeAway'] for t in teams} != {'home', 'away'}:
        raise ValueError('Ambiguous ordered competitors')
    return {t['homeAway']: t['team']['id'] for t in teams}


def validate_summary(body, fixed, team_ids, observed):
    start = instant(fixed['start_utc'])
    if not instant(fixed['reference_recorded_at_utc']) < observed <= start-timedelta(minutes=30):
        raise ValueError('Outside predeclared T-30 window')
    header = body['header']
    c, = header['competitions']
    if (header['id'] != fixed['provider_event_id'] or c['id'] != fixed['provider_event_id']
            or instant(c['date']) != start or identity(c) != team_ids or status(c) != SCHEDULED):
        raise ValueError('Summary identity, start or pregame state disagrees')
    rosters = body.get('rosters', [])
    if len(rosters) != 2 or {r['homeAway'] for r in rosters} != {'home', 'away'}:
        raise ValueError('Missing or ambiguous rosters')
    result = {}
    all_ids = set()
    for r in rosters:
        side = r['homeAway']
        if r['team']['id'] != team_ids[side]:
            raise ValueError('Roster team mismatch')
        players = r.get('roster', [])
        if not players:
            continue
        ids = [p['athlete']['id'] for p in players]
        if (any(not isinstance(v, str) or not v.isdigit() for v in ids)
                or len(set(ids)) != len(ids) or all_ids.intersection(ids)
                or any(type(p.get('starter')) is not bool for p in players)):
            raise ValueError('Ambiguous player IDs or starter flags')
        all_ids.update(ids)
        starters = [p['athlete']['id'] for p in players if p['starter']]
        if len(starters) != 11:
            raise ValueError('Not exactly eleven explicit starters')
        result[side] = dict(team_id=team_ids[side], starters=starters, squad_size=len(players))
    return result


def run(original, captures):
    raw = (original/'replay.json').read_bytes()
    if sha(raw) != RECEIPT:
        raise ValueError('Wrong frozen fixed slate')
    freeze = json.loads(raw)
    rows = freeze['pairs']
    if len(rows) != 19 or len({r['provider_event_id'] for r in rows}) != 19:
        raise ValueError('Wrong fixed slate size')
    result = []
    for league, slug in LEAGUES.items():
        old = (original/f'{slug}.json').read_bytes()
        if sha(old) != freeze['source_evidence'][league]['sha256']:
            raise ValueError('Original board hash differs')
        board = (captures/f'{slug}.json').read_bytes()
        board_at = instant((captures/f'{slug}.utc').read_text(encoding='utf8').strip())
        events = json.loads(board)
        if len(events['leagues']) != 1 or events['leagues'][0]['slug'] != slug:
            raise ValueError('Wrong league board')
        fixed = [r for r in rows if r['league'] == league]
        ids = {r['provider_event_id'] for r in fixed}
        lookup, earlier = ({e['id']: e for e in x['events']} for x in (events, json.loads(old)))
        if set(lookup) != ids or len(events['events']) != len(ids) or set(earlier) != ids:
            raise ValueError('Incomplete or duplicated slate')
        for f in fixed:
            eid = f['provider_event_id']
            start = instant(f['start_utc'])
            c, prior = competition(lookup[eid]), competition(earlier[eid])
            team_ids = identity(prior)
            if identity(c) != team_ids or instant(c['date']) != start or instant(prior['date']) != start:
                raise ValueError('Board identity/start changed')
            row = {k: f[k] for k in ('event_id','provider_event_id','league','home','away','start_utc','reference_payload_sha256')}
            row.update(board_at=board_at.isoformat(), board_sha256=sha(board), board_state=status(c)[1])
            if board_at > start-timedelta(minutes=30) or status(c) != SCHEDULED:
                row['status'] = 'past_cutoff_or_not_pregame'
            else:
                p = captures/f'{eid}-espn.json'
                if not p.exists() or not p.with_suffix('.utc').exists():
                    row['status'] = 'missing_summary'
                else:
                    b = p.read_bytes()
                    at = instant(p.with_suffix('.utc').read_text(encoding='utf8').strip())
                    row.update(summary_at=at.isoformat(),summary_sha256=sha(b))
                    try:
                        if at < board_at:
                            raise ValueError('Summary captured before board')
                        sides = validate_summary(json.loads(b),f,team_ids,at)
                        row.update(status='available' if len(sides)==2 else 'incomplete_rosters',rosters=sides)
                    except (ValueError,KeyError,TypeError) as exc:
                        row.update(status='rejected',reason=str(exc))
            result.append(row)
    return dict(spec='football-fixed-lineup-capture-v1',cutoff_minutes=30,receipt_sha256=RECEIPT,rows=result,
                available=sum(r['status']=='available' for r in result),total=19,model_changed=False,scored=0)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('original',type=Path)
    p.add_argument('captures',type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.original,a.captures),sort_keys=True,indent=2,allow_nan=False))
