"""Read-only scoring of the preregistered #204 NBA subset against corroborated finals."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import log
from pathlib import Path
import re

PUBLISHED = datetime.fromisoformat('2026-12-17T04:55:24+00:00')
MANIFEST = 'a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c'


def clock(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None:
        raise ValueError('Missing timestamp offset')
    return t


def cohort(manifest):
    p = dict(manifest)
    supplied = p.pop('payload_sha256')
    encoded = json.dumps(p, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    if supplied != MANIFEST or sha256(encoded).hexdigest() != supplied:
        raise ValueError('Unexpected preregistered manifest')
    return {(r['league'], r['event_id']): r for r in p['rows']}


def match_pair(row, fact):
    if fact['status'] != 'final':
        return False
    if any(row[k] != fact[k] for k in ('event_id', 'home', 'away', 'league')):
        raise ValueError('Exact paired identity mismatch')
    if not re.fullmatch(r'002\d{7}', fact['nba_id']):
        raise ValueError('Invalid official NBA identity')
    if clock(row['scheduled_tip_utc']) != clock(fact['scheduled_tip_utc']):
        raise ValueError('Scheduled date mismatch')
    start, end, capture = (clock(fact[k]) for k in ('actual_tip_utc', 'actual_end_utc', 'captured_utc'))
    if not clock(row['reference_frozen_at']) < PUBLISHED < start < end <= capture:
        raise ValueError('No valid pregame/final timestamp chain')
    hs, away = fact['score']
    if type(hs) is not int or type(away) is not int or min(hs, away) <= 0 or hs == away:
        raise ValueError('Invalid final score')
    return True


def report(manifest, facts):
    rows = cohort(manifest)
    checked = {}
    scored = []
    for fact in facts:
        key = ('NBA', fact['event_id'])
        if key in checked or key not in rows:
            raise ValueError('Duplicate or out-of-cohort final')
        row = rows[key]
        checked[key] = fact['status']
        if match_pair(row, fact):
            scored.append(dict(fact, reference_home=row['reference_home'], candidate_home=row['candidate_home'],
                               actual_home_won=fact['score'][0] > fact['score'][1]))
    n = len(scored)

    def metrics(key):
        if not n:
            return dict(n=0, correct=0, brier=None, log_loss=None)
        return dict(n=n, correct=sum((r[key] >= .5) == r['actual_home_won'] for r in scored),
                    brier=sum((r[key] - r['actual_home_won']) ** 2 for r in scored) / n,
                    log_loss=-sum(log(max(1e-15, r[key] if r['actual_home_won'] else 1 - r[key]))
                                  for r in scored) / n)

    return dict(spec='preregistered-nba-venue-paired-progress-v1', manifest_sha256=MANIFEST,
                source_cohort=len(rows), scored=scored, withheld=len(checked)-n, not_reviewed=len(rows)-len(checked),
                reference=metrics('reference_home'), candidate=metrics('candidate_home'),
                status='research_only_no_live_score_or_model_change')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('facts', type=Path)
    args = parser.parse_args()
    print(json.dumps(report(json.loads(args.manifest.read_bytes()), json.loads(args.facts.read_bytes())),
                     indent=2, allow_nan=False))
