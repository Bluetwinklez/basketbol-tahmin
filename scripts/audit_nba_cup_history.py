"""Read-only, paired NBA archive sensitivity; no forecasts or model promotion."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.ozellik import build_features

# Exact historical ESPN championship events, verified on the dated scoreboards.
# Event ID, archive ID, season, UTC tip, designated teams, final score.
CUP_FINALS = (
    (401607495, 'NBA_202312090LAL', '2023-24', '2023-12-10T01:30Z', 'LAL', 'IND', 123, 109),
    (401734908, 'NBA_202412170OKC', '2024-25', '2024-12-18T01:30Z', 'OKC', 'MIL', 81, 97),
    (401809839, 'NBA_202512160NYK', '2025-26', '2025-12-17T01:30Z', 'NYK', 'SAS', 124, 113),
)
ELO = dict(k=20, advantage=50, shrink=.25, alpha=.2, mov=True)


def verified_finals(games, context, manifest=CUP_FINALS):
    for event, key, season, tip, home, away, hs, aps in manifest:
        meta = context[context['game_id'].eq(event) | context['mac_id'].eq(key)]
        row = games[games['mac_id'].eq(key)]
        if len(meta) != 1 or len(row) != 1:
            raise ValueError(f'Missing or ambiguous Cup final: {event}')
        c, g = meta.iloc[0], row.iloc[0]
        if ((c.game_id, c.mac_id, pd.Timestamp(c.date)) != (event, key, pd.Timestamp(tip))
                or c.season_type != 2 or pd.isna(c.neutral_site) or not bool(c.neutral_site)
                or (g.sezon, g.tarih_utc, g.ev, g.dep, g.ev_skor, g.dep_skor)
                != (season, pd.Timestamp(tip), home, away, hs, aps)
                or pd.isna(g.tarafsiz_saha) or not bool(g.tarafsiz_saha)):
            raise ValueError(f'Conflicting championship identity: {event}')
    return {item[1] for item in manifest}


def paired(games, test_ids, cup_ids):
    full = build_features(games, **ELO).set_index('mac_id')['elo_p']
    without = build_features(games[~games.mac_id.isin(cup_ids)], **ELO).set_index('mac_id')['elo_p']
    if any(key in cup_ids for key in test_ids):
        raise ValueError('Cup championship cannot enter the regular-season test set')
    index = games.set_index('mac_id').loc[list(test_ids)]
    y = (index.ev_skor > index.dep_skor).astype(int)
    return pd.DataFrame(dict(season=index.sezon, actual=y,
                             full=full.loc[index.index], without=without.loc[index.index]))


def metrics(y, p):
    q = np.clip(p.to_numpy(), 1e-15, 1-1e-15)
    y = y.to_numpy()
    return dict(accuracy=float(np.mean((q >= .5) == y)), brier=float(np.mean((q-y)**2)),
                log_loss=float(-np.mean(y*np.log(q)+(1-y)*np.log1p(-q))))


def summarize(pair):
    return dict(games=len(pair), full=metrics(pair.actual, pair.full),
                without=metrics(pair.actual, pair.without),
                winner_flips=int(((pair.full >= .5) != (pair.without >= .5)).sum()),
                largest_change_pp=float((pair.full-pair.without).abs().max()*100))


def run(archive, context):
    games = pd.read_parquet(archive).query("lig == 'NBA'").copy()
    meta = pd.read_parquet(context)
    cup_ids = verified_finals(games, meta)
    seasons = {row[2] for row in CUP_FINALS}
    regular = games.merge(meta.loc[meta.season_type.eq(2), ['mac_id']], on='mac_id',
                          validate='one_to_one')
    regular = regular[regular.sezon.isin(seasons) & ~regular.mac_id.isin(cup_ids)]
    counts = regular.groupby('sezon').size().to_dict()
    if counts != dict.fromkeys(seasons, 1230):
        raise ValueError(f'Unexpected regular-season coverage: {counts}')
    pair = paired(games, regular.mac_id.tolist(), cup_ids)
    return dict(spec='nba-cup-archive-sensitivity-v1',
                input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in (archive, context)},
                archived_classification={r.mac_id: r.asama for r in games.itertuples()
                                         if r.mac_id in cup_ids},
                model='Fixed chronological MOV Elo; intervention is championship updates only',
                parameters=ELO, brier='binary mean squared error', combined=summarize(pair),
                seasons={str(season): summarize(part) for season, part in pair.groupby('season')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=Path('data/maclar.parquet'))
    parser.add_argument('--context', type=Path, default=Path('data/nba_mac_baglami.parquet'))
    args = parser.parse_args()
    print(json.dumps(run(args.archive, args.context), indent=2, sort_keys=True))
