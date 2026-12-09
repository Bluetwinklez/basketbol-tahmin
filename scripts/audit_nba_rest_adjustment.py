"""Fixed held-out NBA experiment: do single-team back-to-backs improve Elo?"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import expit, logit

from scripts.audit_nba_staleness_replay import ELO, paired, replay

FIT_YEARS = (2022, 2023)
TEST_YEARS = (2024, 2025)
MIN_HOURS = 6
MAX_HOURS = 30
RIDGE = 4.0


def workload(schedule, targets):
    """Pregame timing only. No score/outcome fields are read here."""
    fields = ['mac_id', 'tarih_utc', 'ev', 'dep']
    board = schedule.loc[:, fields].set_index('mac_id')
    if not board.index.is_unique:
        raise ValueError('Duplicate NBA event')
    if not isinstance(board.tarih_utc.dtype, pd.DatetimeTZDtype) or board.tarih_utc.isna().any():
        raise ValueError('NBA schedule needs timezone-aware tip times')
    slots = pd.concat(
        [board[['tarih_utc', side]].rename(columns={side: 'team'}) for side in ('ev', 'dep')],
        ignore_index=True,
    ).sort_values('tarih_utc')
    if slots.duplicated(['team', 'tarih_utc']).any():
        raise ValueError('Simultaneous NBA fixtures for the same team')
    starts = {team: pd.DatetimeIndex(rows.tarih_utc) for team, rows in slots.groupby('team')}

    def tired(team, tip):
        times = starts[team]
        pos = times.searchsorted(tip, side='left') - 1
        if pos < 0:
            raise ValueError('Prior schedule missing for evaluation team')
        hours = (tip - times[pos]) / pd.Timedelta(hours=1)
        if hours < MIN_HOURS:
            raise ValueError('Too-short interval between NBA starts')
        return int(hours <= MAX_HOURS)

    effects = {}
    for event, row in board.loc[targets].iterrows():
        effects[event] = tired(row.dep, row.tarih_utc) - tired(row.ev, row.tarih_utc)
    return pd.Series(effects, dtype=int)


def add_adjustment(p, x, coefficient):
    return np.where(np.asarray(x) == 0, p, expit(logit(np.clip(p, 1e-12, 1-1e-12)) + coefficient*x))


def fit_prior(frames):
    """Fit exactly one coefficient against older seasons; no intercept or tuning."""
    old = pd.concat([frames[year] for year in FIT_YEARS])
    if not (old.x != 0).any():
        raise ValueError('No differing workload in fit seasons')
    logits = logit(np.clip(old.p.to_numpy(), 1e-12, 1-1e-12))
    x, y = old.x.to_numpy(), old.home_win.to_numpy()

    def loss(weight):
        z = logits + x*weight
        return (np.logaddexp(0, z) - y*z).sum() + .5*RIDGE*weight**2

    fit = minimize_scalar(loss, bounds=(-2., 2.), method='bounded')
    if not fit.success:
        raise ValueError('NBA rest fit failed')
    return float(fit.x)


def measure(frame, weight):
    result = frame[['day', 'home_win']].assign(
        baseline=frame.p, fresh=add_adjustment(frame.p, frame.x, weight))
    report = paired(result)
    report['adjusted'] = report.pop('fresh')
    report['adjusted_minus_baseline'] = report.pop('fresh_minus_baseline')
    report['one_team_short_rest'] = int((frame.x != 0).sum())
    return report


def audit(archive):
    frames = {}
    schedule = archive.loc[archive.lig.eq('NBA') & archive.asama.eq('normal')]
    for year in FIT_YEARS + TEST_YEARS:
        scores, _ = replay(archive, year)
        x = workload(schedule.loc[schedule.tarih_utc.lt(pd.Timestamp(f'{year}-12-08', tz='UTC'))],
                     scores.index)
        frames[year] = scores.rename(columns={'fresh': 'p'}).assign(x=x)
    weight = fit_prior(frames)
    test = pd.concat([frames[year] for year in TEST_YEARS])
    return dict(
        scope='historical NBA rest ablation only', elo=ELO,
        fit_seasons=list(FIT_YEARS), test_seasons=list(TEST_YEARS), offset_logit_weight=weight,
        fit_games=sum(len(frames[year]) for year in FIT_YEARS),
        fit_affected=sum(int((frames[year].x != 0).sum()) for year in FIT_YEARS),
        rules=dict(prior_tip_hours=[MIN_HOURS, MAX_HOURS], ridge=RIDGE,
                   schedule='earlier regular-season starts, no score data in workload',
                   outcomes='only 2022–23 December windows used to fit coefficient',
                   baseline='unchanged fresh-input Elo replay; rating cutoff Nov 30 00:00 UTC'),
        by_year={str(year): measure(frames[year], weight) for year in TEST_YEARS},
        combined=measure(test, weight),
        affected_only=measure(test.loc[test.x.ne(0)], weight) if test.x.ne(0).any() else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=Path('data/maclar.parquet'))
    path = parser.parse_args().archive
    print(json.dumps(dict(archive_sha256=sha256(path.read_bytes()).hexdigest(),
                          **audit(pd.read_parquet(path))), sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
