"""Read-only NBA research on dated ESPN captures and official NBA calendar pages."""
import argparse
from collections import Counter
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import re
import tempfile

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.ozellik import build_features
from bbtahmin.quality import timestamp
from bbtahmin.runtime_history import merge
from bbtahmin.tahmin import parametreler, tahmin_et
from bbtahmin.veri.nba_schedule import ARCHIVE_CODES, ESPN, ESPN_CODES, parse_espn

BEGIN = date(2026, 10, 20)
END = date(2026, 12, 7)
ET = 'America/New_York'
SAMPLES = (BEGIN, date(2026, 11, 7), date(2026, 12, 6), END)
SEMIS = {
    '401937079': ('ATL', 'BOS', '2026-12-09T00:00Z'),
    '401937080': ('MEM', 'SAS', '2026-12-09T02:30Z'),
}
STATS = ('ev_kazanir', 'ev_skor', 'dep_skor', 'fark', 'toplam')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code(value):
    result = ESPN_CODES.get(value, value)
    if result not in ARCHIVE_CODES:
        raise ValueError(f'Unknown team code: {value}')
    return result


def official(path, day):
    data = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', path.read_text(encoding='utf8'), re.S)
    if not data:
        raise ValueError(f'No official scoreboard data for {day}')
    page = json.loads(data[1])['props']['pageProps']
    if page['hasError'] or page['selectedDate'] != day.isoformat():
        raise ValueError(f'Wrong NBA date page for {day}')
    rows = []
    for module in page['gameCardFeed']['modules']:
        for card in module.get('cards', []):
            game = card.get('cardData', {})
            if not game.get('gameId'):
                continue
            if (game['gameStatus'], game['seasonType'], game['seasonYear']) != (3, 'Regular Season', '2026-27'):
                raise ValueError(f'NBA card is not a confirmed regular-season final for {day}')
            home, away = game['homeTeam'], game['awayTeam']
            rows.append((game['gameId'], code(home['teamTricode']), code(away['teamTricode']),
                         home['score'], away['score'], timestamp(game['gameTimeUtc']),
                         timestamp(game['actualEndTimeUTC']), game['isNeutral']))
    return page['allGamesInCurrentYear']['2026'], rows


def dated_finals(payload, day, expected, captured, clock):
    if not timestamp(captured) <= clock:
        raise ValueError('Capture after research clock')
    url = f'{ESPN}?dates={day:%Y%m%d}'
    fixtures, finals = parse_espn(payload, captured, url)
    events = {row['id']: row for row in payload['events']}
    if fixtures or len(finals) != len(events) or len(finals) != expected:
        raise ValueError(f'Incomplete finals for {day}: expected {expected}, got {len(finals)}')
    result = {}
    for final in finals:
        event_id = final['event_id']
        event = events[event_id]
        game = event['competitions'][0]
        tip = timestamp(final['start_utc'])
        neutral = game.get('neutralSite')
        cup_final = any(note.get('headline') == 'NBA Cup Championship' for note in game.get('notes', []))
        if ((event['season']['year'], event['season']['type']) != (2027, 2)
                or tip.tz_convert(ET).date() != day or not isinstance(neutral, bool) or cup_final
                or not tip < timestamp(captured)):
            raise ValueError(f'Incorrect date, season, venue, or capture for {event_id}')
        hs, vs = final['home_score'], final['away_score']
        if min(hs, vs) <= 0 or hs == vs:
            raise ValueError(f'Invalid final score for {event_id}')
        h, v = final['home'], final['away']
        if (day, h, v) in result:
            raise ValueError(f'Duplicate NBA teams on {day}')
        result[(day, h, v)] = dict(mac_id=f'NBA_{day:%Y%m%d}0{h}', lig='NBA', sezon='2026-27',
                                    tarih_utc=tip, ev=h, dep=v, ev_skor=hs, dep_skor=vs,
                                    tarafsiz_saha=neutral, uzatma=game['status']['period'] > 4,
                                    asama='normal', kaynak=url, source_event_id=event_id)
    return result


