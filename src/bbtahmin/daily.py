"""One-command pregame research, immutable forecasts and separate settlement.

Only source-confirmed fixtures can enter the prospective record. Local archives
are not a live feed. A failed refresh never becomes a successful empty schedule.
"""
import contextlib
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

import pandas as pd

from .atomic import create_exclusive
from .check_delta import CheckReader, difference
from .prospective import NEUTRAL_EURO_REASON, freeze, settle, unsupported_euro_neutral, verify
from .quality import timestamp

LEAGUES = ('E', 'KBL', 'JP_B1', 'JP_B2', 'PBA_GOV', 'ABA', 'ECW', 'FEC', 'UKR', 'TR_BSL', 'ARG_LNB', 'NBA')
# Administrative limit: the model may trail the newest scheduled final by this many days.
NBA_HISTORY_LAG_DAYS = 3
OVERDUE_DAYS = 3
# Source result IDs can change between collections (row numbers, rotating URL tokens).
UNSTABLE_ID_LEAGUES = ('UKR', 'ARG_LNB')
# settle() accepts the same event this far from its frozen start.
START_TOLERANCE = pd.Timedelta(hours=6)
# These sources write 00:00 local until the tipoff is published. No timestamped
# final in either archive starts before 11:00 local.
PLACEHOLDER_ZONES = {'UKR': 'Europe/Kyiv', 'ARG_LNB': 'America/Argentina/Buenos_Aires'}
# No later refresh can settle these under the settlement rules.
UNRECOVERABLE = ('start_moved', 'no_exact_time', 'duplicate_forecast')
KNOWN_OVERDUE = Path('data/refresh/known_overdue.json')
EURO_URL = 'https://api-live.euroleague.net/v2/competitions/E/seasons/{season}/games'


def refresh(leagues, *, hours=168):
    """Refresh requested public sources independently; retain per-source errors."""
    outcomes = {}
    groups = [('E', ['E']), ('KBL', ['KBL']),
              ('Japan', [c for c in leagues if c.startswith('JP_')]), ('PBA', ['PBA_GOV']), ('ABA', ['ABA']),
              ('ECW', ['ECW']), ('FEC', ['FEC']), ('UKR', ['UKR']), ('TR_BSL', ['TR_BSL']), ('ARG_LNB', ['ARG_LNB']),
              ('NBA', ['NBA'])]
    today = pd.Timestamp.now(tz='UTC')
    year = today.year if today.month >= 7 else today.year - 1
    for source, codes in groups:
        codes = [c for c in codes if c in leagues]
        if not codes:
            continue
        print(f'Refreshing {source} schedules/results...', file=sys.stderr, flush=True)
        extra = {}
        try:
            # Collectors' progress belongs on stderr/inside the report, not JSON stdout.
            with contextlib.redirect_stdout(io.StringIO()) as log:
                if source == 'E':
                    from .veri.competitions import fetch
                    from .runtime_history import refresh_europe
                    from .euro_facts import facts
                    url = EURO_URL.format(season=f'E{year}')
                    payload = json.loads(fetch(url, refresh=True))
                    captured = pd.Timestamp.now(tz='UTC').isoformat()
                    fixtures, results = facts(payload, captured, f'E{year}', url)
                    refresh_europe(payload, captured, year=year)
                    target = Path('data/schedules/E.json')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(json.dumps(dict(fixtures=fixtures, results=results), indent=2),encoding='utf8')
                elif source == 'NBA':
                    from .veri.nba_schedule import collect
                    complete = set()
                    fixtures, results = collect(complete)
                    target = Path('data/schedules/NBA.json')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    staged = None
                    try:
                        with NamedTemporaryFile(mode='w', encoding='utf8', dir=target.parent,
                                                suffix='.part', delete=False) as stream:
                            staged = Path(stream.name)
                            json.dump(dict(fixtures=fixtures, results=results), stream, indent=2)
                        staged.replace(target)
                    finally:
                        if staged is not None:
                            staged.unlink(missing_ok=True)
                    # The snapshot above settles forecasts even when the model history fails.
                    extra['history'] = refresh_nba_history(results, complete)
                elif source == 'KBL':
                    from .veri.korea import collect_live
                    collect_live(hours=hours)
                elif source == 'Japan':
                    from .veri.japan import collect
                    collect(years=(year,), divisions=tuple(int(c[-1]) for c in codes))
                elif source == 'ABA':
                    from .veri.aba import collect
                    collect(first=year, last=year, refresh=True)
                elif source in ('UKR','TR_BSL','ARG_LNB'):
                    from importlib import import_module
                    module={'UKR':'ukraine','TR_BSL':'turkey','ARG_LNB':'argentina'}[source]
                    import_module('.veri.'+module,'bbtahmin').collect(first=year,last=year)
                    report = json.loads(Path(f'docs/kanit/competitions/{source}_collection.json').read_text(encoding='utf8'))
                    if report.get('errors'):
                        raise ValueError(f'{source} current source refresh failed; previous observations retained: {report["errors"]}')
                elif source in ('ECW', 'FEC'):
                    from .veri.competitions import collect_fiba
                    collect_fiba(source)
                else:
                    from .veri.pba_current import collect
                    collect()
            for code in codes:
                outcomes[code] = dict(status='refreshed', log=log.getvalue(), **extra)
            print(f'{source}: refreshed.', file=sys.stderr, flush=True)
        except Exception as exc:
            for code in codes:
                outcomes[code] = dict(status='failed', error=f'{type(exc).__name__}: {exc}')
            print(f'{source}: refresh failed ({type(exc).__name__}). See report.', file=sys.stderr, flush=True)
    return outcomes


