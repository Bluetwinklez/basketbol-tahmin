"""Retrospective England domestic-cup workload ablation, strictly prior dates."""
import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

from bbtahmin.football.challenger import fit
from bbtahmin.football.data import key, load
from bbtahmin.football_rating_stack import Stack, with_log_odds
from bbtahmin.experiment_metrics import metrics, paired

SEASONS=("2021-22","2022-23","2023-24","2024-25")
LEAGUES=("EN1","EN2")
CUPS=("eflcup","facup")
COUNTS=((93,136),(93,144),(93,149),(93,123))
BASE_COLUMNS=["log_home","log_away","league_rest_home","league_rest_away","league_week_home","league_week_away"]
CUP_COLUMNS=["cup_three_home","cup_three_away","cup_week_home","cup_week_away"]
STRENGTH=25.0
DAY=re.compile(r"^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\s*$")
MATCH=re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(.+?)\s+v\s+(.+?)\s{2,}(.+?)\s*$")
LABELS=("home","draw","away")


def club(name):
    return re.sub(r" (?:afc|fc)$","",key(name))


def parse_cup(path,season,expected):
    text=Path(path).read_text(encoding="utf8")
    stated=re.search(r"^# Matches\s+(\d+)\s*$",text,re.M)
    if not stated or int(stated[1])!=expected:
        raise ValueError("Source match count differs")
    start_year=int(season[:4]);day=None;seen=0;rows=[];cancelled=[]
    for line in text.splitlines():
        m=DAY.fullmatch(line)
        if m:
            month=datetime.strptime(m[2],"%b").month
            year=start_year+(month<7)
            if m[4] and int(m[4])!=year:
                raise ValueError("Unexpected explicit cup year")
            dt=datetime(year,month,int(m[3]))
            if dt.strftime("%a")!=m[1]:
                raise ValueError("Cup weekday differs")
            day=dt.date().isoformat()
        if " v " not in line:
            continue
        seen+=1
        m=MATCH.fullmatch(line)
        if not m or day is None:
            raise ValueError("Unparsed cup fixture")
        home,away=club(m[1]),club(m[2])
        if home==away:
            raise ValueError("Duplicate club identity")
        if m[3]=="[cancelled]":
            cancelled.append((day,home,away)); continue
        if not re.match(r"^\d+-\d+(?:\s|$)",m[3]):
            raise ValueError("Cup match without completed score")
        rows.append((day,home,away))
    if seen!=expected or len(set(rows))!=len(rows):
        raise ValueError("Incomplete or duplicate cup schedule")
    return rows,cancelled


def features(games,cup_dates):
    league_dates=defaultdict(list)
    out=[]
    for day,batch in games.sort_values(["date","event_id"]).groupby("date"):
        now=pd.Timestamp(day)
        for g in batch.itertuples():
            row=dict(event_id=g.event_id)
            for team,side in ((g.home,"home"),(g.away,"away")):
                prior=[(now-d).days for d in league_dates[club(team)] if d<now]
                cup=[(now-d).days for d in cup_dates.get(club(team),[]) if d<now]
                row["league_rest_"+side]=min(14,min(prior,default=14))
                row["league_week_"+side]=sum(d<=7 for d in prior)
                row["cup_three_"+side]=sum(d<=3 for d in cup)
                row["cup_week_"+side]=sum(d<=7 for d in cup)
            out.append(row)
        for g in batch.itertuples():
            league_dates[club(g.home)].append(now)
            league_dates[club(g.away)].append(now)
    return pd.DataFrame(out)


