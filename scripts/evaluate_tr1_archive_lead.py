"""Compare a TR1 history repair at fixed one- and seven-day forecast cutoffs."""
import argparse
from datetime import date
import json
from pathlib import Path

import pandas as pd

from bbtahmin.football.challenger import DEFAULT_VARIANT, fit
from bbtahmin.football.data import load
from bbtahmin.football.model import score


HISTORY_SEASON = '2025-26'
EVALUATION_SEASON = '2026-27'
LEADS = (1, 7)


def apply_verified(frame, entries):
    """Replace scoreless rows only; refuse unknown games, conflicts and duplicates."""
    amended = frame.copy(deep=True)
    existing = frame[frame.league.eq('TR1') & frame.season.eq(HISTORY_SEASON)]
    if existing.event_id.duplicated().any() or len({e['event_id'] for e in entries}) != len(entries):
        raise ValueError('Duplicate archive or overlay identity')
    lookup = dict(zip(existing.event_id, existing.index))
    for e in entries:
        key = e['event_id']
        if key not in lookup:
            raise ValueError('Unknown overlay game')
        i = lookup[key]
        old = frame.loc[i]
        if (old.status != 'unverified' or pd.notna(old.home_goals) or pd.notna(old.away_goals)
                or (old.home, old.away) != (e['home'], e['away'])):
            raise ValueError('Overlay conflicts with existing identity or result')
        day = date.fromisoformat(e['date'])
        if not date(2025, 7, 1) <= day < date(2026, 7, 1):
            raise ValueError('Overlay date is outside the source season')
        scores = (e['home_goals'], e['away_goals'])
        if any(type(g) is not int or not 0 <= g <= 30 for g in scores):
            raise ValueError('Overlay needs nonnegative final scores')
        amended.loc[i, ['date', 'home_goals', 'away_goals', 'status']] = (
            day.isoformat(), *scores, 'final')
    return amended


def comparison(frame, restored, lead):
    targets = frame[(frame.league == 'TR1') & (frame.season == EVALUATION_SEASON)
                    & (frame.status == 'final')].sort_values(['date', 'event_id'])
    if targets.empty or targets.event_id.duplicated().any():
        raise ValueError('Expected unique, nonempty TR1 test cohort')
    arms = {'archive': [], 'verified_overlay': []}
    latest_admitted = None
    for day, day_rows in targets.groupby('date', sort=True):
        cutoff = pd.Timestamp(day) - pd.Timedelta(days=lead)
        for arm, history in zip(arms, (frame, restored)):
            model = fit(history, 'TR1', cutoff.isoformat(), DEFAULT_VARIANT)
            for g in day_rows.itertuples():
                p = model.predict(g.home, g.away)
                arms[arm].append(score(p, int(g.home_goals), int(g.away_goals)))
        latest_admitted = cutoff.date().isoformat()
    results = {}
    for arm, rows in arms.items():
        correct = sum(r['winner_correct'] for r in rows)
        results[arm] = dict(correct=correct, accuracy=correct/len(rows),
                            brier=sum(r['brier'] for r in rows)/len(rows),
                            log_loss=sum(r['log_loss'] for r in rows)/len(rows))
    return dict(n=len(targets), last_exclusive_cutoff=latest_admitted, **results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('verified_overlay', type=Path)
    parser.add_argument('--include-licensed', action='store_true',
                        help='Secondary test on the separately attributed licensed repository inputs')
    args = parser.parse_args()
    entries = json.loads(args.verified_overlay.read_text(encoding='utf8'))
    frame = load(include_licensed=args.include_licensed).query("league == 'TR1'").reset_index(drop=True)
    restored = apply_verified(frame, entries)
    print(json.dumps(dict(spec='tr1-archive-lead-replay-v1', recovered=len(entries),
                          variant=DEFAULT_VARIANT, include_licensed=args.include_licensed,
                          results={str(d): comparison(frame, restored, d)
                                                            for d in LEADS}), indent=2))


if __name__ == '__main__':
    main()