def refresh_nba_history(results, complete):
    """Give the model this week's finals, then read a bounded number of missing older boards."""
    from .runtime_history import refresh_nba
    from .veri.nba_schedule import BACKFILL_CAP, WINDOW_DAYS, backfill
    window = pd.Timestamp.now(tz='America/New_York').date() - pd.Timedelta(days=WINDOW_DAYS - 1)
    report = refresh_nba(results, complete, window)
    days = report['missing_dates'][:BACKFILL_CAP]
    if days:
        older, done, error = backfill(days)
        report = refresh_nba(older, done, window)
        if error:
            raise ValueError(f'NBA result backfill stopped, later boards retained: {error}')
    return dict(games=report['games'], newest_result_utc=report['newest_result_utc'],
                boards_backfilled=len(days), missing_dates=report['missing_dates'])


def nba_history_warnings(results, refreshed=None):
    """Compare what the model can load with the finals on the schedule, whatever the refresh said."""
    warnings = []
    missing = (refreshed or {}).get('history', {}).get('missing_dates')
    if missing:
        warnings.append(f'{len(missing)} NBA dates are still missing from the model history '
                        f'({missing[-1]} to {missing[0]}); the next refresh continues')
    if results:
        from .runtime_history import load
        try:
            games = load()
            known = games.loc[games.lig == 'NBA', 'tarih_utc'].max()
        except Exception as exc:
            return warnings + [f'NBA model history could not be checked: {type(exc).__name__}: {exc}']
        final = max(timestamp(r['start_utc']) for r in results)
        if pd.isna(known) or final - known > pd.Timedelta(days=NBA_HISTORY_LAG_DAYS):
            warnings.append(f'NBA model history is stale: newest result {known}, newest scheduled final {final}')
    return warnings


