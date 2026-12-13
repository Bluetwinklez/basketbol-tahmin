"""Validate each historical NBA score and identity from two dated public boards."""

import argparse
from datetime import timedelta
import json
import re
from pathlib import Path

import pandas as pd

from scripts.audit_nba_freshness import BEGIN, END, code, dated_finals, digest, official


def verify_missing_end(directory, row, clock):
    gid, home, away, hs, vs, tip, ended, neutral = row
    sentinel = pd.Timestamp('0001-01-01T00:00:00Z')
    if ended != sentinel or not tip + pd.Timedelta(days=1) < clock:
        raise ValueError(f'Invalid historical NBA end time: {gid}')
    path = directory / f'{gid}.html'
    raw = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', path.read_text(encoding='utf8'), re.S)
    if raw is None:
        raise ValueError(f'Missing official detail for historical NBA final: {gid}')
    page = json.loads(raw[1])['props']['pageProps']
    g = page['game']
    h, a = g['homeTeam'], g['awayTeam']
    if (g['gameId'], g['gameStatus'], code(h['teamTricode']), code(a['teamTricode']),
            h['score'], a['score'], pd.Timestamp(g['gameTimeUTC']), g['isNeutral']) != (
            gid, 3, home, away, hs, vs, tip, neutral):
        raise ValueError(f'Official detail does not validate final status: {gid}')
    return dict(detail_sha256=digest(path), detail_status='final',
                reason='league calendar end time unavailable; do not infer exact end time')


def compare(day, official_rows, media, clock, detail_directory=None):
    """One-to-one ordered team, local date, score, court and time reconciliation."""
    if len(official_rows) != len(media) or len({r[0] for r in official_rows}) != len(official_rows):
        raise ValueError(f'Incomplete or duplicate official cards: {day}')
    log = []
    seen = set()
    for gid, home, away, hs, vs, tip, ended, neutral in official_rows:
        key = (day, home, away)
        if key in seen:
            raise ValueError(f'Duplicate ordered team pair: {gid}')
        seen.add(key)
        row = media.get(key)
        if (not row or type(hs) is not int or type(vs) is not int or type(neutral) is not bool
                or (hs, vs, neutral) != (row['ev_skor'], row['dep_skor'], row['tarafsiz_saha'])):
            raise ValueError(f'Score, court or identity mismatch: {gid}')
        timing = {}
        if not tip < ended <= clock:
            if detail_directory is None:
                raise ValueError(f'Invalid NBA end time: {gid}')
            timing = verify_missing_end(detail_directory, (gid, home, away, hs, vs, tip, ended, neutral), clock)
        offset = (row['tarih_utc'] - tip).total_seconds() / 60
        if abs(offset) > 60:
            raise ValueError(f'NBA tip discrepancy exceeds 60 minutes: {gid}')
        log.append(dict(nba_id=gid, espn_id=row['source_event_id'], tip_delta_minutes=offset, **timing))
    return log


def audit(directory, reference, clock):
    # Use the frozen report only for the expected calendar/counts, not outcomes.
    dates = [BEGIN + timedelta(days=i) for i in range((END-BEGIN).days+1)]
    frozen = {r['date']: r['finals'] for r in reference['source_receipts']}
    if set(frozen) != {d.isoformat() for d in dates}:
        raise ValueError('The frozen report is not the complete target date range')
    rows, daily = [], []
    for day in dates:
        key = day.isoformat()
        page = directory / 'official' / (key+'.html')
        json_board = directory / 'espn' / (key+'.json')
        calendar, official_rows = official(page, day)
        expected = frozen[key]
        if calendar[key] != expected:
            raise ValueError(f'Updated official calendar count conflicts with frozen count: {day}')
        captured = {name: pd.Timestamp((directory / name / (key+'.at')).read_text(encoding='utf8').strip())
                    for name in ('official', 'espn')}
        if any(t.tzinfo is None or t > clock for t in captured.values()):
            raise ValueError(f'Invalid capture timestamp: {day}')
        media = dated_finals(json.loads(json_board.read_text(encoding='utf8')), day, expected, captured['espn'], clock)
        matches = compare(day, official_rows, media, min(captured.values()), directory / 'detail')
        daily.append(dict(date=key, matches=len(matches), nba_sha256=digest(page),
                          espn_sha256=digest(json_board),
                          captured={k: stamp.isoformat() for k,stamp in captured.items()}))
        rows.extend(dict(date=key, **r) for r in matches)
    for provider in ('nba_id', 'espn_id'):
        if len({r[provider] for r in rows}) != len(rows):
            raise ValueError(f'Duplicate {provider} across dated boards')
    return dict(
        scope='NBA historical data reconciliation only', first=BEGIN.isoformat(), last=END.isoformat(),
        days=len(daily), games=len(rows), opening_matches=daily[0]['matches'],
        outside_existing_opening_archive=len(rows)-daily[0]['matches'],
        counts_and_scores_agree=True,
        unavailable_exact_end=[r for r in rows if 'detail_sha256' in r], tip_disagreements=[r for r in rows if r['tip_delta_minutes']],
        days_without_games=[r['date'] for r in daily if not r['matches']],
        official_url_template='https://www.nba.com/games?date={YYYY-MM-DD}',
        daily=daily,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--frozen', type=Path,
                        default=Path('docs/kanit/improvement/nba-input-freshness/20261208T075436Z.json'))
    args = parser.parse_args()
    report = audit(args.directory, json.loads(args.frozen.read_text(encoding='utf8')), pd.Timestamp.now(tz='UTC'))
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
