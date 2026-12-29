"""Record, never score, a fixed-coefficient pregame NBA rest comparison."""

import argparse
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd
from scipy.special import expit, logit

from bbtahmin.ozellik import build_features
from scripts.preflight_nba_rest_shadow import get_board, instant, ordered_dates, preflight

OPENING_ET = date(2026, 10, 20)
SEASON = '2026-27'
ELO = dict(k=20, advantage=50, shrink=.25, alpha=.2, mov=True)
# Published by #154 using 2022/2023 December calibration only. Never refit here.
OFFSET = 0.2789810801434027
PLAN_SHA = '659921213700bff5fc1593e220005b3ab5ab6e58e385fce69d30241e85c84fe2'


def scores(nba, espn):
    if (nba['gameStatus'] != 3 or espn['status']['type'].get('name') != 'STATUS_FINAL'
            or espn['status']['type'].get('completed') is not True):
        raise ValueError('Incomplete earlier NBA date')
    a = tuple(nba[side + 'Team']['score'] for side in ('home', 'away'))
    mapped = {x['homeAway']: int(x['score']) for x in espn['competitors']}
    if (any(type(x) is not int or x <= 0 for x in a) or a[0] == a[1]
            or a != (mapped['home'], mapped['away'])):
        raise ValueError('Earlier NBA final scores disagree')
    return a


def game_row(event, home_score=None, away_score=None):
    return dict(mac_id='NBA_OFFICIAL_' + event['nba_id'], lig='NBA', sezon=SEASON,
                tarih_utc=pd.Timestamp(event['tip']), ev=event['home'], dep=event['away'],
                ev_skor=home_score, dep_skor=away_score, tarafsiz_saha=False)


def season_results(directory, through, cutoff, opening=OPENING_ET):
    """Every ET date must match; none of the target date's scores are loaded."""
    history, evidence, seen = [], {}, set()
    for day in ordered_dates(opening, through):
        board = get_board(directory, day, cutoff)
        evidence[day.isoformat()] = board['sources']
        for game in board['joined']:
            key = game['nba_id']
            if key in seen:
                raise ValueError('Duplicate earlier NBA identity')
            seen.add(key)
            if not game['regular'] or game['neutral']:
                continue
            if instant(game['tip']) >= min(board['captures']):
                raise ValueError('Earlier NBA game had not started at source capture')
            n = board['nba'][key]
            if n.get('actualEndTimeUTC') and instant(n['actualEndTimeUTC']) > min(board['captures']):
                raise ValueError('Earlier NBA game ended after source capture')
            # For older completed games, both final states at this pre-tip capture
            # establish availability; a missing end never becomes an exact timestamp.
            try:
                result = scores(n, board['espn'][game['espn_id']])
            except ValueError as error:
                raise ValueError(f'{day} / {key}: {error}') from error
            history.append(game_row(game, *result))
    if not history:
        raise ValueError('Missing corroborated current-season NBA history')
    return pd.DataFrame(history), evidence


def forecast(archive, current, candidates, cutoff):
    if not candidates:
        raise ValueError('Empty NBA rest comparison')
    target = pd.DataFrame([game_row(x['event']) for x in candidates]).set_index('mac_id', drop=False)
    if not target.tarih_utc.gt(cutoff).all() or not target.index.is_unique:
        raise ValueError('Target must be unique and strictly after the pregame cutoff')
    old = archive.loc[archive.lig.eq('NBA') & archive.sezon.lt(SEASON), target.columns]
    if old.empty or not old.tarih_utc.lt(pd.Timestamp(OPENING_ET, tz='UTC')).all():
        raise ValueError('Invalid completed-season archive')
    past = pd.concat([old, current], ignore_index=True)
    if (current.empty or past.mac_id.duplicated().any() or not past.tarih_utc.lt(cutoff).all()
            or set(past.mac_id) & set(target.index)):
        raise ValueError('NBA history overlaps cutoff or target')
    known = set(current.ev) | set(current.dep)
    if not (set(target.ev) | set(target.dep)) <= known:
        raise ValueError('Missing current-seasons clubs in NBA source')
    all_games = pd.concat([past, target], ignore_index=True)
    prob = build_features(all_games, **ELO).set_index('mac_id').loc[target.index, 'elo_p']
    rows = []
    for (match_id, p), candidate in zip(prob.items(), candidates, strict=True):
        side = candidate['short_rest_side']
        if side not in ('home', 'away') or not 0 < p < 1:
            raise ValueError('Invalid baseline or short-rest classification')
        adjusted = float(expit(logit(p) + OFFSET * (1 if side == 'away' else -1)))
        rows.append(dict(nba_id=candidate['event']['nba_id'], espn_id=candidate['event']['espn_id'],
                         tip=target.loc[match_id, 'tarih_utc'].isoformat(), home=target.loc[match_id, 'ev'],
                         away=target.loc[match_id, 'dep'], home_p_baseline=float(p),
                         home_p_rest=adjusted, short_rest_side=side,
                         verified_priors=candidate['verified_priors']))
    return rows


def record(directory, manifest, archive_path, day, clock):
    cutoff = clock()
    plan = preflight(directory, manifest, day, cutoff)
    if plan['plan_sha256'] != PLAN_SHA:
        raise ValueError('NBA rest calendar differs from the pinned cohort')
    current, evidence = season_results(directory, day - timedelta(days=1), cutoff)
    archive_bytes = archive_path.read_bytes()
    archive = pd.read_parquet(archive_path)
    if archive_bytes != archive_path.read_bytes():
        raise ValueError('NBA archive changed during forecast')
    pairs = forecast(archive, current, plan['candidates'], cutoff)
    recorded = clock()
    if not cutoff <= recorded < min(instant(x['tip']) for x in pairs):
        raise ValueError('NBA target started before recording completed')
    return dict(evidence_kind='prospective_nba_rest_research_only', target_et=day.isoformat(),
                cutoff_utc=cutoff.isoformat(), recorded_at=recorded.isoformat(), elo=ELO,
                prior_fixed_offset=OFFSET, archive_sha256=sha256(archive_bytes).hexdigest(),
                season_results=len(current), previous_results_sources=evidence, preflight=plan, pairs=pairs)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('manifest', type=Path)
    cli.add_argument('day', type=date.fromisoformat)
    cli.add_argument('--archive', default=Path('data/maclar.parquet'), type=Path)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    result = record(args.directory, args.manifest, args.archive, args.day, lambda: datetime.now(UTC))
    with args.output.open('x', encoding='utf8') as fp:
        fp.write(json.dumps(result, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