def dataset(frame,sources):
    games=frame[(frame.status=="final")&frame.league.isin(LEAGUES)&frame.season.isin(SEASONS)].copy()
    if games.event_id.duplicated().any() or any(len(x)!=count for _,x,count in
            [(l,part,380 if l=="EN1" else 557) for (l,s),part in games.groupby(["league","season"])]):
        raise ValueError("Incomplete league cohort")
    if len(games)!=4*(380+557):
        raise ValueError("Incomplete seasons")
    calendar=defaultdict(list);source_meta={}
    for season,counts in zip(SEASONS,COUNTS,strict=True):
        names=set(games.loc[games.season==season,"home"])|set(games.loc[games.season==season,"away"])
        clubs=set(map(club,names))
        if len(clubs)!=len(names):
            raise ValueError("Ambiguous normalized league club identity")
        for cup,n in zip(CUPS,counts,strict=True):
            path=sources/f"{season}-{cup}.txt"
            rows,cancelled=parse_cup(path,season,n)
            source_meta[path.name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rows=len(rows),cancelled=len(cancelled))
            found={t for _,h,a in rows+cancelled for t in (h,a)}
            if cup=="eflcup" and not clubs<=found:
                raise ValueError("League club missing from EFL Cup identity inventory")
            if cup=="facup" and not clubs<=found:
                raise ValueError("League club missing from FA Cup identity inventory")
            for d,h,a in rows:
                for t in (h,a):
                    calendar[t].append(pd.Timestamp(d))
    for k,dates in calendar.items():
        if len(set(dates))!=len(dates):
            raise ValueError("Club has duplicate cup date")
    f=features(games,calendar)
    rows=[]
    for (league,season),part in games.groupby(["league","season"]):
        for month,group in part.groupby(part.date.str[:7]):
            model=fit(frame,league,month+"-01","opponent")
            for g in group.itertuples():
                pred=model.predict(g.home,g.away)
                rows.append(dict(event_id=g.event_id,day=g.date,league=league,season=season,
                    base=[pred["probabilities"][c] for c in LABELS],
                    y=1-int(np.sign(g.home_goals-g.away_goals))))
    data=with_log_odds(pd.DataFrame(rows).merge(f,on="event_id",validate="1:1"))
    if len(data)!=len(games):
        raise ValueError("Lost fixtures")
    return data,source_meta


def evaluate(data):
    rows=[];fits={}
    for season in SEASONS[2:]:
        train=data[data.season<season];test=data[data.season==season]
        if train.day.max()>=test.day.min():
            raise ValueError("Training overlaps holdout")
        fits[season]={}
        for arm,cols in (("control",BASE_COLUMNS),("cup",BASE_COLUMNS+CUP_COLUMNS)):
            model=Stack(train,cols,STRENGTH);fits[season][arm]=model.coefficients()
            predictions=model.predict(test)
            for g,p in zip(test.itertuples(),predictions,strict=True):
                rows.append(dict(event_id=g.event_id,day=g.day,league=g.league,season=g.season,y=g.y,variant=arm,p=p.tolist()))
        rows.extend(dict(event_id=g.event_id,day=g.day,league=g.league,season=g.season,y=g.y,variant="base",p=g.base)
                    for g in test.itertuples())
    def summarize(part):
        result={}
        for arm in ("base","control","cup"):
            sample=[g for g in part if g["variant"]==arm]
            m=metrics([g["y"] for g in sample],[g["p"] for g in sample])["all"]
            result[arm]=dict(m,correct=round(m["n"]*m["accuracy"]) if "n" in m else sum(np.argmax(g["p"])==g["y"] for g in sample))
        result["cup_vs_control"]=paired(part,"control","cup",replicates=5000)["changes"]
        result["cup_vs_base"]=paired(part,"base","cup",replicates=5000)["changes"]
        return result
    return dict(pooled=summarize(rows),by_league={l:summarize([r for r in rows if r["league"]==l]) for l in LEAGUES},
        by_season={s:summarize([r for r in rows if r["season"]==s]) for s in SEASONS[2:]},fits=fits,rows=rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    frame=load();data,sources=dataset(frame,args.sources);result=evaluate(data)
    result.update(spec="football-domestic-cup-workload-research-v1",sources=sources,
        input_archive_sha256=hashlib.sha256(frame.to_json(orient="records").encode()).hexdigest(),model_changed=False,
        feature_nonzero={c:int((data[c]>0).sum()) for c in CUP_COLUMNS})
    with args.output.open("x",encoding="utf8") as f:json.dump(result,f,indent=2,allow_nan=False)


if __name__=="__main__":
    main()
