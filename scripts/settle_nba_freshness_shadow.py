"""Score only the two frozen NBA freshness comparisons, against two final sources."""
import argparse
from datetime import date
from hashlib import sha256
import json
from math import log, log1p
from pathlib import Path
from statistics import mean

import pandas as pd

from bbtahmin.quality import timestamp
from bbtahmin.veri.nba_schedule import ESPN, parse_espn
from scripts.audit_nba_freshness import SEMIS, digest, official

DAY = date(2026, 12, 8)
ESPN_URL = f'{ESPN}?dates={DAY:%Y%m%d}'
NBA_URL = f'https://www.nba.com/games?date={DAY}'
OFFICIAL_IDS = {'401937079': '0022601229', '401937080': '0022601230'}
FROZEN_SHA = '210527a806def6810587317c29b3f9d5ffa569d400eb59c1652d4c16d4a89d0d'
FROZEN = 'docs/kanit/improvement/nba-input-freshness/20261208T075436Z.json'


def score(prediction, hs, vs):
    p = prediction['ev_kazanir']
    home_win = hs > vs
    q = min(1-1e-15, max(1e-15, p))
    return dict(
        accuracy=int((p >= .5) == home_win),
        brier=(p - home_win)**2,
        log_loss=-(log(q) if home_win else log1p(-q)),
        home_abs_error=abs(prediction['ev_skor'] - hs),
        away_abs_error=abs(prediction['dep_skor'] - vs),
        margin_abs_error=abs(prediction['fark'] - (hs - vs)),
        total_abs_error=abs(prediction['toplam'] - (hs + vs)),
    )


def settle(frozen, espn_path, nba_path, espn_captured, nba_captured, clock):
    # Path.read_text normalizes LF/CRLF for Windows checkouts of the tracked receipt.
    text = frozen.read_text(encoding='utf8')
    if sha256(text.encode('utf8')).hexdigest() != FROZEN_SHA:
        raise ValueError('Frozen forecast receipt does not match the pretip record')
    shadow = json.loads(text)['semifinal_shadow']
    recorded = timestamp(shadow['recorded_at'])
    es_time, nba_time = timestamp(espn_captured), timestamp(nba_captured)
    if not (recorded < min(es_time, nba_time) <= max(es_time, nba_time) <= clock):
        raise ValueError('Final-source capture times out of order')
    raw = json.loads(espn_path.read_text(encoding='utf8'))
    _, results = parse_espn(raw, es_time, ESPN_URL)
    espn = {r['event_id']: r for r in results if r['event_id'] in SEMIS}
    if set(espn) != SEMIS.keys():
        raise ValueError('Both exact ESPN finals are required')
    _, rows = official(nba_path, DAY)
    nba = {row[0]: row for row in rows}
    if len(nba) != len(rows) or set(nba) != set(OFFICIAL_IDS.values()):
        raise ValueError('Both exact official NBA finals are required')
    games = []
    for game in shadow['games']:
        eid = game['event_id']
        h, a, start = SEMIS[eid]
        tip = timestamp(start)
        result = espn[eid]
        nh, na, hs, vs, nba_tip, ended, neutral = nba[OFFICIAL_IDS[eid]][1:]
        competition = next(e for e in raw['events'] if e['id'] == eid)['competitions'][0]
        if any(identity != (h, a, tip) for identity in (
            (game['home'], game['away'], timestamp(game['tip'])),
            (result['home'], result['away'], timestamp(result['start_utc'])),
            (nh, na, nba_tip),
        )) or neutral is not False or competition.get('neutralSite') is not False:
            raise ValueError(f'Team, venue or scheduled time disagreement: {eid}')
        if not recorded < tip < ended <= min(es_time, nba_time):
            raise ValueError(f'Timestamps do not establish a completed future result: {eid}')
        if (type(hs) is not int or type(vs) is not int or min(hs, vs) <= 0 or hs == vs
                or (hs, vs) != (result['home_score'], result['away_score'])):
            raise ValueError(f'Final score disagreement or invalid score: {eid}')
        games.append(dict(event_id=eid, nba_id=OFFICIAL_IDS[eid], tip=start, end_utc=ended.isoformat(),
                          home=h, away=a, home_score=hs, away_score=vs, model=game['model'],
                          **{key: score(game[key], hs, vs) for key in ('baseline', 'candidate')}))
    averages = {arm: {key: mean(row[arm][key] for row in games) for key in games[0][arm]}
                for arm in ('baseline', 'candidate')}
    return dict(
        scope='prospective NBA freshness shadow only', frozen_receipt_lf_sha256=FROZEN_SHA,
        recorded_at=recorded.isoformat(), games=games, summary=averages,
        sources=[dict(url=url, captured_at=time.isoformat(), sha256=digest(path)) for url, time, path in (
            (ESPN_URL, es_time, espn_path), (NBA_URL, nba_time, nba_path),
        )],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('espn_board', type=Path)
    parser.add_argument('nba_calendar', type=Path)
    parser.add_argument('--espn-captured', required=True)
    parser.add_argument('--nba-captured', required=True)
    parser.add_argument('--frozen', type=Path, default=Path(FROZEN))
    args = parser.parse_args()
    report = settle(args.frozen, args.espn_board, args.nba_calendar, args.espn_captured,
                    args.nba_captured, pd.Timestamp.now(tz='UTC'))
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