def reconcile(directory, base, clock):
    samples = {day: official(directory / f'official-{day:%Y%m%d}.html', day) for day in SAMPLES}
    archive = pd.read_parquet(base)
    matches, seen, receipts = {}, set(), []
    calendar = samples[BEGIN][0]
    for i in range((END - BEGIN).days + 1):
        day = BEGIN + timedelta(days=i)
        stem = day.strftime('%Y%m%d')
        source = directory / (stem + '.json')
        captured = (directory / (stem + '.captured-at')).read_text(encoding='utf8').strip()
        day_key = day.isoformat()
        count = calendar[day_key]
        if any(sample[0][day_key] != count for sample in samples.values()):
            raise ValueError(f'Officials disagree on calendar count {day}')
        rows = dated_finals(json.loads(source.read_text(encoding='utf8')), day, count, captured, clock)
        ids = {row['source_event_id'] for row in rows.values()}
        if seen & ids:
            raise ValueError(f'Duplicate ESPN event ID across days: {day}')
        seen |= ids
        matches.update(rows)
        receipts.append(dict(date=day_key, captured_at=captured, sha256=digest(source), finals=count))
    checks = []
    for day, (cal, rows) in samples.items():
        if len(rows) != cal[day.isoformat()] or len({r[0] for r in rows}) != len(rows):
            raise ValueError(f'Official cards incomplete at {day}')
        for gid, h, v, hs, vs, tip, ended, neutral in rows:
            result = matches.get((day, h, v))
            if (not result or (hs, vs, neutral) != (result['ev_skor'], result['dep_skor'], result['tarafsiz_saha'])
                    or abs((result['tarih_utc'] - tip).total_seconds()) > 3600 or not tip < ended <= clock):
                raise ValueError(f'ESPN/NBA result disagreement: {gid}')
            checks.append(dict(nba_id=gid, espn_id=result['source_event_id'],
                               tip_delta_minutes=(result['tarih_utc'] - tip).total_seconds()/60))
    openers = {r['mac_id']: r for (day, _, _), r in matches.items() if day == BEGIN}
    frozen = archive[(archive.lig == 'NBA') & (archive.sezon == '2026-27')]
    if set(frozen.mac_id) != set(openers) or len(frozen) != len(openers):
        raise ValueError('Expected frozen source archive with only the opening day')
    for r in frozen.itertuples():
        m = openers[r.mac_id]
        if (r.ev, r.dep, r.ev_skor, r.dep_skor, r.tarafsiz_saha) != (
                m['ev'], m['dep'], m['ev_skor'], m['dep_skor'], m['tarafsiz_saha']):
            raise ValueError(f'Opening archive conflict: {r.mac_id}')
    missing = pd.DataFrame([row for row in matches.values() if row['mac_id'] not in openers])
    report = dict(base_sha256=digest(base), archives_openers=len(frozen), official_checks=checks,
                  source_receipts=receipts, missing_through_dec_6=sum(r['finals'] for r in receipts[:-1])-len(frozen),
                  missing_through_dec_7=len(missing),
                  new_by_team=dict(sorted(Counter(missing.ev.tolist() + missing.dep.tolist()).items())))
    return report, archive, missing


def fixed_holdout(archive, missing):
    cutoff = timestamp('2026-11-30T00:00Z')
    start = timestamp('2026-12-01T00:00Z')
    initial = archive[(archive.lig == 'NBA') & (archive.tarih_utc < cutoff)]
    new = missing.drop(columns='source_event_id')
    test = new[(new.tarih_utc >= start) & (new.tarih_utc < timestamp('2026-12-08T00:00Z'))].set_index('mac_id', drop=False)
    queries = test.assign(ev_skor=float('nan'), dep_skor=float('nan'))
    params, alpha = parametreler('NBA', sezon='2026-27')
    settings = dict(k=params['k'], advantage=params['home_advantage'], shrink=params['shrink'], alpha=alpha, mov=True)
    from numpy import log, log1p
    y = test.ev_skor > test.dep_skor

    def run(history):
        features = build_features(pd.concat([history, queries], ignore_index=True), **settings)
        p = features.set_index('mac_id').loc[test.index, 'elo_p']
        return dict(accuracy=float(((p >= .5) == y).mean()),
                    brier=float(((p-y)**2).mean()),
                    log_loss=float((-y.astype(int)*log(p)-(~y).astype(int)*log1p(-p)).mean()))
    return dict(games=len(test), history_tip_before=str(cutoff), test_begin=str(start),
                baseline=run(initial), recent=run(merge(initial, new[new.tarih_utc < cutoff])))