def source_facts(code):
    """Read fixture capture times and finals without claiming archive freshness."""
    if code in ('E', 'NBA'):
        path = Path(f'data/schedules/{code}.json')
        if not path.exists():
            league = 'EuroLeague' if code == 'E' else code
            raise ValueError(f'No {league} schedule snapshot; run with --guncelle')
        payload = json.loads(path.read_text(encoding='utf8'))
        return payload['fixtures'], payload['results']
    root = Path('data/competitions' if code in ('ABA', 'ECW', 'FEC', 'UKR', 'TR_BSL', 'ARG_LNB') else 'data/asia')
    fixtures_path = root / f'{code}_fixtures.parquet'
    archive_path = root / f'{code}.parquet'
    if not archive_path.exists() or not fixtures_path.exists():
        raise ValueError(f'No fixture/archive snapshot for {code}; run with --guncelle')
    catalog_path = root / f'{code}_teams.json'
    catalog = json.loads(catalog_path.read_text(encoding='utf8')) if catalog_path.exists() else {}
    def convert(row, final=False):
        result = dict(event_id=row['mac_id'], league=code, home=row['ev'], away=row['dep'],
                      start_utc=timestamp(row['tarih_utc']).isoformat(),
                      captured_at=timestamp(row['captured_at_utc']).isoformat(),
                      source_url=row['source_url'],
                      home_name=row.get('home_name') or catalog.get(row['ev'], {}).get('name', row['ev']),
                      away_name=row.get('away_name') or catalog.get(row['dep'], {}).get('name', row['dep']),
                      status='final' if final else row['status'])
        if final:
            result.update(home_score=int(row['ev_skor']), away_score=int(row['dep_skor']))
        elif result['status'] == 'scheduled' and placeholder_start(code, result['start_utc']):
            result['status'] = 'time_unconfirmed'
        return result
    # PBA's current publisher has day-only historical clocks. Never settle an
    # exact-time prospective fixture using a guessed midnight result timestamp.
    archive = pd.read_parquet(archive_path)
    finals = [convert(r, True) for r in archive.to_dict('records')
              if r.get('date_precision') == 'timestamp' and
              isinstance(r.get('source_url'), str) and pd.notna(r.get('captured_at_utc'))]
    if code == 'TR_BSL':
        from .veri.turkey import FINAL_KEYS, read_finals
        exact = read_finals()
        for historical in finals:
            other = exact.get(historical['event_id'])
            if other is not None and any(other[k] != historical[k] for k in FINAL_KEYS):
                raise ValueError('Conflicting BSL archive and settlement result')
        finals = [r for r in finals if r['event_id'] not in exact] + list(exact.values())
    fixtures = [convert(r) for r in pd.read_parquet(fixtures_path).to_dict('records')
                if isinstance(r.get('source_url'), str) and pd.notna(r.get('captured_at_utc'))]
    if not fixtures:
        raise ValueError(f'No timestamped fixture provenance for {code}; refresh first')
    return fixtures, finals


def stored_nba_results():
    """Finals kept in the NBA overlay, for games that left the schedule window."""
    path = Path('data/recent/NBA.parquet')
    if not path.exists():
        return []
    return [dict(event_id=str(r['source_event_id']), league='NBA', home=r['ev'], away=r['dep'],
                 start_utc=timestamp(r['tarih_utc']).isoformat(),
                 captured_at=timestamp(r['captured_at_utc']).isoformat(), source_url=r['kaynak'],
                 status='final', home_score=int(r['ev_skor']), away_score=int(r['dep_skor']))
            for r in pd.read_parquet(path).to_dict('records')]


def placeholder_start(league, start):
    zone = PLACEHOLDER_ZONES.get(league)
    if zone is None:
        return False
    local = timestamp(start).tz_convert(zone)
    return (local.hour, local.minute) == (0, 0)


def same_game(a, b):
    """Ordered teams in one league, with starts inside the settlement tolerance."""
    return (all(a[k] == b[k] for k in ('league', 'home', 'away'))
            and abs(timestamp(a['start_utc']) - timestamp(b['start_utc'])) <= START_TOLERANCE)


def older_results(known, results):
    """Stored finals for frozen fixtures whose ID is missing from the current results."""
    found = {r['event_id'] for r in results}
    frozen = [item['fixture'] for _, _, item in known.values()]
    missing = [f for f in frozen if f['event_id'] not in found]
    extra = []
    if any(f['league'] == 'NBA' for f in missing):
        wanted = {f['event_id'] for f in missing if f['league'] == 'NBA'}
        extra += [r for r in stored_nba_results() if r['event_id'] in wanted]
    for f in missing:
        if f['league'] not in UNSTABLE_ID_LEAGUES:
            continue
        same = [r for r in results if same_game(r, f)]
        # One result and one frozen fixture, or the link is ambiguous.
        if len(same) == 1 and sum(same_game(other, same[0]) for other in frozen) == 1:
            extra.append(dict(same[0], event_id=f['event_id']))
    return extra


