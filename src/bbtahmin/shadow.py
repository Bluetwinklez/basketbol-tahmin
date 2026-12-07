"""Append-only paired forward experiments, separate from original forecasts.

An experiment is versioned by its frozen policy and code. Changes start a new
cohort; past experiment records are still settled, never replaced or pooled.
"""
import hashlib
import json
import base64
import gzip
import importlib.metadata
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .experiment_metrics import metrics, paired, validate
from .prospective import canonical, prediction_fingerprint, prediction_source_paths
from .quality import timestamp

POLICY_SPEC = 'paired-forward-policy-v4'


def checksum(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def checked(record):
    payload=dict(record);expected=payload.pop('sha256',None)
    if checksum(payload)!=expected: raise ValueError('Shadow record hash mismatch')
    return record


def _has_score(prediction):
    return prediction.get('score_forecast') is not False


def forecast_path(directory,fixture):
    identity=('provider:'+str(fixture['provider_event_id']) if fixture.get('provider_event_id') else fixture['event_id'])
    return Path(directory)/'forecasts'/(checksum([fixture['league'],identity])+'.json')


def save_new(path,payload):
    record=dict(payload,sha256=checksum(payload));path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf8') as stream:
        json.dump(record,stream,ensure_ascii=False,indent=2,allow_nan=False)
    return record


def _snapshot_code_sha256(files):
    digest = hashlib.sha256()
    for name, raw in sorted(files.items()):
        digest.update(name.encode() + b'\0' + base64.b64decode(raw))
    return digest.hexdigest()


def register(root,policy,*,source_root=Path('.')):
    # Identity: policy + code + pinned numeric packages. The interpreter's patch version is
    # deliberately excluded (CI's unpinned 3.12.x moves on its own and would reset the cohort);
    # it is still recorded next to the code in source_snapshot.json.gz.
    runtime=dict(packages={p:importlib.metadata.version(p) for p in ('numpy','pandas','scipy','scikit-learn')})
    source_root = Path(source_root)
    code_hash = prediction_fingerprint(source_root)
    payload=dict(spec=POLICY_SPEC,policy=policy,prediction_code_sha256=code_hash,runtime=runtime)
    identity=checksum(payload);directory=Path(root)/'experiments'/identity
    target=directory/'protocol.json'
    if target.exists():
        saved=checked(json.loads(target.read_text(encoding='utf8')))
        # Policies may contain tuples before their first JSON round trip.
        # Compare the canonical representation used by the identity itself.
        if canonical({k:v for k,v in saved.items() if k!='sha256'})!=canonical(payload):
            raise ValueError('Experiment policy conflict')
    snapshot_path=directory/'source_snapshot.json.gz'
    encoded = None
    if not snapshot_path.exists():
        files = {p.relative_to(source_root).as_posix(): base64.b64encode(p.read_bytes()).decode('ascii')
                 for p in prediction_source_paths(source_root)}
        if _snapshot_code_sha256(files) != code_hash:
            raise ValueError('Prediction code changed during experiment registration')
        snapshot=dict(files=files,python=sys.version,packages=runtime['packages'])
        encoded=gzip.compress(canonical(snapshot),mtime=0)
    if not target.exists():
        save_new(target,payload)
    if encoded is not None:
        with snapshot_path.open('xb') as stream:stream.write(encoded)
    return directory,identity


def freeze(directory,identity,fixture,predictions,datasets,now=None):
    clock=timestamp(now or pd.Timestamp.now(tz='UTC'));start=timestamp(fixture['start_utc'])
    captured=timestamp(fixture['captured_at'])
    if not captured<=clock<start or clock-captured>pd.Timedelta(hours=24):
        raise ValueError('Fresh pregame fixture confirmation required')
    if fixture.get('status')!='scheduled' or fixture.get('home')==fixture.get('away'):
        raise ValueError('Distinct confirmed scheduled teams required')
    if not fixture.get('source_url','').startswith('https://'): raise ValueError('Fixture source required')
    if set(predictions)!={'reference','candidate'}: raise ValueError('Both paired variants required')
    for p in predictions.values():
        if p['class_labels'] not in (['home','away'],['home','draw','away']): raise ValueError('Unknown class order')
        validate([0],[p['probabilities']])
        if len(p['class_labels'])!=len(p['probabilities']): raise ValueError('Class order mismatch')
        if _has_score(p):
            if not np.isfinite([p['expected_home'],p['expected_away']]).all() or min(p['expected_home'],p['expected_away'])<0:
                raise ValueError('Finite nonnegative score expectations required')
        elif p['class_labels']!=['home','draw','away'] or any(k in p for k in ('expected_home','expected_away')):
            raise ValueError('Probability-only records require football classes and no score expectations')
        for key in ('league','home','away'):
            if p[key]!=fixture[key]: raise ValueError('Prediction fixture mismatch')
        if p['information_cutoff_utc']!=clock.isoformat(): raise ValueError('Prediction information cutoff mismatch')
        if type(p.get('eligible')) is not bool: raise ValueError('Explicit eligibility required')
    if predictions['reference']['class_labels']!=predictions['candidate']['class_labels']:
        raise ValueError('Paired class order mismatch')
    path=forecast_path(directory,fixture)
    if path.exists():
        original=checked(json.loads(path.read_text(encoding='utf8')))
        if original['fixture']!=fixture:
            # Fresh captures may change, but actual fixture identities may not.
            for key in ('league','home','away','start_utc'):
                if original['fixture'][key]!=fixture[key]: raise ValueError('Fixture changed; retain original pair for review')
        return original
    return save_new(path,dict(spec='paired-forward-forecast-v1',experiment_id=identity,
                             recorded_at_utc=clock.isoformat(),fixture=fixture,predictions=predictions,datasets=datasets))


def validate_final(record, result, clock, policy):
    """Return the verified start and final scores, before callers freeze evidence."""
    f = record['fixture']
    if result.get('status') != 'final':
        raise ValueError('Final status required')
    if any(result[k]!=f[k] for k in ('league','home','away')): raise ValueError('Final team identity mismatch')
    if f.get('provider_event_id') and result.get('provider_event_id') != f['provider_event_id']:
        raise ValueError('Final publisher identity mismatch')
    actual=timestamp(result['start_utc']);captured=timestamp(result['captured_at'])
    if not timestamp(record['recorded_at_utc'])<actual<captured<=clock:
        raise ValueError('Invalid pregame/final evidence timing')
    if abs(actual-timestamp(f['start_utc']))>pd.Timedelta(hours=6): raise ValueError('Rescheduled fixture requires review')
    lead=policy.get('utc_lead_days')
    if lead is not None and (actual.date()-timestamp(record['recorded_at_utc']).date()).days!=lead:
        raise ValueError('Actual kickoff no longer matches the frozen UTC-day horizon')
    if not result.get('source_url','').startswith('https://'): raise ValueError('Final source required')
    h,a=result['home_score'],result['away_score']
    if any(type(v) is not int or v<0 for v in (h,a)): raise ValueError('Integer final scores required')
    labels=record['predictions']['reference']['class_labels']
    if len(labels)==2 and (h==a or min(h,a)<=0): raise ValueError('Basketball final must be positive and non-tied')
    return actual, h, a, labels


def evaluate(directory,results,now=None,active=False):
    clock=timestamp(now or pd.Timestamp.now(tz='UTC'))
    protocol=checked(json.loads((Path(directory)/'protocol.json').read_text(encoding='utf8')))
    policy=protocol.get('policy',{})
    snapshot_path=Path(directory)/'source_snapshot.json.gz'
    snapshot_verified=False
    if snapshot_path.exists():
        snapshot=json.loads(gzip.decompress(snapshot_path.read_bytes()))
        # Verify the bytes frozen for this cohort, even after the allowlist changes.
        field = 'prediction_code_sha256' if 'prediction_code_sha256' in protocol else 'source_code_sha256'
        snapshot_verified = _snapshot_code_sha256(snapshot['files']) == protocol[field]
        if not snapshot_verified:raise ValueError('Frozen source snapshot fingerprint mismatch')
    indexed={}
    provider_index={}
    for result in results:
        key=(result['league'],result['event_id'])
        if key in indexed and result!=indexed[key]: raise ValueError('Ambiguous shadow final')
        indexed[key]=result
        if result.get('provider_event_id'):
            provider_key=(result['league'],result['provider_event_id'])
            old=provider_index.get(provider_key)
            if old and any(old.get(k)!=result.get(k) for k in ('home','away','start_utc','status','home_score','away_score')):
                raise ValueError('Ambiguous publisher final identity')
            provider_index[provider_key]=result
    rows=[];pending=0;rejected=[]
    for path in sorted((Path(directory)/'forecasts').glob('*.json')):
        record=checked(json.loads(path.read_text(encoding='utf8')));f=record['fixture']
        if record['experiment_id']!=protocol['sha256']: raise ValueError('Record belongs to another experiment')
        if timestamp(record['recorded_at_utc'])>clock: continue
        result=indexed.get((f['league'],f['event_id']))
        if result is None and f.get('provider_event_id'):result=provider_index.get((f['league'],f['provider_event_id']))
        if not result or result.get('status')!='final': pending+=1;continue
        try:
            actual,h,a,labels=validate_final(record,result,clock,policy)
            outcome='home' if h>a else 'away' if a>h else 'draw'
            for variant,p in record['predictions'].items():
                errors={}
                if _has_score(p):
                    total=p['expected_home']+p['expected_away'];margin=p['expected_home']-p['expected_away']
                    errors=dict(team_mae=(abs(p['expected_home']-h)+abs(p['expected_away']-a))/2,
                                total_mae=abs(total-h-a),margin_mae=abs(margin-h+a))
                rows.append(dict(event_id=f['event_id'],league=f['league'],day=actual.strftime('%Y-%m-%d'),
                                 variant=variant,y=labels.index(outcome),p=p['probabilities'],selected=p['eligible'],
                                 source_url=result['source_url'],record_sha256=record['sha256'],**errors))
        except ValueError as exc:
            rejected.append(dict(event_id=f['event_id'],reason=str(exc)));pending+=1
    groups=[]
    for code in sorted({r['league'] for r in rows}):
        group=[r for r in rows if r['league']==code]
        comparisons=paired(group,'reference','candidate')
        summary={v:dict(**metrics([r['y'] for r in group if r['variant']==v],
                                  [r['p'] for r in group if r['variant']==v],
                                  [r['selected'] for r in group if r['variant']==v]),
                        score_errors={k:float(np.mean([r[k] for r in group if r['variant']==v and k in r]))
                                      for k in ('team_mae','total_mae','margin_mae')
                                      if any(r['variant']==v and k in r for r in group)})
                 for v in ('reference','candidate')}
        changes=comparisons['changes'];enough=comparisons['games']>=100 and comparisons['day_blocks']>=20
        ordered_days=sorted({r['day'] for r in group});boundary=ordered_days[len(ordered_days)//2]
        stability=[]
        for later in (False,True):
            part=[r for r in group if (r['day']>=boundary)==later]
            if not part:continue
            check=paired(part,'reference','candidate',replicates=200)
            stability.append(dict(period='later' if later else 'earlier',games=check['games'],
                                  accuracy_delta=check['changes']['accuracy']['delta'],
                                  log_loss_delta=check['changes']['log_loss']['delta']))
        eligible=bool(policy.get('promotion_allowed',True) and active and snapshot_verified and enough and
                      changes['accuracy']['day_block_95_interval'][0]>0 and
                      changes['log_loss']['day_block_95_interval'][1]<0 and changes['brier']['delta']<=0 and
                      summary['candidate']['coverage']>=.9*summary['reference']['coverage'] and
                      summary['candidate']['selected']['games']>=20 and
                      len(stability)==2 and all(s['accuracy_delta']>=0 and s['log_loss_delta']<=0 for s in stability))
        groups.append(dict(league=code,summary=summary,paired=comparisons,
                           temporal_stability=stability,
                           promotion_review_eligible=eligible,production_promoted=False,
                           reason='Sample checkpoints plus paired uncertainty, losses and coverage; independent temporal stability review still required. No automatic promotion.'))
    return dict(spec='paired-forward-report-v1',checked_at_utc=clock.isoformat(),pending=pending,
                settled_games=len(rows)//2,rejected=rejected,leagues=groups,rows=rows,
                source_snapshot_verified=snapshot_verified,
                active_experiment=active,
                production_default_changed=False)
