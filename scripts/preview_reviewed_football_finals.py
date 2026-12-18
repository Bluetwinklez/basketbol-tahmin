"""Read-only scored coverage preview for independently and officially corroborated finals."""

import argparse
import json
from math import isclose, isfinite, log
from pathlib import Path
from urllib.parse import urlparse

from scripts.audit_football_pending_finals import run as pending_audit

CLASSES = ('home', 'draw', 'away')
KEYS = ('event_id', 'league', 'home', 'away', 'start_utc', 'score')
HOSTS = {
    'DE1': {'datencenter.dfb.de'},
    'FR1': {'www.fclorient.bzh', 'www.staderennais.com'},
    'TR1': {'www.tff.org'},
}


def review(candidates, official, load_forecast):
    pending = {row['event_id']: row for row in candidates}
    if len(pending) != len(candidates):
        raise ValueError('Duplicate pending ID')
    results = []
    used = set()
    for evidence in official:
        event_id = evidence['event_id']
        row = pending.get(event_id)
        url = urlparse(evidence['official_url'])
        if (event_id in used or row is None or any(row[k] != evidence[k] for k in KEYS)
                or url.scheme != 'https' or url.netloc not in HOSTS.get(row['league'], set())):
            raise ValueError(f'Unmatched, duplicate or unsupported official receipt: {event_id}')
        used.add(event_id)
        frozen = load_forecast(event_id)
        if frozen['payload_sha256'] != row['forecast_sha256']:
            raise ValueError('Frozen forecast differs from pending audit')
        probabilities = frozen['prediction']['probabilities']
        if (set(probabilities) != set(CLASSES)
                or not all(isfinite(p) and 0 <= p <= 1 for p in probabilities.values())
                or not isclose(sum(probabilities.values()), 1, abs_tol=1e-12)):
            raise ValueError('Invalid 1X2 probabilities')
        h, a = row['score']
        actual = 'home' if h > a else 'away' if h < a else 'draw'
        pick = max(CLASSES, key=probabilities.__getitem__)
        results.append(dict(row, official_url=evidence['official_url'], pick=pick, actual=actual,
                            correct=actual == pick,
                            brier=sum((probabilities[c] - (c == actual)) ** 2 for c in CLASSES),
                            log_loss=-log(max(probabilities[actual], 1e-15))))
    return results


def metrics(rows, base=None):
    base = base or {'n': 0, 'accuracy': 0, 'brier': 0, 'log_loss': 0}
    n = base['n']
    total = n + len(rows)
    correct = round(n * base['accuracy']) + sum(r['correct'] for r in rows)
    return dict(n=total, correct=correct, accuracy=correct / total,
                **{k: (base[k] * n + sum(r[k] for r in rows)) / total for k in ('brier', 'log_loss')})


def run(root, official):
    def read(path):
        return json.loads(path.read_bytes())
    pending = pending_audit(root)
    rows = review(pending['rows'], read(official),
                  lambda event: read(root / 'data/football_ledger/forecasts' / (event + '.json')))
    board = read(root / 'docs/kanit/live_scorecard/scorecard.json')['sports']['football']
    if not rows or board['cutoff_utc'] != pending['cutoff']:
        raise ValueError('Missing evidence or mismatched live cutoff')
    leagues = {}
    for league in sorted({r['league'] for r in rows}):
        selection = [r for r in rows if r['league'] == league]
        base = board['leagues'][league]['model']
        leagues[league] = dict(live=base, added=metrics(selection), hypothetical=metrics(selection, base))
    base = board['total']['model']
    return dict(spec='reviewed-frozen-final-coverage-preview-v1', cutoff=pending['cutoff'],
                rows=rows, leagues=leagues, live=base, added=metrics(rows), hypothetical=metrics(rows, base),
                note='Coverage-only; not a live scorecard or a new forecast.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('official', type=Path)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.official), indent=2, allow_nan=False))