def recorded_finals(root):
    """Earliest final of each frozen game in the append-only checks."""
    finals = {}
    reader = CheckReader()
    for path in sorted(root.glob('check_*.json')):
        for batch in reader.read(path)['settlements']:
            for game in batch['games']:
                if game['status'] != 'final':
                    continue
                key = (batch['forecast_sha256'], game['event_id'])
                if key not in finals or timestamp(game['captured_at']) < timestamp(finals[key]['captured_at']):
                    finals[key] = game
    return finals


def overdue_reason(fixture, results):
    """Name why a started game is still pending."""
    start = timestamp(fixture['start_utc'])
    pair = [r for r in results if all(r[k] == fixture[k] for k in ('league', 'home', 'away'))]
    if any(r['event_id'] == fixture['event_id'] for r in pair):
        moved = any(abs(timestamp(r['start_utc']) - start) > START_TOLERANCE
                    for r in pair if r['event_id'] == fixture['event_id'])
        return 'start_moved' if moved else 'settlement_rejected'
    if fixture['league'] in UNSTABLE_ID_LEAGUES and any(same_game(r, fixture) for r in pair):
        return 'ambiguous_identity'
    if any(START_TOLERANCE < abs(timestamp(r['start_utc']) - start) <= pd.Timedelta(days=5) for r in pair):
        return 'start_moved'
    # The PBA publisher gives past games a date only, never a tipoff time.
    path = Path('data/asia/PBA_GOV.parquet')
    if fixture['league'] == 'PBA_GOV' and path.exists():
        games = pd.read_parquet(path)
        games = games[(games.ev == fixture['home']) & (games.dep == fixture['away'])
                      & (games.date_precision == 'day')]
        if any(abs(timestamp(t) - start) <= pd.Timedelta(days=1) for t in games.tarih_utc):
            return 'no_exact_time'
    return 'no_result'


def overdue_games(known, settled, results, clock, leagues):
    acknowledged = {}
    if KNOWN_OVERDUE.exists():
        acknowledged = {(r['league'], r['event_id']): r['reason']
                        for r in json.loads(KNOWN_OVERDUE.read_text(encoding='utf8'))}
    rows = []
    for key, (_, _, item) in sorted(known.items()):
        f = item['fixture']
        if (f['league'] not in leagues or key in settled or
                clock - timestamp(f['start_utc']) <= pd.Timedelta(days=OVERDUE_DAYS)):
            continue
        reason = overdue_reason(f, results)
        # The same game, frozen again under a later source ID, already counts.
        if reason == 'ambiguous_identity' and any(
                other != key and other in settled and same_game(known[other][2]['fixture'], f) for other in known):
            reason = 'duplicate_forecast'
        rows.append(dict(league=f['league'], event_id=f['event_id'], start_utc=f['start_utc'], reason=reason,
                         known=reason in UNRECOVERABLE or key in acknowledged))
    return rows


def record_path(root, fixture):
    identity = f"{fixture['league']}:{fixture['event_id']}"
    return root / 'forecasts' / (hashlib.sha256(identity.encode()).hexdigest() + '.json')


