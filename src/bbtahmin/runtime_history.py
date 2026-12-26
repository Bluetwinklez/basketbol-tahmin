"""Fresh official results overlay; frozen historical benchmark archives stay intact."""
import hashlib,json
from pathlib import Path
import pandas as pd

PATH=Path('data/recent/E.parquet')
NBA_PATH=Path('data/recent/NBA.parquet')
# ESPN season types that count in the archive: regular season, playoffs, play-in.
NBA_COUNTING=frozenset((2,3,5))


def merge(base,extra):
    all_games=pd.concat([base,extra],ignore_index=True)
    for _,part in all_games[all_games.mac_id.duplicated(False)].groupby('mac_id'):
        if len(part[['lig','sezon','tarih_utc','ev','dep','ev_skor','dep_skor']].drop_duplicates())!=1:
            raise ValueError('Fresh official result conflicts with frozen archive; explicit review required')
    return all_games.drop_duplicates('mac_id').sort_values(['tarih_utc','mac_id']).reset_index(drop=True)


def _capture_or_missing(value):
    from .quality import timestamp
    try:
        return timestamp(value)
    except (ValueError, TypeError, OverflowError):
        return pd.NaT


def load(path='data/maclar.parquet', *, as_of=None):
    """Read an optional point-in-time view of the timestamped runtime overlay."""
    from .quality import timestamp
    cutoff = None if as_of is None else timestamp(as_of)
    g = pd.read_parquet(path)
    if str(path) != 'data/maclar.parquet':
        return g
    for source in (PATH, NBA_PATH):
        if not source.exists():
            continue
        overlay = pd.read_parquet(source)
        if cutoff is not None:
            if 'captured_at_utc' not in overlay:
                continue
            captured = pd.to_datetime(overlay.captured_at_utc.map(_capture_or_missing), utc=True)
            tips = pd.to_datetime(overlay.tarih_utc, utc=True, errors='coerce')
            overlay = overlay.loc[(captured <= cutoff) & (captured > tips)]
        if source == NBA_PATH:
            overlay = new_nba(g, overlay)
        if not overlay.empty:
            g = merge(g, overlay)
    return g