def confirmed_semis(payload, captured, clock):
    captured = timestamp(captured)
    if not captured <= clock or clock-captured > pd.Timedelta(hours=24):
        raise ValueError('Semifinal fixture capture stale or after research clock')
    fixtures, _ = parse_espn(payload, captured, f'{ESPN}?dates=20261208')
    rows = {}
    for row in fixtures:
        event_id = row['event_id']
        if event_id not in SEMIS:
            continue
        home, away, tip = SEMIS[event_id]
        event = next(e for e in payload['events'] if e['id'] == event_id)
        if (row['home'], row['away'], timestamp(row['start_utc'])) != (home, away, timestamp(tip)) or not (
                clock < timestamp(tip) and event['competitions'][0].get('neutralSite') is False):
            raise ValueError(f'Semifinal not confirmed future/home: {event_id}')
        rows[event_id] = row
    if set(rows) != SEMIS.keys():
        raise ValueError('Incomplete semifinal fixture set')
    return rows


def make_shadow(directory, base, archive, missing, clock):
    source = directory / '20261208.json'
    captured = (directory / '20261208.captured-at').read_text(encoding='utf8').strip()
    rows = confirmed_semis(json.loads(source.read_text(encoding='utf8')), captured, clock)
    alternate = merge(archive, missing.drop(columns='source_event_id'))
    result = []
    with tempfile.TemporaryDirectory() as temp, threadpool_limits(limits=1):
        candidate = Path(temp) / 'candidate.parquet'
        alternate.to_parquet(candidate, index=False)
        for event_id, f in sorted(rows.items()):
            pair = [(f['home'], f['away'])]
            tip = timestamp(f['start_utc'])
            if missing.tarih_utc.max() >= tip.floor('D'):
                raise ValueError('Fresh history falls within forecast UTC-day embargo')
            old = tahmin_et('NBA', pair, tip, veri=base)[0]
            new = tahmin_et('NBA', pair, tip, veri=candidate)[0]
            if old['model'] != new['model']:
                raise ValueError('Model selection changed; not comparable')
            result.append(dict(event_id=event_id, home=f['home'], away=f['away'], tip=str(tip),
                               model=old['model'], baseline={k: old[k] for k in STATS},
                               candidate={k: new[k] for k in STATS}))
    recorded = pd.Timestamp.now(tz='UTC')
    if not recorded >= clock or any(recorded >= timestamp(f['tip']) for f in result):
        raise ValueError('Computation finished after tip')
    return dict(research_only=True, recorded_at=recorded.isoformat(), fixture_sha256=digest(source),
                fixture_source=f'{ESPN}?dates=20261208', fixture_captured_at=captured, games=result)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture_directory', type=Path)
    ap.add_argument('--archive', type=Path, default=Path('data/maclar.parquet'))
    ap.add_argument('--shadow', action='store_true', help='Record actual pretip comparison in stdout only')
    cfg = ap.parse_args()
    clock = pd.Timestamp.now(tz='UTC')
    report, archive, missing = reconcile(cfg.capture_directory, cfg.archive, clock)
    report['holdout'] = fixed_holdout(archive, missing)
    if cfg.shadow:
        report['semifinal_shadow'] = make_shadow(cfg.capture_directory, cfg.archive, archive, missing, clock)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