def run(leagues=LEAGUES, output='rapor/daily', update=False, hours=48, threshold=.65, now=None, *, skip_sources=()):
    if not leagues or any(c not in LEAGUES for c in leagues):
        raise ValueError('Unsupported daily schedule league')
    if not 1 <= hours <= 168 or not .5 <= threshold <= 1:
        raise ValueError('Hours must be 1..168 and probability threshold 0.5..1')
    if now is not None and update:
        raise ValueError('Historical clock cannot refresh current providers')
    root = Path(output)
    root.mkdir(parents=True, exist_ok=True)
    refresh_leagues = [code for code in leagues if code not in skip_sources] if skip_sources else leagues
    refreshed = refresh(refresh_leagues, hours=hours) if update else {}
    clock = timestamp(now or pd.Timestamp.now(tz='UTC'))
    report = dict(spec='daily-research-v1', checked_at_utc=clock.isoformat(), sources=refreshed,
                  probability_threshold=threshold, upcoming=[], skipped=[], settlements=[])
    all_results = []
    seen = set()
    # Reuse the project's original prospective records as well as this local
    # ledger. The earliest known forecast wins, even after models/data change.
    records, known = {}, {}
    paths = sorted(set((root / 'forecasts').glob('*.json')) |
                   set(Path('data/argentina_ledger/forecasts').glob('*.json')) |
                   set(Path('docs/kanit/prospective').glob('*.json')))
    for path in paths:
        try:
            candidate = json.loads(path.read_text(encoding='utf8'))
            if not isinstance(candidate, dict) or candidate.get('spec') != 'prospective-v1':
                continue
            record = verify(candidate)
            if timestamp(record['recorded_at_utc']) > clock:
                report['skipped'].append(dict(record=str(path),reason='Forecast was recorded after requested clock'))
                continue
            records[str(path)] = record
            for item in record['forecasts']:
                f = item['fixture']; key = (f['league'], f['event_id'])
                old = known.get(key)
                if old is None or timestamp(record['recorded_at_utc']) < timestamp(old[1]['recorded_at_utc']):
                    known[key] = (path, record, item)
        except Exception as exc:
            # A damaged existing ledger must not silently permit replacement.
            raise ValueError(f'Invalid existing forecast record {path}: {exc}') from exc
    from .tahmin import tahmin_et
    from threadpoolctl import threadpool_limits
    for code in dict.fromkeys(leagues):
        source_skipped = code in skip_sources
        source_failed = refreshed.get(code, {}).get('status') == 'failed'
        try:
            fixtures, results = source_facts(code)
            all_results.extend(results)
            if code == 'NBA':
                for reason in nba_history_warnings(results, refreshed.get(code)):
                    report.setdefault('warnings', []).append(dict(league=code, reason=reason))
        except Exception as exc:
            report['skipped'].append(dict(league=code, reason=str(exc)))
            continue
        for f in sorted(fixtures, key=lambda f: (f['start_utc'], f['event_id'])):
            if not clock < timestamp(f['start_utc']) <= clock + pd.Timedelta(hours=hours):
                continue
            entry = dict(fixture=f)
            neutral_gate = unsupported_euro_neutral(f)
            if neutral_gate:
                entry['selection_blocker'] = NEUTRAL_EURO_REASON
            try:
                key = (code, f['event_id'])
                if key in seen:
                    raise ValueError('Duplicate fixture in schedule')
                seen.add(key)
                if code == 'NBA' and f.get('neutral_site') is True:
                    # The ordinary NBA prediction entry point applies home
                    # advantage. Do not present or freeze it for a neutral site.
                    raise ValueError('Neutral NBA venue; ordinary home-court forecast not recorded')
                path = record_path(root, f)
                if key in known:
                    path, record, item = known[key]
                    old = item['fixture']
                    if (any(old[k] != f[k] for k in ('event_id', 'league', 'home', 'away')) or
                            timestamp(old['start_utc']) != timestamp(f['start_utc'])):
                        raise ValueError('Fixture changed; original forecast retained, manual review required')
                    p = item['prediction']
                    entry['record_status'] = 'existing_immutable'
                else:
                    if neutral_gate:
                        raise ValueError(NEUTRAL_EURO_REASON)
                    if source_skipped:
                        raise ValueError('Refresh skipped; no new forecast from this source')
                    if source_failed:
                        raise ValueError('Refresh failed; no new forecast from this source')
                    captured = timestamp(f['captured_at'])
                    if not captured <= clock or clock - captured > pd.Timedelta(hours=24):
                        raise ValueError('Fixture capture is stale or in the future; refresh first')
                    if f['status'] == 'time_unconfirmed':
                        raise ValueError('Placeholder start (00:00 local); forecast waits for a published tipoff')
                    if f['status'] != 'scheduled':
                        raise ValueError('Fixture is not confirmed scheduled')
                    with threadpool_limits(limits=1):
                        p = tahmin_et(code, [(f['home'], f['away'])], f['start_utc'])[0]
                    # Use the actual post-computation clock in production: a slow
                    # model must not backdate a forecast past the real tipoff.
                    recorded = clock if now is not None else pd.Timestamp.now(tz='UTC')
                    record = freeze([p], [f], path, now=recorded)
                    records[str(path)] = record
                    known[key] = (path, record, record['forecasts'][0])
                    entry['record_status'] = 'new_immutable'
                entry.update(prediction=p, record=str(path),
                             threshold_passed=max(p['ev_kazanir'], 1-p['ev_kazanir']) >= threshold,
                             source_confirmation_fresh=bool(timestamp(f['captured_at']) <= clock and
                                 clock-timestamp(f['captured_at']) <= pd.Timedelta(hours=24) and
                                 not source_skipped and not source_failed),
                             selected=bool(not neutral_gate and p.get('selection_eligible', False) and
                                           timestamp(f['captured_at']) <= clock and
                                           clock-timestamp(f['captured_at']) <= pd.Timedelta(hours=24) and
                                           not source_skipped and not source_failed and
                                           max(p['ev_kazanir'], 1-p['ev_kazanir']) >= threshold))
                report['upcoming'].append(entry)
            except Exception as exc:
                report['skipped'].append(dict(league=code, event_id=f['event_id'], reason=str(exc)))
    extra = older_results(known, all_results)
    matched = {r['event_id'] for r in extra}
    earlier = recorded_finals(root)
    settled = set()
    for path, record in sorted(records.items()):
        try:
            if not any(item['fixture']['league'] in leagues for item in record['forecasts']):
                continue
            ids = {item['fixture']['event_id'] for item in record['forecasts']}
            usable = all_results + [r for r in extra if r['event_id'] in ids & matched]
            check = settle(record, usable, now=clock if now is not None else pd.Timestamp.now(tz='UTC'))
            # Count each fixture once, using its earliest frozen forecast.
            fixtures_by_id = {item['fixture']['event_id']: item['fixture'] for item in record['forecasts']}
            retained = []
            for game in check['games']:
                f = fixtures_by_id[game['event_id']]
                key = (f['league'], f['event_id'])
                if f['league'] in leagues and str(known[key][0]) == path:
                    # A result that left the source window stays settled, as first recorded.
                    old = earlier.get((check['forecast_sha256'], game['event_id']))
                    if game['status'] == 'pending' and old is not None and timestamp(old['captured_at']) <= clock:
                        game = old
                    if game['status'] == 'final':
                        settled.add(key)
                    retained.append(game)
            check['games'] = retained
            if not check['games']:
                continue
            # Batch metrics are recomputed below from the retained game rows.
            for key in ('settled_games','pending_games','winner_accuracy','mean_total_absolute_error','mean_score_mae'):
                check.pop(key)
            report['settlements'].append(dict(record=str(path), **check))
        except Exception as exc:
            report['skipped'].append(dict(record=str(path), reason=str(exc)))
    # A record that failed to settle now may still have been settled by an earlier check.
    for key, (_, record, item) in known.items():
        if (record['payload_sha256'], item['fixture']['event_id']) in earlier:
            settled.add(key)
    report['overdue'] = overdue_games(known, settled, all_results, clock, leagues)
    games = [g for check in report['settlements'] for g in check['games']]
    finals = [g for g in games if g['status'] == 'final']
    report['performance'] = dict(settled_games=len(finals), pending_games=len(games)-len(finals),
        winner_accuracy=sum(g['winner_correct'] for g in finals)/len(finals) if finals else None,
        mean_score_mae=sum(g['score_mae'] for g in finals)/len(finals) if finals else None,
        mean_total_absolute_error=sum(g['total_absolute_error'] for g in finals)/len(finals) if finals else None,
        mean_margin_absolute_error=sum(g['margin_absolute_error'] for g in finals)/len(finals) if finals else None)
    report['note'] = ('Model probabilities are not measured accuracy. Rejected/low-probability forecasts remain visible. '
                      'Only source-confirmed timestamped finals settle. No live predictor. Small batches do not establish general accuracy.')
    stamp = pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    write_check(root, stamp, report)
    (root / 'latest.md').write_text(markdown(report), encoding='utf8')
    return report


