"""Paired outcomes, day-block inference and pregame diagnostics."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scripts.agent2_archive import OUT, PROTOCOL, load
from scripts.agent2_frozen import rows


def paired(frame):
    p, q, y = frame.p, frame.candidate_p, frame.y
    ok, alt = (p >= .5) == y, (q >= .5) == y
    def loss(v):
        return -np.log(np.where(y, v, 1-v).clip(1e-15, 1))
    d = pd.DataFrame(dict(n=1, acc=alt.astype(int)-ok.astype(int), loss=loss(q)-loss(p),
                          brier=(q-y)**2-(p-y)**2, day=frame.day, season=frame.season))
    rng = np.random.default_rng(20261205)
    draws = np.zeros((2000, 4))
    for _, part in d.groupby("season"):
        blocks = part.groupby("day")[["n","acc","loss","brier"]].sum().to_numpy()
        draws += blocks[rng.integers(len(blocks), size=(2000,len(blocks)))].sum(axis=1)
    return dict(n=len(frame), fixed=int((alt & ~ok).sum()), broken=int((ok & ~alt).sum()),
                net=int(d.acc.sum()), acc=[ok.mean(),alt.mean()], log_loss=[loss(p).mean(),loss(q).mean()],
                brier=[((p-y)**2).mean(),((q-y)**2).mean()], delta_ci95=np.quantile(
                draws[:,1:]/draws[:,:1],[.025,.975],axis=0).T.tolist())


def diagnostic(frame, games):
    counts, phase = [], []
    for r in frame.itertuples():
        cutoff = pd.Timestamp(r.cutoff).floor("D")
        past = games[games.tarih_utc < cutoff]
        recent = past[past.tarih_utc >= cutoff-pd.Timedelta(days=400)]
        def least(group):
            return min(((group.ev==t)|(group.dep==t)).sum() for t in (r.home,r.away))
        counts.append(least(recent))
        phase.append("early" if least(past[past.sezon==r.season]) < 10 else "later")
    conf = np.maximum(frame.p,1-frame.p)
    fields = dict(side=np.where(frame.p>=.5,"home","away"), confidence=pd.cut(conf,[.5,.6,.7,.8,.9,1.01],right=False),
                  phase=phase, prior_count=pd.cut(counts,[-1,4,9,19,np.inf]),
                  margin=pd.cut(abs(frame.margin),[0,3,7,12,np.inf],right=False))
    tables = {}
    for field, values in fields.items():
        df = frame.assign(bucket=values, expected=conf, correct=((frame.p>=.5)==frame.y))
        tabs = []
        for key,g in df.groupby(["season","bucket"],observed=True):
            tabs.append(dict(season=key[0],bucket=str(key[1]),n=len(g),expected=g.expected.sum(),actual=int(g.correct.sum()),
                misses=g[~g.correct].head(3)[["event_id","home","away","p","margin","cutoff"]].to_dict("records")))
        tables[field]=tabs
    return tables


def interval_scores(frame,lo,hi):
    y = frame.actual_total
    return dict(n=len(y),coverage=((y>=lo)&(y<=hi)).mean(),below=int((y<lo).sum()),above=int((y>hi).sum()),
                width=(hi-lo).mean(),winkler=(hi-lo+10*((lo-y).clip(lower=0)+(y-hi).clip(lower=0))).mean())


def main():
    live = list(rows())
    report = {}
    for league in PROTOCOL["target_seasons"]:
        frame = pd.read_csv(OUT/f"{league}.csv")
        frame["cutoff"] = frame.day+"T00:00:00Z"
        assert not frame.event_id.duplicated().any()
        sub = [r for r in live if r["league"]==league]
        if league=="ARG_LNB":
            report[league]={}
            for name,g in [("all",frame),*frame.groupby("season")]:
                report[league][name]=dict(reference=interval_scores(g,g.lo,g.hi),
                    candidate=interval_scores(g,g.candidate_lo,g.candidate_hi),policy=g.interval_policy.value_counts().to_dict())
            continue
        games,_ = load(league)
        live_df=pd.DataFrame([dict(event_id=r["event_id"],cutoff=r["frozen_at"],season="2026-27",
            home=r["fixture"]["home"],away=r["fixture"]["away"],p=r["prediction"]["ev_kazanir"],
            margin=r["prediction"]["fark"],y=r["actual_home"]>r["actual_away"]) for r in sub])
        completed=frame[frame.season<"2026-27"]
        days=sorted(completed.day.unique())
        split=days[len(days)//2]
        report[league]=dict(groups={name:paired(g) for name,g in [("all",frame),("completed",completed),
             ("early_half",completed[completed.day<split]),("late_half",completed[completed.day>=split]),*frame.groupby("season")]},
             split=split,archive_diagnostics=diagnostic(frame,games),frozen_diagnostics=diagnostic(live_df,games))
        change=(((completed.candidate_p>=.5)==completed.y).astype(int)-((completed.p>=.5)==completed.y).astype(int))
        report[league]["leave_out_month"]={m:int(change[~completed.day.str.startswith(m)].sum()) for m in completed.day.str[:7].unique()}
        report[league]["leave_out_team"]={t:int(change[(completed.home!=t)&(completed.away!=t)].sum())
                                          for t in set(completed.home)|set(completed.away)}
    (OUT/"results.json").write_text(json.dumps(report,indent=2,default=str), encoding="utf-8")


if __name__=="__main__":
    main()
