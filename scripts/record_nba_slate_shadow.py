"""Record a two-source pregame NBA input-freshness comparison (research only)."""
import argparse
from datetime import date
from itertools import groupby
import json
from math import isfinite
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.quality import timestamp
from bbtahmin.runtime_history import merge
from bbtahmin.tahmin import tahmin_et
from bbtahmin.veri.nba_schedule import ESPN, parse_espn
from scripts.audit_nba_freshness import (
    ET, STATS, code, dated_finals, digest, official, reconcile,
)
from scripts.settle_nba_freshness_shadow import DAY as SEMIFINAL_DAY, OFFICIAL_IDS

DAY = date(2026, 12, 10)
COUNT = 13


def confirm(payload, html, espn_captured, nba_captured, clock):
    """Require an exact one-to-one scheduled regular-season slate crosswalk."""
    times = tuple(map(timestamp, (espn_captured, nba_captured)))
    if max(times) > clock or clock - min(times) > pd.Timedelta(hours=24):
        raise ValueError('Unusable slate capture time')
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not match:
        raise ValueError('Missing NBA board data')
    page = json.loads(match[1])['props']['pageProps']
    if (page['hasError'] or page['selectedDate'] != DAY.isoformat() or
            page['allGamesInCurrentYear']['2026'][DAY.isoformat()] != COUNT):
        raise ValueError('Incorrect NBA date or unexpected slate size')
    games, ids = {}, set()
    for module in page['gameCardFeed']['modules']:
        for card in module.get('cards', []):
            g = card.get('cardData', {})
            if not g.get('gameId'):
                continue
            tip = timestamp(g['gameTimeUtc'])
            key = (code(g['homeTeam']['teamTricode']), code(g['awayTeam']['teamTricode']), tip)
            gid = g['gameId']
            if ((g['gameStatus'], g['seasonType'], g['seasonYear']) != (1, 'Regular Season', '2026-27')
                    or g['isNeutral'] is not False or not clock < tip or tip.tz_convert(ET).date() != DAY
                    or key in games or gid in ids or not gid.startswith('002')):
                raise ValueError(f'Unconfirmed NBA game: {gid}')
            games[key] = gid
            ids.add(gid)
    url = f'{ESPN}?dates={DAY:%Y%m%d}'
    fixtures, results = parse_espn(payload, times[0], url)
    events = {e['id']: e for e in payload['events']}
    if results or len(fixtures) != len(events) or len(games) != len(fixtures) or len(fixtures) != COUNT:
        raise ValueError('Incomplete or non-pregame slate')
    found = []
    for f in fixtures:
        e = events[f['event_id']]
        g = e['competitions'][0]
        tip = timestamp(f['start_utc'])
        key = (f['home'], f['away'], tip)
        if (key not in games or g.get('neutralSite') is not False
                or (e['season']['year'], e['season']['type']) != (2027, 2)):
            raise ValueError(f'Source identity/venue disagreement: {f["event_id"]}')
        found.append(dict(event_id=f['event_id'], nba_id=games.pop(key), home=f['home'],
                          away=f['away'], tip=tip.isoformat()))
    return sorted(found, key=lambda x: (x['tip'], x['event_id']))


def semifinals(directory, clock):
    stem = SEMIFINAL_DAY.strftime('%Y%m%d')
    src, nba = directory / f'{stem}.json', directory / f'official-{stem}.html'
    capture = timestamp(src.with_suffix('.captured-at').read_text(encoding='utf8').strip())
    nba_capture = timestamp(nba.with_suffix('.captured-at').read_text(encoding='utf8').strip())
    _, rows = official(nba, SEMIFINAL_DAY)
    espn = dated_finals(json.loads(src.read_text(encoding='utf8')), SEMIFINAL_DAY, 2, capture, clock)
    if (len(rows) != 2 or {r[0] for r in rows} != set(OFFICIAL_IDS.values()) or nba_capture > clock):
        raise ValueError('Both NBA semifinals must be explicitly verified')
    for gid, h, a, hs, vs, tip, end, neutral in rows:
        row = espn.get((SEMIFINAL_DAY, h, a), {})
        if (OFFICIAL_IDS.get(row.get('source_event_id')) != gid or tip != row['tarih_utc']
                or (hs, vs, neutral) != (row['ev_skor'], row['dep_skor'], row['tarafsiz_saha'])
                or neutral is not False or not tip < end <= min(capture, nba_capture)):
            raise ValueError(f'Inconsistent semifinal {gid}')
    return list(espn.values()), [dict(sha256=digest(p), captured_at=t.isoformat()) for p,t in
                                 ((src,capture),(nba,nba_capture))]


