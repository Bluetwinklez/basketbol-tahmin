"""Test whether recent wins above Elo expectation add BSL predictive value."""
import argparse
from collections import defaultdict, deque
from itertools import groupby
import json
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.ozellik import build_features
from bbtahmin.shadow_models import FORFEIT_GAMES
from scripts.evaluate_improvement_basketball import load

BASE = ('elo_diff', 'home', 'margin_diff', 'rmarj_12', 'rest_diff')
WINDOW, SHRINK = 6, 3
TARGETS = ('2024-25', '2025-26')
VARIANTS = {'reference': BASE, 'candidate': (*BASE, 'surprise_diff')}


def feature_frame(games):
    """A team's surprise is its past win indicator less past pregame Elo p."""
    games = games.sort_values(['tarih_utc', 'mac_id']).copy()
    games['day'] = games['tarih_utc'].dt.floor('D')
    games['y'] = (games.ev_skor > games.dep_skor).astype(int)
    joined = games.merge(build_features(games)[['mac_id', 'elo_p', *BASE]],
                         on='mac_id', validate='one_to_one')
    state = defaultdict(lambda: deque(maxlen=WINDOW))
    records = []
    for _, same_day in groupby(joined.itertuples(), key=lambda row: row.day):
        scheduled_updates = []
        for row in same_day:
            home = state[(row.lig, row.sezon, row.ev)]
            away = state[(row.lig, row.sezon, row.dep)]
            value = sum(home) / (len(home) + SHRINK) - sum(away) / (len(away) + SHRINK)
            records.append((row.mac_id, value))
            scheduled_updates.append((home, away, row.y - row.elo_p))
        # Results from any game on this day are withheld from every fixture today.
        for home, away, residual in scheduled_updates:
            home.append(residual)
            away.append(-residual)
    return joined.merge(pd.DataFrame(records, columns=['mac_id', 'surprise_diff']),
                        on='mac_id', validate='one_to_one')


def split(frame, target):
    y = int(target[:4])
    prior = [f'{i}-{(i+1)%100:02d}' for i in (y-2, y-1)]
    train = frame.loc[frame.sezon.isin(prior)]
    test = frame.loc[frame.sezon.eq(target)]
    if (set(train.sezon) != set(prior) or test.empty or
            train.day.max() >= test.day.min() or train.y.nunique() != 2):
        raise ValueError('Two nonoverlapping prior seasons and a later test required')
    return train, test


def evaluate(frame):
    combined = []
    reports = {}
    for target in TARGETS:
        train, test = split(frame, target)
        rows = []
        for variant, columns in VARIANTS.items():
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))
            clf.fit(train[list(columns)], train.y)
            for game, prob in zip(test.itertuples(), clf.predict_proba(test[list(columns)]), strict=True):
                rows.append(dict(event_id=str(game.mac_id), day=game.day.strftime('%Y-%m-%d'),
                                 y=game.y, variant=variant, p=prob.tolist()))
        reports[target] = dict(train_n=len(train), train_seasons=sorted(train.sezon.unique()),
                               train_end=str(train.day.max()), test_start=str(test.day.min()),
                               scores=summarize(rows))
        combined.extend(rows)
    reports['pooled'] = summarize(combined)
    return reports


def summarize(rows):
    return dict(
        **{v: metrics([r['y'] for r in rows if r['variant'] == v],
                     [r['p'] for r in rows if r['variant'] == v])['all'] for v in VARIANTS},
        paired=paired(rows, 'reference', 'candidate', replicates=2000)['changes'],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    games, hashes = load('TR_BSL')
    valid = (games.ev_skor.notna() & games.dep_skor.notna() &
             games.ev_skor.ne(games.dep_skor) & ~games.mac_id.isin(FORFEIT_GAMES))
    report = dict(league='TR_BSL', provenance=hashes, excluded=int((~valid).sum()),
                  evidence='exploratory historical; not a production model or live accuracy',
                  brier='sum over classes; divide by two for one-probability binary Brier',
                  experiment=dict(columns=VARIANTS, window=WINDOW, pseudo_games=SHRINK, C=1.0),
                  results=evaluate(feature_frame(games.loc[valid])))
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
