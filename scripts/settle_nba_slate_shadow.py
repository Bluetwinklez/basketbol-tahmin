"""Score the exact frozen December 10 ET NBA shadow after all official finals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

import pandas as pd

from bbtahmin.quality import timestamp
from scripts.audit_nba_freshness import ESPN, dated_finals, digest, official
from scripts.record_nba_slate_shadow import COUNT, DAY
from scripts.settle_nba_freshness_shadow import score

DIRECTORY = Path('docs/kanit/improvement/nba-slate-shadow')
RECEIPT = DIRECTORY / '20261210-et-pregame.json'
FROZEN_SHA = '1d17ddf772f3a7fbd541770bd6de0b880b09108c4eae252a3d39cccf77b388b3'
ESPN_URL = f'{ESPN}?dates={DAY:%Y%m%d}'
NBA_URL = f'https://www.nba.com/games?date={DAY}'


def score_cohort(games, espn, official_rows, recorded, earliest_capture):
    """Reject any missing, extra, or mismatched match before returning metrics."""
    nba_ids = {g['nba_id'] for g in games}
    espn_ids = {g['event_id'] for g in games}
    official_by_id = {row[0]: row for row in official_rows}
    espn_by_id = {row['source_event_id']: row for row in espn.values()}
    if (not games or len(nba_ids) != len(games) or len(espn_ids) != len(games)
            or len(official_by_id) != len(official_rows)
            or len(espn_by_id) != len(espn)
            or set(official_by_id) != nba_ids or set(espn_by_id) != espn_ids):
        raise ValueError('Exact complete NBA and ESPN final cohorts required')
    results = []
    for game in games:
        eid, gid = game['event_id'], game['nba_id']
        reference = espn_by_id[eid]
        _, home, away, hs, vs, tip, ended, neutral = official_by_id[gid]
        expected = (game['home'], game['away'], timestamp(game['tip']))
        if ((home, away, tip) != expected
                or (reference['ev'], reference['dep'], reference['tarih_utc']) != expected
                or neutral is not False or reference['tarafsiz_saha'] is not False):
            raise ValueError(f'Fixture team, time, or venue mismatch: {eid}/{gid}')
        if not recorded < tip < ended <= earliest_capture:
            raise ValueError(f'Missing or inconsistent official end time: {gid}')
        if (type(hs) is not int or type(vs) is not int or min(hs, vs) <= 0 or hs == vs
                or (hs, vs) != (reference['ev_skor'], reference['dep_skor'])):
            raise ValueError(f'Invalid or contradictory final score: {eid}/{gid}')
        results.append(dict(event_id=eid, nba_id=gid, home=home, away=away, tip=tip.isoformat(),
                            end_utc=ended.isoformat(), home_score=hs, away_score=vs,
                            **{arm: score(game[arm], hs, vs) for arm in ('baseline', 'candidate')}))
    summary = {}
    for arm in ('baseline', 'candidate'):
        scores = [r[arm] for r in results]
        summary[arm] = dict(correct=sum(x['accuracy'] for x in scores),
                            **{m: mean(x[m] for x in scores) for m in scores[0]})
    return results, summary


def settle(frozen, espn_path, nba_path, espn_captured, nba_captured, clock):
    # Normalize Windows checkouts in the same way as the existing semifinal scorer.
    text = frozen.read_text(encoding='utf8')
    actual_hash = sha256(text.encode('utf8')).hexdigest()
    if actual_hash != FROZEN_SHA:
        raise ValueError('Frozen slate receipt does not match the pretip SHA-256')
    snapshot = json.loads(text)
    games = snapshot['games']
    if snapshot['research_only'] is not True or len(games) != COUNT:
        raise ValueError('Unexpected research cohort')
    recorded = timestamp(snapshot['recorded_at'])
    es, nb = map(timestamp, (espn_captured, nba_captured))
    if not recorded < min(es, nb) <= max(es, nb) <= clock:
        raise ValueError('Final capture timestamps out of order')
    if max(timestamp(g['tip']) for g in games) >= min(es, nb):
        raise ValueError('Slate has not passed all scheduled tip times')
    _, nba = official(nba_path, DAY)
    espn = dated_finals(json.loads(espn_path.read_text(encoding='utf8')), DAY, COUNT, es, clock)
    results, summary = score_cohort(games, espn, nba, recorded, min(es, nb))
    return dict(scope='prospective NBA freshness shadow, exact fixed cohort', games=results,
                frozen_receipt_lf_sha256=actual_hash, recorded_at=recorded.isoformat(),
                game_count=len(results), summary=summary, sources=[
                    dict(url=url, captured_at=t.isoformat(), sha256=digest(p))
                    for url, t, p in ((ESPN_URL, es, espn_path), (NBA_URL, nb, nba_path))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('espn_board', type=Path)
    parser.add_argument('nba_board', type=Path)
    parser.add_argument('--espn-captured', required=True)
    parser.add_argument('--nba-captured', required=True)
    args = parser.parse_args()
    outcome = settle(RECEIPT, args.espn_board, args.nba_board, args.espn_captured, args.nba_captured,
                     pd.Timestamp.now(tz='UTC'))
    print(json.dumps(outcome, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