def paired_predictions(fixtures, base, enriched):
    with threadpool_limits(limits=1):
        for tip, group in groupby(fixtures, key=lambda f: f['tip']):
            games = list(group)
            pairs = [(f['home'], f['away']) for f in games]
            old = tahmin_et('NBA', pairs, tip, veri=base)
            new = tahmin_et('NBA', pairs, tip, veri=enriched)
            for game, reference, candidate in zip(games, old, new, strict=True):
                if reference['model'] != candidate['model']:
                    raise ValueError('Model selection changed between arms')
                for estimate in (reference, candidate):
                    if ((estimate['ev'], estimate['dep'], timestamp(estimate['tarih_utc'])) !=
                            (game['home'], game['away'], timestamp(tip)) or
                            not all(isfinite(estimate[k]) for k in STATS) or
                            not 0 < estimate['ev_kazanir'] < 1):
                        raise ValueError('Invalid model estimate')
                yield dict(**game, model=reference['model'],
                           baseline={k: reference[k] for k in STATS},
                           candidate={k: candidate[k] for k in STATS})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    parser.add_argument('--archive', default=Path('data/maclar.parquet'), type=Path)
    args = parser.parse_args()
    now = pd.Timestamp.now(tz='UTC')
    stem = DAY.strftime('%Y%m%d')
    espn, nba = args.captures / f'{stem}.json', args.captures / f'official-{stem}.html'
    et, nt = [timestamp(p.with_suffix('.captured-at').read_text(encoding='utf8').strip())
              for p in (espn, nba)]
    fixtures = confirm(json.loads(espn.read_text(encoding='utf8')), nba.read_text(encoding='utf8'), et, nt, now)
    audit, archive, missing = reconcile(args.captures, args.archive, now)
    semis, sources = semifinals(args.captures, now)
    recent = pd.concat([missing, pd.DataFrame(semis)], ignore_index=True)
    if (len(recent) != 339 or recent.mac_id.duplicated().any() or recent.source_event_id.duplicated().any()
            or recent.tarih_utc.max() >= min(timestamp(f['tip']).floor('D') for f in fixtures)
            or recent.tarih_utc.max() >= now):
        raise ValueError('Unexpected or too recent history')
    with TemporaryDirectory() as temp:
        path = Path(temp) / 'compare.parquet'
        merge(archive, recent.drop(columns='source_event_id')).to_parquet(path, index=False)
        predictions = list(paired_predictions(fixtures, args.archive, path))
        candidate_sha = digest(path)
    recorded = pd.Timestamp.now(tz='UTC')
    if not now <= recorded < min(timestamp(f['tip']) for f in fixtures):
        raise ValueError('Cannot record after tip')
    report = dict(research_only=True, clock_started=now.isoformat(), recorded_at=recorded.isoformat(),
                  history=audit, added_finals=len(recent), candidate_history_sha256=candidate_sha,
                  semifinal_sources=sources, fixtures=[
                      dict(url=url, sha256=digest(p), captured_at=t.isoformat())
                      for p,t,url in ((espn,et,f'{ESPN}?dates={stem}'),
                                      (nba,nt,f'https://www.nba.com/games?date={DAY}'))],
                  games=predictions)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
