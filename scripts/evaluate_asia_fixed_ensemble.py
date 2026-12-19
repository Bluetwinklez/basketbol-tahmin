"""Research only: compare the selected Asian-league learner with a fixed equal ensemble.

The production policy picks one learner per season by log loss on half of the
preceding season. This script replays the existing walk-forward folds and asks
whether always using the equal ensemble would have done better on the same
fixtures. It changes no forecast, model or default.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import pandas as pd

from bbtahmin import asia_model as model
from bbtahmin.evaluation import metrics, paired
from bbtahmin.prospective import prediction_fingerprint

REFERENCE = 'selected_policy'
CANDIDATE = 'ensemble'


def compare(records):
    """Paired selected-policy versus ensemble comparison on one league's folds."""
    def variant(name):
        part = records[records.variant == name]
        return pd.DataFrame(dict(mac_id=part.mac_id.to_numpy(), y=part.y.to_numpy(), p=part.p.to_numpy(),
                                 day=pd.to_datetime(part.tarih_utc, utc=True).dt.floor('D').to_numpy()))
    reference, candidate = variant(REFERENCE), variant(CANDIDATE)
    return dict(reference=metrics(reference.y, reference.p), candidate=metrics(candidate.y, candidate.p),
                paired=paired(reference, candidate),
                seasons=sorted(records.sezon.unique().tolist()))


def run(codes, output):
    paths = {code: Path(f'data/asia/{code}.parquet') for code in codes}
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()}
    code_hash = prediction_fingerprint()
    leagues, skipped = {}, {}
    pooled = []
    for code in codes:
        records, folds, skip = model.walk_forward(code)
        if records.empty:
            skipped[code] = skip
            continue
        leagues[code] = dict(compare(records), selected=[(f['season'], f['selected']) for f in folds])
        pooled.append(records.assign(mac_id=records.mac_id.astype(str)))
    if code_hash != prediction_fingerprint() or any(
            hashlib.sha256(Path(p).read_bytes()).hexdigest() != h for p, h in hashes.items()):
        raise ValueError('Evaluation data or code changed during the run')
    report = dict(
        spec='asia-fixed-ensemble-research-v1',
        reference=REFERENCE, candidate=CANDIDATE,
        pooled=compare(pd.concat(pooled, ignore_index=True)) if pooled else None,
        leagues=leagues, skipped=skipped, inputs=hashes, prediction_code_sha256=code_hash,
        packages={n: importlib.metadata.version(n) for n in ('numpy', 'pandas', 'scipy', 'scikit-learn')},
        note='Research only, not a promotion. Retrospective walk-forward folds; historical publication times are unknown. '
             'Candidate minus reference; lower log loss and Brier are better. Day-block intervals are exploratory.')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ligler', nargs='+', choices=model.CODES)
    parser.add_argument('--cikti', type=Path, default=Path('docs/kanit/improvement/asia-fixed-ensemble.json'))
    args = parser.parse_args()
    codes = args.ligler or [c for c in model.CODES if Path(f'data/asia/{c}.parquet').exists()]
    report = run(codes, args.cikti)
    for name, item in [('pooled', report['pooled']), *report['leagues'].items()]:
        if item is None:
            continue
        change = item['paired']['changes']['log_loss']
        print(f"{name}: n={item['paired']['n']} log loss {item['reference']['log_loss']:.4f} -> "
              f"{item['candidate']['log_loss']:.4f} (delta {change['delta']:+.4f}, "
              f"95% {change['day_block_95_interval'][0]:+.4f}..{change['day_block_95_interval'][1]:+.4f})")


if __name__ == '__main__':
    main()