def nba_day(times):
    return pd.to_datetime(times, utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')


def nba_season(day):
    year = day.year if day.month >= 7 else day.year - 1
    return f'{year}-{str(year + 1)[-2:]}'


def new_nba(known, extra):
    """Rows of extra absent from known, matched by New York date and team, not by tipoff.

    The archive and ESPN list slightly different tipoffs for one game. A team plays at most
    once a day, so any other same-day overlap is a conflict.
    """
    if extra.empty:
        return extra
    known = known[(known.lig == 'NBA') & known.sezon.isin(extra.sezon)]
    seen = {}
    for day, row in zip(nba_day(known.tarih_utc), known.itertuples(index=False)):
        seen[day, row.ev] = seen[day, row.dep] = row
    keep = []
    for day, row in zip(nba_day(extra.tarih_utc), extra.itertuples(index=False)):
        old = [seen.get((day, team)) for team in (row.ev, row.dep)]
        keep.append(old == [None, None])
        if keep[-1]:
            seen[day, row.ev] = seen[day, row.dep] = row
        elif any(o is None or (o.ev, o.dep, int(o.ev_skor), int(o.dep_skor)) !=
                 (row.ev, row.dep, int(row.ev_skor), int(row.dep_skor)) for o in old):
            raise ValueError(f'NBA result conflicts with stored history: {day} {row.dep}@{row.ev}; explicit review required')
    return extra[keep]


def nba_rows(results):
    """Archive-style rows from parsed ESPN finals; reject anything not a finished counting game."""
    from .quality import timestamp
    rows = []
    for r in results:
        tip, captured = timestamp(r['start_utc']), timestamp(r['captured_at'])
        scores = r['home_score'], r['away_score']
        if (r['league'] != 'NBA' or r['status'] != 'final' or r.get('season_type') not in NBA_COUNTING
                or any(type(v) is not int or v <= 0 for v in scores) or scores[0] == scores[1]
                or r['home'] == r['away'] or captured <= tip or type(r.get('overtime')) is not bool):
            raise ValueError(f"Invalid NBA final for the runtime overlay: {r['event_id']}")
        day = tip.tz_convert('America/New_York')
        rows.append(dict(mac_id=f"NBA_{day:%Y%m%d}0{r['home']}", lig='NBA', sezon=nba_season(day), tarih_utc=tip,
                         ev=r['home'], dep=r['away'], ev_skor=scores[0], dep_skor=scores[1], uzatma=r['overtime'],
                         tarafsiz_saha=r.get('neutral_site') is True,
                         asama='playoff' if r['season_type'] == 3 else 'normal', kaynak=r['source_url'],
                         source_event_id=r['event_id'], captured_at_utc=captured, date_precision='timestamp'))
    return pd.DataFrame(rows)


def nba_complete_dates():
    """New York dates already read with every game finished; empty when the overlay changed."""
    try:
        report = json.loads(NBA_PATH.with_suffix('.json').read_text(encoding='utf8'))
        if report['sha256'] == hashlib.sha256(NBA_PATH.read_bytes()).hexdigest():
            return set(report['complete_dates'])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return set()


def nba_missing_dates(before, complete=None):
    """This season's unread dates earlier than before (a New York date), newest first."""
    before = pd.Timestamp(before)
    season = nba_season(before)
    base = pd.read_parquet('data/maclar.parquet')
    base = base[(base.lig == 'NBA') & (base.sezon == season)]
    start = pd.Timestamp(nba_day(base.tarih_utc).max() if len(base) else f'{season[:4]}-10-01')
    days = pd.date_range(start, before - pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    complete = nba_complete_dates() if complete is None else complete
    return [day for day in reversed(days) if day not in complete]


def refresh_nba(results, complete, before):
    """Add finished NBA games to the overlay. First capture wins; a changed result raises."""
    from .veri.public_bytes import replace_atomic
    complete = nba_complete_dates() | set(complete)
    base = pd.read_parquet('data/maclar.parquet')
    stored = pd.read_parquet(NBA_PATH) if NBA_PATH.exists() else pd.DataFrame()
    g = nba_rows(results)
    if not g.empty:
        g = new_nba(base, g)
        if not stored.empty:
            new_nba(base, stored)
            g = pd.concat([stored, new_nba(stored, g)], ignore_index=True)
        else:
            g = new_nba(base, g)
    else:
        g = stored
    if not g.empty:
        g = g.sort_values(['tarih_utc', 'mac_id']).reset_index(drop=True)
        if not NBA_PATH.exists() or len(g) != len(stored):
            replace_atomic(NBA_PATH, g.to_parquet(index=False))
    report = dict(source='https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard',
        games=len(g), newest_result_utc=g.tarih_utc.max().isoformat() if len(g) else None,
        sha256=hashlib.sha256(NBA_PATH.read_bytes()).hexdigest() if NBA_PATH.exists() else None,
        complete_dates=sorted(complete), benchmark_archive_unchanged=True,
        note='Runtime feature updates use fresh results. The historical benchmark archive is not changed or rerun.')
    if NBA_PATH.exists():
        replace_atomic(NBA_PATH.with_suffix('.json'), json.dumps(report, indent=2).encode())
    return dict(report, missing_dates=nba_missing_dates(before, complete))


def refresh_europe(payload,captured_at,year=2026):
    from .euro_facts import official_rows
    from .veri.euroleague import collect
    class Response:
        def get(self,url,**kwargs):return json.dumps(payload).encode()
    if any(row['season']['code']!=f'E{year}' for row in official_rows(payload)):
        raise ValueError('Wrong official runtime-overlay season')
    rows,_=collect(Response(),'E',year)
    g=pd.DataFrame(rows);g['tarih_utc']=pd.to_datetime(g.tarih_utc,utc=True)
    captured=pd.Timestamp(captured_at)
    if g.empty or (g.tarih_utc>=captured).any() or (g.ev_skor<=0).any() or (g.dep_skor<=0).any():raise ValueError('Invalid official finished result overlay')
    g['captured_at_utc']=captured;g['date_precision']='timestamp'
    base=pd.read_parquet('data/maclar.parquet');merge(base,g)
    if PATH.exists():g=merge(pd.read_parquet(PATH),g)
    PATH.parent.mkdir(parents=True,exist_ok=True);temp=PATH.with_suffix('.part');g.to_parquet(temp,index=False);temp.replace(PATH)
    report=dict(source=f'https://api-live.euroleague.net/v2/competitions/E/seasons/E{year}/games',
        captured_at_utc=captured.isoformat(),games=len(g),new_relative_to_frozen_archive=int((~g.mac_id.isin(base.mac_id)).sum()),
        sha256=hashlib.sha256(PATH.read_bytes()).hexdigest(),benchmark_archive_unchanged=True,
        note='Runtime feature updates use fresh results. Historical benchmark is not rerun or claimed for the modified runtime dataset.')
    PATH.with_suffix('.json').write_text(json.dumps(report,indent=2));return report
