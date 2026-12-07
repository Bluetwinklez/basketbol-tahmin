"""Isolate the calibration step using the original pinned per-game evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from bbtahmin.experiment_metrics import metrics, paired

BASELINE = Path('docs/kanit/improvement/regional-calibration-v1/summary.json')
RAW = 'uncalibrated_ensemble'
SIGMOID = 'calibrated_ensemble'


def compare(rows):
    seasons = sorted({r['season'] for r in rows})
    if not seasons:
        raise ValueError('No paired seasons')
    # Check every fixture and season, not just equal counts on two sides.
    groups = {name: {r['event_id']:r for r in rows if r['variant']==name}
              for name in ('reference', RAW, SIGMOID)}
    if any(len(group)!=sum(r['variant']==name for r in rows)
           for name,group in groups.items()):
        raise ValueError('Duplicate fixture/variant')
    for other in (RAW,SIGMOID):
        if groups['reference'].keys()!=groups[other].keys() or any(
                tuple(groups['reference'][key][k] for k in ('league','season','day','y'))!=
                tuple(groups[other][key][k] for k in ('league','season','day','y'))
                for key in groups['reference']):
            raise ValueError('Expected the same pinned fixtures and outcomes in every variant')

    def summary(part):
        scores = {}
        for name in groups:
            subset=[r for r in part if r['variant']==name]
            scores[name]=metrics([r['y'] for r in subset],[r['p'] for r in subset])['all']
        return dict(scores=scores,isolated_calibration=paired(part,RAW,SIGMOID),
                    raw_vs_selected_reference=paired(part,'reference',RAW))

    return dict(pooled=summary(rows),
                by_season={season:summary([r for r in rows if r['season']==season])
                           for season in seasons})


def evaluate_pinned(rows_file, reference_file, league):
    reference=json.loads(reference_file.read_text(encoding='utf8'))
    league_reference=next((r for r in reference['leagues'] if r['league']==league),None)
    if league_reference is None:
        raise ValueError('League not present in reference evidence')
    data=rows_file.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=league_reference['paired_rows_sha256']:
        raise ValueError('Paired evidence SHA-256 differs from the pinned report')
    rows=[json.loads(line) for line in data.splitlines()]
    if {r['league'] for r in rows}!={league}:
        raise ValueError('Evidence must contain only the requested league')
    report=compare(rows)
    if report['pooled']['scores']!=league_reference['summary'] or {
            season:result['scores'] for season,result in report['by_season'].items()
            }!=league_reference['by_season']:
        raise ValueError('Regenerated metrics do not match pinned baseline')
    return dict(league=league, paired_rows_sha256=digest,
                reference_report_sha256=hashlib.sha256(reference_file.read_bytes()).hexdigest(),
                archive_sha256=league_reference['archive_sha256'],
                brier_convention=reference['brier_convention'],
                evidence_kind='exploratory_retrospective',
                note='Equal-coverage subsets are each model’s top-confidence matches, not necessarily the same fixtures. All paired intervals use the identical complete cohort and bootstrap UTC days.',
                production_default_changed=False, **report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows',type=Path)
    parser.add_argument('--reference',type=Path,default=BASELINE)
    parser.add_argument('--league',default='TR_BSL')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=evaluate_pinned(args.rows,args.reference,args.league)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
