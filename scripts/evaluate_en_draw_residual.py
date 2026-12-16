"""Test whether recent club draw residuals add information to England's 1X2 forecasts."""
import argparse
from collections import defaultdict, deque
from datetime import date, timedelta
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.data import load
from scripts.evaluate_improvement_football import season_predictions

LEAGUES = ('EN1', 'EN2')
SEASONS = ('2023-24', '2024-25', '2025-26', '2026-27')
LOOKBACK = 365
SHRINK = 12
RIDGE = 0.005


def club_residuals(rows):
    """Match-day and previous-day outcomes cannot enter a club's feature."""
    ordered = sorted(rows, key=lambda r: (r['day'], r['event_id']))
    if len({r['event_id'] for r in ordered}) != len(ordered):
        raise ValueError('Duplicate England fixtures')
    history, pending = defaultdict(deque), deque()
    output = {}
    for day, group in groupby(ordered, key=lambda r: date.fromisoformat(r['day'])):
        batch = list(group)
        while pending and pending[0][0] <= day - timedelta(days=2):
            prior_day, match = pending.popleft()
            residual = float(match['y'] == 1) - match['p'][1]
            for club in (match['home'], match['away']):
                history[club].append((prior_day, residual))
        for match in batch:
            effects = []
            for club in (match['home'], match['away']):
                recent = history[club]
                while recent and (day - recent[0][0]).days > LOOKBACK:
                    recent.popleft()
                effects.append(sum(x for _, x in recent) / (len(recent) + SHRINK))
            output[match['event_id']] = float(sum(effects) / 2)
        pending.extend((day, match) for match in batch)
    return output


def fit_offset(rows, signal, club=True):
    p = np.asarray([r['p'][1] for r in rows])
    y = np.asarray([r['y'] == 1 for r in rows], dtype=float)
    x = np.ones((len(rows), 2 if club else 1))
    if club:
        x[:, 1] = [8 * signal[r['event_id']] for r in rows]
    offset = logit(np.clip(p, 1e-12, 1 - 1e-12))

    def loss(b):
        z = offset + x @ b
        return (np.logaddexp(0, z) - y*z).mean() + RIDGE * (b @ b)/2, (
            x.T @ (expit(z)-y)/len(y) + RIDGE*b)

    result = minimize(loss, np.zeros(x.shape[1]), method='BFGS', jac=True)
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError('Draw offset did not converge')
    return result.x


def adjust(p, log_multiplier):
    p = np.asarray(p, dtype=float).copy()
    p[1] *= np.exp(log_multiplier)
    return (p / p.sum()).tolist()


def summary(rows):
    result = {}
    for arm in ('opponent', 'draw_intercept', 'club_residual'):
        cohort = [r for r in rows if r['variant'] == arm]
        s = metrics([r['y'] for r in cohort], [r['p'] for r in cohort])
        c = s['confusion_actual_by_predicted']
        m = s['all']
        result[arm] = dict(**m, correct=int(sum(c[k][k] for k in range(3))),
                           actual_draws=sum(c[1]), draw_picks=sum(r[1] for r in c), draw_hits=c[1][1],
                           mean_draw_probability=float(np.mean([r['p'][1] for r in cohort])))
    result['changes_vs_opponent'] = {
        arm: paired(rows, 'opponent', arm, replicates=2000)['changes']
        for arm in ('draw_intercept', 'club_residual')
    }
    return result


def run(frame):
    outcomes = {(r.league, r.event_id): (r.home, r.away) for r in frame.itertuples()}
    result, pooled = {}, defaultdict(list)
    for league in LEAGUES:
        rows = []
        for season in SEASONS:
            pred, skipped = season_predictions(frame, league, season, variants=('opponent',))
            if skipped or not pred:
                raise ValueError(f'Incomplete predeclared {league}/{season} archive replay')
            for r in pred:
                r['home'], r['away'] = outcomes[league, r['event_id']]
            rows.extend(pred)
        signal = club_residuals(rows)
        result[league] = {}
        for prior, target in zip(SEASONS[1:-1], SEASONS[2:], strict=True):
            train = [r for r in rows if r['season'] == prior]
            test = [r for r in rows if r['season'] == target]
            if max(r['day'] for r in train) >= min(r['day'] for r in test):
                raise ValueError('Training season overlaps target')
            simple, team = fit_offset(train, signal, club=False), fit_offset(train, signal)
            pairs = []
            for r in test:
                p = r['p']
                pairs.extend(dict(r, variant=arm, p=probabilities) for arm, probabilities in (
                    ('opponent', p), ('draw_intercept', adjust(p, simple[0])),
                    ('club_residual', adjust(p, team[0]+team[1]*8*signal[r['event_id']])),
                ))
            result[league][target] = dict(calibration_games=len(train), intercept_only=simple.tolist(),
                                           club_with_intercept=team.tolist(), **summary(pairs))
            pooled[target].extend(pairs)
    return dict(leagues=result, pooled={key: summary(rows) for key, rows in pooled.items()})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    paths = sorted(p for p in Path('data/football').glob('EN[12]_*') if p.name.endswith(('.json.gz', 'reviews.json')))
    paths += [p for p in [Path('data/football/fixture_reviews.json')] if p.exists()]
    inputs = {p.as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}
    result = run(load())
    if any(sha256(Path(p).read_bytes()).hexdigest() != h for p, h in inputs.items()):
        raise ValueError('England archive changed during comparison')
    report = dict(evidence_kind='exploratory_retrospective_not_live', input_sha256=inputs,
                  script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  min_result_age_days=2, lookback_days=LOOKBACK, shrink_matches=SHRINK,
                  ridge=RIDGE, production_changed=False, **result)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
