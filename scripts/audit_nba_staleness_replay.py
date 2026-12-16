"""Read-only December NBA replay: does recovering missing season inputs generalize?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.ozellik import build_features

YEARS = (2022, 2023, 2024, 2025)
ELO = dict(k=20, advantage=50, shrink=.25, alpha=.2, mov=True)


def replay(archive, year):
    season = f'{year}-{(year + 1) % 100:02d}'
    cutoff, start, stop = (pd.Timestamp(f'{year}-{day}', tz='UTC')
                           for day in ('11-30', '12-01', '12-08'))
    cols = ['mac_id', 'lig', 'sezon', 'asama', 'tarih_utc', 'ev', 'dep',
            'ev_skor', 'dep_skor', 'tarafsiz_saha']
    nba = archive.loc[archive.lig.eq('NBA') & (archive.tarih_utc < stop), cols].astype(
        {'ev_skor': 'float64', 'dep_skor': 'float64'})
    if nba.mac_id.duplicated().any():
        raise ValueError('duplicate NBA match IDs')
    target = nba.loc[nba.sezon.eq(season) & nba.asama.eq('normal')].sort_values('tarih_utc')
    season_inputs = target.loc[target.tarih_utc < cutoff]
    test = target.loc[target.tarih_utc >= start].sort_values(['tarih_utc', 'mac_id']).set_index('mac_id', drop=False)
    if season_inputs.empty or test.empty:
        raise ValueError(f'Missing inputs or holdout for {season}')
    local_days = season_inputs.tarih_utc.dt.tz_convert('America/New_York').dt.date
    openings = season_inputs.loc[local_days.eq(local_days.min())]
    old_seasons = nba.loc[(nba.sezon < season) & (nba.tarih_utc < cutoff)]
    queries = test.assign(ev_skor=np.nan, dep_skor=np.nan)
    outcomes = test[['ev_skor', 'dep_skor']]
    if outcomes.isna().any().any() or (outcomes <= 0).any().any() or outcomes.ev_skor.eq(outcomes.dep_skor).any():
        raise ValueError(f'Nonfinal holdout match for {season}')

    def arm(inputs):
        history = pd.concat([old_seasons, inputs], ignore_index=True)
        if not history.tarih_utc.lt(cutoff).all():
            raise ValueError('History crosses embargo')
        features = build_features(pd.concat([history, queries], ignore_index=True), **ELO)
        return features.set_index('mac_id').loc[test.index, 'elo_p']

    return pd.DataFrame(dict(baseline=arm(openings), fresh=arm(season_inputs),
                             home_win=test.ev_skor.gt(test.dep_skor).astype(int),
                             day=test.tarih_utc.dt.floor('D'))), dict(
        old_current_season=len(openings), fresh_current_season=len(season_inputs)
    )


def paired(frame):
    actual = frame.home_win.to_numpy()
    raw = {}
    report = dict(games=len(frame))
    for key in ('baseline', 'fresh'):
        p = frame[key].to_numpy()
        correct = (p >= .5) == actual
        q = np.clip(p, 1e-15, 1 - 1e-15)
        raw[key] = dict(accuracy=correct.astype(int), brier=(p - actual)**2,
                        log_loss=-np.where(actual, np.log(q), np.log1p(-q)))
        report[key] = {name: float(values.mean()) for name, values in raw[key].items()}
        report[key]['correct'] = int(correct.sum())
    delta = {name: raw['fresh'][name] - raw['baseline'][name] for name in raw['fresh']}
    counts = pd.Series(1, index=frame.index).groupby(frame.day).sum().to_numpy()
    groups = pd.DataFrame(delta, index=frame.index).groupby(frame.day).sum()
    # Reuse the same paired UTC-day resamples for each metric.
    rng = np.random.default_rng(99)
    selected = rng.integers(0, len(counts), size=(5000, len(counts)))
    report['fresh_minus_baseline'] = {name: float(values.mean()) for name, values in delta.items()}
    report['paired_day_bootstrap_95'] = {
        name: [float(v) for v in np.quantile(groups[name].to_numpy()[selected].sum(axis=1)
                                             / counts[selected].sum(axis=1), [.025, .975])]
        for name in delta
    }
    report['utc_game_days'] = len(counts)
    report['correct_flips'] = int((delta['accuracy'] == 1).sum())
    report['wrong_flips'] = int((delta['accuracy'] == -1).sum())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=Path('data/maclar.parquet'))
    path = parser.parse_args().archive
    frame = pd.read_parquet(path)
    years, matches = {}, []
    for year in YEARS:
        scored, counts = replay(frame, year)
        years[str(year)] = {**paired(scored), **counts}
        matches.append(scored)
    print(json.dumps(dict(
        archive_sha256=sha256(path.read_bytes()).hexdigest(), elo=ELO, by_year=years,
        combined=paired(pd.concat(matches)),
        protocol=dict(cutoff_exclusive='Nov 30 00:00 UTC',
                      test_start_inclusive='Dec 1 00:00 UTC', test_stop_exclusive='Dec 8 00:00 UTC',
                      prior_seasons='all available before cutoff, identical in both arms',
                      openings='all games on the first Eastern calendar day of the current season',
                      reporting='historical stress test, not recorded live forecasts'),
    ), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
