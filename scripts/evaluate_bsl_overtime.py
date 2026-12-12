"""Measure one fixed overtime adjustment to BSL seven-day workload."""

import argparse
from collections import defaultdict, deque
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import fit_fold
from bbtahmin.experiment_metrics import paired
from bbtahmin.ozellik import build_features
from scripts.evaluate_improvement_basketball import load

SEASONS = ('2024-25', '2025-26')
WINDOW = 7
EXTRA_WEIGHT = 5 / 40


def overtime_delta(games):
    """Extra minimum regulation-equivalent work from earlier domestic overtime."""
    if not games['overtime'].map(lambda value: type(value) is bool).all():
        raise ValueError('Overtime status must be explicitly known for this study')
    if games.mac_id.duplicated().any():
        raise ValueError('Duplicate BSL game ID')
    calendar = games.assign(day=games.tarih_utc.dt.floor('D')).sort_values(['day', 'mac_id'])
    past = defaultdict(deque)
    delta = {}
    for day, batch in groupby(calendar.itertuples(index=False), key=lambda row: row.day):
        rows = list(batch)
        for row in rows:
            counts = []
            for team in (row.ev, row.dep):
                days = past[row.lig, team]
                while days and (day - days[0]).days > WINDOW:
                    days.popleft()
                counts.append(len(days))
            delta[row.mac_id] = EXTRA_WEIGHT * (counts[0] - counts[1])
        for row in rows:
            if row.overtime and pd.notna(row.ev_skor) and pd.notna(row.dep_skor):
                for team in (row.ev, row.dep):
                    past[row.lig, team].append(day)
    return games.mac_id.map(delta).to_numpy(float)


def evaluate(games):
    # The ongoing season is not a holdout and its provider does not expose this marker.
    games = games.loc[games.sezon.le(SEASONS[-1])].reset_index(drop=True)
    feature = build_features(games)
    extra = overtime_delta(games)
    variant = feature.assign(load7_diff=feature.load7_diff + extra)
    complete = []
    per_season = {}
    for season in SEASONS:
        mask = games.sezon.eq(season)
        target = games.loc[mask]
        prior = games.loc[games.sezon.lt(season), 'tarih_utc']
        if target.empty or prior.empty or prior.max() >= target.tarih_utc.min():
            raise ValueError('Missing or overlapping chronological seasons')
        pairs = []
        chosen = {}
        for name, frame in [('baseline', feature), ('overtime_weighted', variant)]:
            probabilities, _, _, policy = fit_fold(games, frame, season)
            chosen[name] = policy['selected']
            learners = [(name, policy['selected'])]
            if name != 'baseline':
                learners.append(('overtime_fixed_learner', chosen['baseline']))
            for label, learner in learners:
                for row, p, gap in zip(target.itertuples(), probabilities[learner], extra[mask], strict=True):
                    pairs.append(dict(
                        event_id=row.mac_id, day=row.tarih_utc.date().isoformat(), variant=label,
                        y=int(row.ev_skor > row.dep_skor), p=[1-float(p), float(p)], exposed=bool(gap),
                    ))
        per_season[season] = dict(chosen=chosen, **summarize(pairs))
        complete.extend(pairs)
    return dict(per_season=per_season, combined=summarize(complete), cohort_overtime_games=int(games.overtime.sum()))


def summarize(rows):
    def result(group, candidate):
        eligible = [row for row in group if row['variant'] in ('baseline', candidate)]
        return paired(eligible, 'baseline', candidate, replicates=2000) if eligible else None
    exposed = [row for row in rows if row['exposed']]
    return dict(
        all=result(rows, 'overtime_weighted'), directly_affected=result(exposed, 'overtime_weighted'),
        fixed_learner=result(rows, 'overtime_fixed_learner'),
        directly_affected_fixed_learner=result(exposed, 'overtime_fixed_learner'),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    games, inputs = load('TR_BSL')
    with threadpool_limits(limits=1):
        result = evaluate(games)
    if any(sha256(Path(path).read_bytes()).hexdigest() != digest for path, digest in inputs.items()):
        raise ValueError('Archive changed during BSL overtime evaluation')
    report = dict(
        evidence_kind='exploratory_retrospective', league='TR_BSL', inputs_sha256=inputs,
        script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), window_days=WINDOW,
        minimum_extra_weight=EXTRA_WEIGHT, production_changed=False,
        limitation='Historical publication times unverified; one minimum overtime period for UZ-marked games.',
        **result,
    )
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
