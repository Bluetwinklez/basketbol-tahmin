"""Research-only walk-forward BSL test of completed EuroLeague/EuroCup load."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from bbtahmin.ozellik import FEATURES, build_features
from bbtahmin.regional_model import load

FILES = Path('docs/kanit/improvement/bsl-europe-workload-v1')
ARCHIVE = Path('data/competitions/TR_BSL.parquet')
SEASONS = ('2023-24', '2024-25', '2025-26')
CLUBS = {'ULK':'TR_BSL_4', 'IST':'TR_BSL_1', 'BAH':'TR_BSL_78',
         'TTK':'TR_BSL_3', 'BES':'TR_BSL_9'}
COMPETITIONS = ('E', 'U')
WINDOW = pd.Timedelta(days=7)
DELAY = pd.Timedelta(hours=6)
BASE = [col for col in FEATURES if col != 'europe_load_diff']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_source(path, competition, year):
    source = json.loads(path.read_bytes())
    rows = source['data']
    if not rows or source['total'] != len(rows):
        raise ValueError('Incomplete publisher season')
    seen, normalized = set(), []
    for row in rows:
        event = row['identifier']
        if event in seen or not event.startswith(f'{competition}{year}_'):
            raise ValueError('Duplicate or wrong-season publisher event')
        seen.add(event)
        if row['played'] is not True:
            raise ValueError('Expected a completed historical season')
        starts = pd.Timestamp(row['utcDate'])
        if starts.tzinfo is None or not pd.Timestamp(f'{year}-07-01', tz='UTC') <= starts < pd.Timestamp(f'{year+1}-07-01', tz='UTC'):
            raise ValueError('Expected a timezone-aware historical tipoff')
        sides = [row[side] for side in ('local', 'road')]
        if any(type(side['score']) is not int or side['score'] <= 0 for side in sides) or sides[0]['score'] == sides[1]['score']:
            raise ValueError('Expected a valid completed game')
        codes = [side['club']['code'] for side in sides]
        mapped = sorted(CLUBS[code] for code in codes if code in CLUBS)
        if mapped:
            normalized.append([event, starts.tz_convert('UTC').isoformat(), mapped])
    return dict(code=f'{competition}{year}', source_url=f'https://api-live.euroleague.net/v2/competitions/{competition}/seasons/{competition}{year}/games',
                raw_sha256=sha(path), listed=len(rows), events=sorted(normalized))


def source_bundle(raw_dir):
    return [normalize_source(raw_dir/f'{c}{year}.json', c, year)
            for year in range(2023, 2026) for c in COMPETITIONS]


def workload(frame, events):
    by_team = defaultdict(list)
    seen = set()
    for event, time, clubs in events:
        start = pd.Timestamp(time)
        if event in seen or len(clubs) != len(set(clubs)) or not clubs or start.tzinfo is None:
            raise ValueError('Invalid workload event')
        seen.add(event)
        for team in clubs:
            by_team[team].append(start)
    for dates in by_team.values():
        dates.sort()
    output = []
    for row in frame.itertuples():
        day = row.tarih_utc.floor('D')
        def count(team):
            dates = by_team.get(team, ())
            return bisect_left(dates, day-DELAY) - bisect_left(dates, day-WINDOW)
        output.append((count(row.ev), count(row.dep)))
    return np.asarray(output, dtype=int).reshape((-1, 2))


def metric_losses(y, p):
    p = np.clip(p, 1e-12, 1-1e-12)
    return np.column_stack(((p >= .5) == y, (p-y)**2, -np.where(y, np.log(p), np.log1p(-p))))


def paired_metrics(frame, *, bootstrap=2000):
    y = frame.home_win.to_numpy()
    original = metric_losses(y, frame.domestic.to_numpy())
    augmented = metric_losses(y, frame.with_europe.to_numpy())
    delta = augmented-original
    cols = ('accuracy', 'brier', 'log_loss')
    agg = pd.DataFrame(delta, columns=cols).assign(day=frame.day.to_numpy()).groupby('day')
    sums, sizes = agg.sum().to_numpy(), agg.size().to_numpy()
    rng = np.random.default_rng(1627)
    picks = rng.integers(len(sizes), size=(bootstrap, len(sizes)))
    means = sums[picks].sum(axis=1) / sizes[picks].sum(axis=1, keepdims=True)
    interval = np.quantile(means, [.025,.975], axis=0).T
    return dict(matches=len(y), days=len(sizes), metrics={
        k:dict(domestic=float(original[:,i].mean()), with_europe=float(augmented[:,i].mean()),
               delta=float(delta[:,i].mean()), paired_day_ci95=[float(x) for x in interval[i]])
        for i,k in enumerate(cols)})


def fit_pairs(games, bundles):
    events = [event for bundle in bundles for event in bundle['events']]
    full = games.sort_values(['tarih_utc', 'mac_id']).reset_index(drop=True)
    feature_frame = build_features(full)
    if not feature_frame.mac_id.equals(full.mac_id) or not feature_frame.europe_load_diff.eq(0).all():
        raise ValueError('Expected ordered domestic-only features')
    frame = full[['mac_id','sezon','tarih_utc','ev','dep','ev_skor','dep_skor']].copy()
    frame = frame.loc[frame.sezon.isin(SEASONS)].copy()
    features = feature_frame.loc[frame.index, BASE].copy()
    counts = workload(frame, events)
    features['observed_europe_diff'] = counts[:,0] - counts[:,1]
    frame['europe_home'], frame['europe_away'] = counts.T
    frame['home_win'] = (frame.ev_skor > frame.dep_skor).astype(int)
    frame['day'] = frame.tarih_utc.dt.strftime('%Y-%m-%d')
    pairs = []
    for index, season in enumerate(SEASONS[1:], 1):
        train = frame.sezon.isin(SEASONS[:index])
        test = frame.sezon.eq(season)
        if not train.any() or not test.any() or frame.loc[train,'tarih_utc'].max() >= frame.loc[test,'tarih_utc'].min():
            raise ValueError('Non-chronological or empty fold')
        result = frame.loc[test, ['mac_id','sezon','day','home_win','europe_home','europe_away']].copy()
        for k, columns in [('domestic', BASE), ('with_europe', [*BASE, 'observed_europe_diff'])]:
            m = make_pipeline(StandardScaler(), LogisticRegression(C=1., solver='lbfgs', max_iter=2000))
            m.fit(features.loc[train, columns], frame.loc[train, 'home_win'])
            result[k] = m.predict_proba(features.loc[test, columns])[:, 1]
        pairs.append(result)
    return pd.concat(pairs, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path, help='Regenerate normalized source records from downloaded provider JSON')
    parser.add_argument('--output', type=Path, default=FILES)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.output/'europe-games.json'
    if args.raw_dir:
        source.write_text('[' + ',\n'.join(json.dumps(bundle, separators=(',', ':')) for bundle in source_bundle(args.raw_dir)) + ']\n', encoding='utf8')
    bundles = json.loads(source.read_text(encoding='utf8'))
    if {b['code'] for b in bundles} != {f'{c}{y}' for c in COMPETITIONS for y in range(2023, 2026)} or len(bundles) != 6:
        raise ValueError('Incomplete or duplicate workload coverage')
    rows = fit_pairs(load('TR_BSL'), bundles)
    result = dict(archive_sha256=sha(ARCHIVE), european_bundle_sha256=sha(source),
        sources=[dict(code=b['code'], source_url=b['source_url'], raw_sha256=b['raw_sha256'],
                      listed=b['listed'], matched_games=len(b['events'])) for b in bundles],
        result_sha256=hashlib.sha256(rows.to_csv(index=False, float_format='%.12f').encode()).hexdigest(),
        overall=paired_metrics(rows), by_season={season:paired_metrics(part) for season,part in rows.groupby('sezon')},
        unequal_workload=paired_metrics(rows[rows.europe_home.ne(rows.europe_away)]))
    (args.output/'metrics.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
