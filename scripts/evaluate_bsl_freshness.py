"""Read-only BSL study: compare a published archive with corroborated recent finals.

The capture is curated from the publisher's validated fixture and standings
responses. This script never writes to the archive, model or forecast ledger.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import fit_fold
from bbtahmin.ozellik import build_features
from bbtahmin.regional_model import load
from bbtahmin.veri.turkey import identity

LEAGUE = 'TR_BSL'
ARCHIVE = Path('data/competitions/TR_BSL.parquet')
CAPTURE = Path('docs/kanit/improvement/bsl-freshness/capture.json')


def aware(value):
    ts = pd.Timestamp(value)
    if pd.isna(ts) or ts.tzinfo is None:
        raise ValueError('Timestamp must be timezone-aware')
    return ts.tz_convert('UTC')


def scores(value):
    if not isinstance(value, list) or len(value) != 2 or any(type(n) is not int or n <= 0 for n in value):
        raise ValueError('Invalid final score')
    if value[0] == value[1]:
        raise ValueError('Tied BSL final')
    return tuple(value)


def team_pair(fact, known):
    home, away = fact['home'], fact['away']
    if home == away or not {home, away} <= known:
        raise ValueError('Invalid BSL team mapping')
    return home, away


def seas(ts):
    year = ts.year if ts.month >= 7 else ts.year - 1
    return f'{year}-{(year+1) % 100:02d}'


def study_inputs(archive, capture, known):
    observed = aware(capture['observed_at'])
    season = seas(observed)
    # A day-only final cannot establish same-day information availability.
    baseline = archive[archive['tarih_utc'] < observed.floor('D')].copy()
    prior = {}
    for r in baseline.itertuples():
        key = identity(r.ev, r.dep, r.tarih_utc)
        if key in prior:
            raise ValueError('Archive identity is not unique')
        prior[key] = (r.ev_skor, r.dep_skor)

    seen_ids, seen_keys, additions, queries = set(), set(), [], []
    matched = uncorroborated = 0
    for fact in capture['games']:
        gid = fact['provider_id']
        if not re.fullmatch(r'[0-9]+', gid) or gid in seen_ids:
            raise ValueError('Invalid or repeated round event ID')
        seen_ids.add(gid)
        home, away = team_pair(fact, known)
        utc = aware(fact['start_utc'])
        if seas(utc) != season:
            raise ValueError('Unexpected active season')
        game = dict(lig=LEAGUE, sezon=season, ev=home, dep=away, tarafsiz_saha=False)
        key = identity(home, away, utc)
        if key in seen_keys:
            raise ValueError('Ambiguous same-day BSL fixture identity')
        seen_keys.add(key)
        if fact['status'] == 'scheduled':
            if utc <= observed or key in prior or 'fixture_score' in fact or 'standings_score' in fact:
                raise ValueError('Invalid future query')
            queries.append(dict(game, mac_id=f'FRESHNESS_{gid}', tarih_utc=utc,
                                ev_skor=np.nan, dep_skor=np.nan))
        elif fact['status'] == 'final':
            if utc >= observed.floor('D'):
                raise ValueError('Final crosses the cutoff')
            score = scores(fact['fixture_score'])
            if 'standings_score' not in fact:
                uncorroborated += 1
                continue
            if score != scores(fact['standings_score']):
                raise ValueError('Current publisher views disagree')
            if key in prior:
                if prior[key] != score:
                    raise ValueError('Final conflicts with the tracked archive')
                matched += 1
                continue
            additions.append(dict(game, mac_id=key, tarih_utc=utc,
                                  ev_skor=score[0], dep_skor=score[1], provider_id=gid))
        else:
            raise ValueError('Unexpected BSL event state')
    if not queries:
        raise ValueError('No future fixtures to compare')
    return baseline, additions, queries, matched, uncorroborated


def predict_batch(history, queries):
    batch = pd.concat([history, pd.DataFrame(queries)], ignore_index=True)
    season = queries[0]['sezon']
    with threadpool_limits(limits=1):
        probs, _, _, selected = fit_fold(batch, build_features(batch), season)
    ids = batch.loc[batch.sezon == season, 'mac_id'].tolist()
    return selected['selected'], {q['mac_id']: float(probs[selected['selected']][ids.index(q['mac_id'])])
                                  for q in queries}


def run(capture):
    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    if digest != capture['archive_sha256']:
        raise ValueError('Use the exact archive revision from the study')
    archive = load(LEAGUE)
    known = set(json.loads(ARCHIVE.with_name('TR_BSL_teams.json').read_text(encoding='utf8')))
    baseline, additions, queries, matched, uncorroborated = study_inputs(archive, capture, known)
    ref_model, reference = predict_batch(baseline, queries)
    augmented = pd.concat([baseline, pd.DataFrame(additions)], ignore_index=True) if additions else baseline
    new_model, challenger = predict_batch(augmented, queries)
    if new_model != ref_model:
        raise ValueError('Model choice changed; cannot isolate archive freshness')
    pairs = []
    for q in sorted(queries, key=lambda r: (r['tarih_utc'], r['mac_id'])):
        a, b = reference[q['mac_id']], challenger[q['mac_id']]
        pairs.append(dict(provider_id=q['mac_id'].removeprefix('FRESHNESS_'),
                          home=q['ev'], away=q['dep'], start_utc=q['tarih_utc'].isoformat(),
                          reference_home=a, overlay_home=b, delta_pp=(100 * (b-a)),
                          winner_flip=bool((a >= .5) != (b >= .5))))
    return dict(observed_at=capture['observed_at'], archive_sha256=digest,
                model=ref_model, baseline_rows=len(baseline),
                added_provider_ids=[x['provider_id'] for x in additions], matched_finals=matched,
                skipped_uncorroborated_finals=uncorroborated, pairs=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, default=CAPTURE)
    args = parser.parse_args()
    print(json.dumps(run(json.loads(args.capture.read_text(encoding='utf8'))),
                     ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
