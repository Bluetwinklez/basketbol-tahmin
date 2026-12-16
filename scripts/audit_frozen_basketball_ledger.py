"""Audit an already-frozen basketball cohort without updating the live scorecard."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean
import subprocess

from bbtahmin.prospective import settle
from bbtahmin.quality import timestamp


def check_cohort(records, finals, published_at, checked_at, league):
    """Use only forecast probabilities in the production ledger, not shadow forecasts."""
    results = {f['event_id']: f for f in finals}
    if not records or len(results) != len(finals) or set(records) != set(results):
        raise ValueError('Complete one-to-one frozen forecast/final cohort required')
    published, checked = map(timestamp, (published_at, checked_at))
    rows = []
    for eid, f in sorted(results.items(), key=lambda pair: (pair[1]['start_utc'], pair[0])):
        record = records[eid]
        games = record['forecasts']
        if len(games) != 1 or games[0]['fixture']['event_id'] != eid:
            raise ValueError('Expected a unique production freeze for the event')
        fixture = games[0]['fixture']
        start, capture, frozen = map(timestamp, (
            f['start_utc'], f['captured_at'], record['recorded_at_utc']))
        end = timestamp(f['end_utc']) if f.get('end_utc') else None
        if (not frozen <= published < start < capture <= checked
                or (league == 'NBA' and end is None)
                or (end is not None and not start < end <= capture)):
            raise ValueError('Missing pregame publication or valid official final chronology')
        if league not in {'NBA', 'TR_BSL'} or f['league'] != league or f['status'] != 'final':
            raise ValueError('Unexpected league or status')
        if league == 'NBA' and f.get('neutral') is not False:
            raise ValueError('Unexpected NBA venue')
        if timestamp(fixture['start_utc']) != start:
            raise ValueError('Exact frozen start required in this audit')
        scored = settle(record, [f], now=checked)['games'][0]
        p = games[0]['prediction']['ev_kazanir']
        rows.append(dict(event_id=eid, official_id=f['official_id'], home=f['home'], away=f['away'],
                         tip=start.isoformat(), end=end.isoformat() if end is not None else None, frozen_at=frozen.isoformat(),
                         forecast_sha256=record['payload_sha256'], home_probability=p,
                         home_score=scored['actual_home'], away_score=scored['actual_away'],
                         correct=scored['winner_correct'], brier=scored['brier'],
                         log_loss=scored['log_loss']))
    return dict(games=rows, games_count=len(rows), correct=sum(g['correct'] for g in rows),
                **{key: mean(g[key] for g in rows) for key in ('brier', 'log_loss')},
                accuracy=mean(g['correct'] for g in rows))


def audit(root, evidence):
    finals, league = evidence['finals'], evidence['league']
    if len(finals) != evidence['expected_count'] or len({f['official_id'] for f in finals}) != len(finals):
        raise ValueError('Incomplete official cohort or duplicate official IDs')
    anchor = evidence['published_commit']
    records = {}
    for f in finals:
        eid = f['event_id']
        key = hashlib.sha256(f'{league}:{eid}'.encode()).hexdigest()
        name = f'data/basketball_ledger/forecasts/{key}.json'
        path = root / name
        old = subprocess.check_output(['git', '-C', str(root), 'show', f'{anchor}:{name}'])
        if path.read_bytes() != old:
            raise ValueError(f'Frozen bytes changed after the observed pregame commit: {eid}')
        records[eid] = json.loads(old)
    result = check_cohort(records, finals, evidence['published_at'], evidence['checked_at'], league)
    return dict(league=league, production_ledger_audit=result, evidence=evidence['proof_links'],
                published_commit=anchor, published_at=evidence['published_at'],
                checked_at=evidence['checked_at'],
                scope='Only pregame production-ledger forecasts; official dual-source final facts. No writes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    options = parser.parse_args()
    evidence = json.loads(options.evidence.read_text(encoding='utf8'))
    print(json.dumps(audit(options.root, evidence), indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
