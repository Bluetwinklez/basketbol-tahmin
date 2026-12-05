"""Summarize paired matches and frozen diagnostic cohorts."""
import json
import numpy as np
import pandas as pd
from scripts.agent3_shots import OUT,BASE,read

def binary(g,col):
    y=(g.h+g.a>=3).to_numpy()
    p=g[col].to_numpy().clip(1e-15,1-1e-15)
    pick=p>=.5
    return dict(n=len(y),correct=int(sum(pick==y)),accuracy=float(np.mean(pick==y)),over=int(sum(pick)),
        under=int(sum(~pick)),brier=float(np.mean((p-y)**2)),loss=float(-np.log(np.where(y,p,1-p)).mean()))

def score(g):
    base=g.base_pick==g.y; alt=g.alt_pick==g.y
    return dict(n=len(g),reference=int(base.sum()),candidate=int(alt.sum()),fixed=int((~base&alt).sum()),
        broken=int((base&~alt).sum()),direction_fixed=int((~base&alt&(g.base_pick!=1)&(g.y!=1)).sum()),
        changes=int((g.base_pick!=g.alt_pick).sum()),missing_signal=int(g.x.isna().sum()),
        over25={c:binary(g,c) for c in ("over","over_candidate","majority")})

def bands(g):
    buckets=pd.cut(g.lh+g.la,[-np.inf,2,2.5,3,np.inf],right=False)
    rows=[]
    for b,x in g.groupby(buckets,observed=True):
        total=x.post_h+x.post_a
        rows.append(dict(bin=str(b),n=len(x),expected=(x.lh+x.la).mean(),actual=total.mean(),
            variance=total.var(ddof=0),expected_over=x.over.mean(),actual_over=(total>=3).mean()))
    return rows

def run():
    get=lambda n:pd.read_json(OUT/(n+".jsonl"),lines=True,convert_dates=False)
    f=get("predictions").merge(get("finals"),on=["sport","league","event_id"],validate="one_to_one")
    f["base_pick"]=f.p.map(np.argmax); f["alt_pick"]=f.q.map(np.argmax)
    f["month"]=f.day.str[:7]
    days=sorted(f.day.unique());mid=days[len(days)//2]
    result=dict(all=score(f),first_half=score(f[f.day<mid]),second_half=score(f[f.day>=mid]),split=mid,
        by_league={k:score(g) for k,g in f.groupby("league")},by_season={k:score(g) for k,g in f.groupby("season")},
        leave_month_out={m:score(f[f.month!=m]) for m in f.month.unique()},
        changed=f[f.base_pick!=f.alt_pick].to_dict("records"))
    live=get("live-diagnostic")
    live["correct"]=live.p.map(np.argmax)==live.post_y
    live["wrong_direction"]=(~live.correct)&(live.post_y!=1)
    live["lead"]=pd.cut(live.horizon_hours,[0,24,72,168,np.inf],right=False).astype(str)
    live["month"]=live.cutoff.str[:7]
    result["live_goal_bands"]={k:bands(g) for k,g in [("ALL",live),*live.groupby("league")]}
    eng=live[live.league.isin(["EN1","EN2"])]
    result["live_errors"]={}
    for key in ("model","season","month","lead","team"):
        e=eng if key!="team" else pd.concat([eng.assign(team=eng.home),eng.assign(team=eng.away)])
        result["live_errors"][key]=e.groupby(["league",key]).agg(n=("event_id","size"),correct=("correct","sum"),
            wrong_direction=("wrong_direction","sum")).reset_index().to_dict("records")
    dc=read(BASE/"archive-summary.json")["periods"]["2026-27"]["coefficients"]
    result["forward_dc"]=dict(coefficients=dc,source="5355dcc",new_matched=0,reference="football-opponent-v1",
        design=["1","lh+la-2.5","abs(lh-la)"],rule="Multiply draw probability by exp(dot(beta,design)), renormalize; stable top two in 1,X,2 order.")
    predfile=BASE/"predictions.jsonl.gz"
    import gzip
    print("exchange keys",list(json.loads(gzip.open(predfile).readline())))
    (OUT/"summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    for k in ("all","first_half","second_half","by_league"): print(k,result[k])

if __name__=="__main__":
    run()
