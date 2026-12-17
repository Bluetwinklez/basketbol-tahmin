"""Compare regularized probability calibration to the existing regional policy."""
import argparse
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import fit_fold
from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.data import write_json
from bbtahmin.ozellik import build_features
from bbtahmin.regional_model import CODES, load


def evaluate(code, games, seasons):
    if set(games.lig) != {code} or games.mac_id.duplicated().any():
        raise ValueError('Unique canonical games of one league required')
    games=games.sort_values(['tarih_utc','mac_id']).reset_index(drop=True)
    feature_matrix=build_features(games)
    rows=[]; folds=[]; skipped=[]
    names=('reference','uncalibrated_ensemble','calibrated_ensemble')
    for season in seasons:
        target=games.loc[games.sezon==season]
        prior=games.loc[games.sezon<season]
        if target.empty or prior.empty:
            skipped.append(dict(season=season,reason='Target season or preceding data missing'))
            continue
        cutoff=target.tarih_utc.min().floor('D')
        if prior.tarih_utc.max()>=cutoff:
            raise ValueError('Preceding-season rows overlap the held-out target dates')
        try:
            p,_,_,info=fit_fold(games,feature_matrix,season,calibration_challenger=True)
        except ValueError as exc:
            skipped.append(dict(season=season,reason=str(exc)))
            continue
        folds.append(dict(test_first_day_utc=cutoff.isoformat(),
                          latest_training_observation=prior.tarih_utc.max().isoformat(),**info))
        vectors=(p[info['selected']],p['ensemble'],p['calibrated_ensemble'])
        for index, row in enumerate(target.itertuples()):
            for name,vector in zip(names,vectors,strict=True):
                probability=float(vector[index])
                rows.append(dict(event_id=row.mac_id,day=row.tarih_utc.strftime('%Y-%m-%d'),
                                 league=code,season=season,y=int(row.ev_skor>row.dep_skor),
                                 variant=name,p=[1.-probability,probability]))
    def summary(observations):
        return {variant:metrics([r['y'] for r in group],[r['p'] for r in group])['all']
                for variant in names if (group:=[r for r in observations if r['variant']==variant])}
    return dict(league=code,folds=folds,skipped=skipped,summary=summary(rows),
                by_season={s:summary([r for r in rows if r['season']==s]) for s in seasons},
                paired=paired(rows,'reference','calibrated_ensemble') if rows else None, rows=rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--leagues',nargs='+',choices=CODES,default=CODES)
    parser.add_argument('--seasons',nargs='+',default=['2024-25','2025-26'])
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if len(set(args.seasons))!=len(args.seasons) or len(set(args.leagues))!=len(args.leagues):
        parser.error('Use each league and target season once')
    output=args.output
    output.mkdir(parents=True,exist_ok=True)
    report=dict(evidence_kind='exploratory_retrospective',production_default_changed=False,
        method='League-specific historical season holdout; same fixtures; sigmoid fit on first UTC-day half of preceding validation season. Predictions use earlier UTC days only.',
        brier_convention='Sum over both classes, twice the one-probability binary Brier.',
        limits='Observed historical rows only. Source availability before kickoff was not independently observed; no claim about future accuracy or untuned holdout.',
        seasons=args.seasons,leagues=[],
        runtime={'python':platform.python_version(),**{p:version(p) for p in ('pandas','numpy','scikit-learn','pyarrow')}})
    with threadpool_limits(limits=1):
        for code in args.leagues:
            path=Path(f'data/competitions/{code}.parquet')
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            evidence=evaluate(code,load(code),args.seasons)
            if digest!=hashlib.sha256(path.read_bytes()).hexdigest():
                raise ValueError(f'{code} archive changed while evaluating')
            rows=evidence.pop('rows')
            rows_path=output/f'{code}.jsonl'
            rows_path.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows),
                                               encoding='utf8')
            evidence['archive_sha256']=digest
            evidence['paired_rows_sha256']=hashlib.sha256(rows_path.read_bytes()).hexdigest()
            report['leagues'].append(evidence)
            print(code,evidence['summary'],flush=True)
    aggregate={}
    for name in ('reference','uncalibrated_ensemble','calibrated_ensemble'):
        groups=[l['summary'][name] for l in report['leagues'] if name in l['summary']]
        n=sum(row['games'] for row in groups)
        if n:
            aggregate[name]=dict(games=n,**{key:sum(row['games']*row[key] for row in groups)/n
                            for key in ('accuracy','brier','log_loss')})
    report['pooled']=aggregate
    write_json(output/'summary.json',report)


if __name__=='__main__':
    main()