def write_check(root, stamp, report):
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    # Most of a check repeats the one before it; store only the difference when that is much smaller.
    payload = difference(max(root.glob('check_*.json'), default=None), report) or payload
    path = root / f'check_{stamp}.json'
    try:
        create_exclusive(path, payload)
    except FileExistsError:
        # Distinct runs can share a timestamp on hosts with a coarse clock.
        create_exclusive(root / f'check_{stamp}_{uuid4().hex}.json', payload)


def overdue_summary(rows):
    counts = Counter((r['league'], r['reason'], r['known']) for r in rows)
    return [dict(league=league, reason=reason, known=known, count=count)
            for (league, reason, known), count in sorted(counts.items())]


def markdown(report):
    def cell(value):
        return str(value).replace('|', '/').replace('\n', ' ')
    lines = ['# Daily basketball research', '', f"Checked: {report['checked_at_utc']}", '',
             '| Tipoff (Istanbul) | League | Fixture | Score forecast | Home win | Data gate / probability filter |',
             '|---|---|---|---|---|---|']
    for entry in report['upcoming']:
        f, p = entry['fixture'], entry['prediction']
        when = timestamp(f['start_utc']).tz_convert('Europe/Istanbul').strftime('%d %b %H:%M')
        lines.append(f"| {when} | {f['league']} | {cell(f['home_name'])} – {cell(f['away_name'])} | "
                     f"{p['ev_skor']:.1f}–{p['dep_skor']:.1f} | {p['ev_kazanir']:.1%} | "
                     f"{'passed' if entry['selected'] else 'not selected'} |")
    if report.get('warnings'):
        lines += [''] + [f"Warning ({w['league']}): {cell(w['reason'])}" for w in report['warnings']]
    perf = report['performance']
    rate = f"{perf['winner_accuracy']:.1%}" if perf['winner_accuracy'] is not None else 'not available'
    lines += ['', f"Settled: {perf['settled_games']}; pending: {perf['pending_games']}; winner accuracy: {rate}.", '',
              '| Fixture ID | Status | Final | Winner correct | Team MAE | Total error | Margin error | Total / margin in 80% |',
              '|---|---|---|---|---|---|---|---|']
    for check in report['settlements']:
        for g in check['games']:
            if g['status'] == 'final':
                lines.append(f"| {cell(g['event_id'])} | final | {g['actual_home']}–{g['actual_away']} | "
                             f"{g['winner_correct']} | {g['score_mae']:.2f} | {g['total_absolute_error']:.2f} | "
                             f"{g['margin_absolute_error']:.2f} | {g['total_in_80']} / {g['margin_in_80']} |")
            else:
                lines.append(f"| {cell(g['event_id'])} | pending | — | — | — | — | — | — |")
    if report.get('overdue'):
        lines += ['', f'## Pending more than {OVERDUE_DAYS} days', '', '| League | Reason | Games |', '|---|---|---|']
        lines += [f"| {r['league']} | {r['reason']} | {r['count']} |" for r in overdue_summary(report['overdue'])]
    if report['skipped']:
        lines += ['', '## Unresolved inputs', '']
        lines += [f"- {cell(item.get('event_id', item.get('league', item.get('record', ''))))}: {cell(item['reason'])}"
                  for item in report['skipped']]
    for code, outcome in report['sources'].items():
        if outcome['status'] == 'failed':
            lines += ['', f"Source refresh failed ({code}): {cell(outcome['error'])}"]
    return '\n'.join(lines + ['', report['note'], ''])

