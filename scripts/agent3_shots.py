"""Pre-registered shots and over-2.5 replay from pinned #109 Opponent rows."""
import bisect
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import expit
from scipy.stats import poisson

from bbtahmin.football.data import load
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, SETTLEMENT_FILE
from bbtahmin.live_scorecard import _football_games

BASE = Path("../agent3-pr109/docs/kanit/improvement/pooled-draw-goals")
OUT = Path("docs/kanit/improvement/football-shots")
FD = Path(".runtime/fd")
SHA = "6db9c8bb060f58d162274ff2d5ac6cc744087772"
LEAGUES = ("EN1","EN2")
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_text(encoding="utf8"))
def lines(p):
    return list(map(json.loads,gzip.open(p)))
def save(name, rows):
    (OUT/name).write_text("".join(json.dumps(r,ensure_ascii=False,allow_nan=False)+"\n" for r in rows),encoding="utf8")

def data(history):
    aliases = {"Man City":"manchester city","Man United":"manchester united","Wolves":"wolverhampton wanderers",
        "Nott'm Forest":"nottingham forest","QPR":"queens park rangers","Sheffield Weds":"sheffield wednesday",
        "West Brom":"west bromwich albion","Brighton":"brighton & hove albion","Tottenham":"tottenham hotspur"}
    hist = history[history.league.isin(LEAGUES) & (history.season >= "2023") & (history.status=="final")]
    clubs=set(hist.home)|set(hist.away)
    def identify(name):
        prefix=aliases.get(name,name.lower())
        choices=[t for t in clubs if t.removeprefix("afc ").startswith(prefix+" ") or t.removeprefix("afc ")==prefix]
        return choices[0] if len(choices)==1 else None
    sources,stats,issues=[],{},[]
    FD.mkdir(parents=True,exist_ok=True)
    for year in ("2324","2425","2526","2627"):
        for league,div in zip(LEAGUES,("E0","E1")):
            path=FD/f"{year}-{div}.csv"
            url=f"https://raw.githubusercontent.com/Char2mant/futbol-veri-aynasi/{SHA}/data/fd/{year}/{div}.csv"
            if not path.exists():
                path.write_bytes(urlopen(url,timeout=30).read())
            table=pd.read_csv(path,encoding="latin1").dropna(subset=["Date","HomeTeam","AwayTeam"])
            matched=missing=conflict=0
            for r in table.itertuples():
                day=pd.to_datetime(r.Date,dayfirst=True).strftime("%Y-%m-%d")
                home,away=identify(r.HomeTeam),identify(r.AwayTeam)
                key=(league,day,home,away)
                match=hist[(hist.league==league)&(hist.date==day)&(hist.home==home)&(hist.away==away)]
                null=pd.isna(r.HST) or pd.isna(r.AST)
                missing+=int(null)
                if len(match)!=1 or key in stats or (r.FTHG,r.FTAG)!=tuple(match.iloc[0][["home_goals","away_goals"]]):
                    conflict+=int(home is None or away is None or len(match)>1 or key in stats)
                    issues.append(dict(league=league,day=day,home=r.HomeTeam,away=r.AwayTeam,reason="identity/date/score unverified"))
                    continue
                stats[key]=None if null else float(r.HST-r.AST)
                matched+=1
            sources.append(dict(season=year,league=league,rows=len(table),matched=matched,missing_shot_pairs=missing,
                identity_conflicts=conflict,sha256=digest(path),url=url,first_stat_seen=None,snapshot_utc="2026-12-05T14:20:20Z"))
    teams=defaultdict(list)
    for r in hist.sort_values(["date","event_id"]).itertuples():
        v=stats.get((r.league,r.date,r.home,r.away))
        teams[r.league,r.home].append((r.date,v))
        teams[r.league,r.away].append((r.date,None if v is None else -v))
    save("source-coverage.jsonl",sources)
    save("source-exceptions.jsonl",issues)
    return teams

def signal(team,cut):
    end=bisect.bisect_left(team,cut,key=lambda row:row[0])
    usable=[v for _,v in team[max(0,end-8):end] if v is not None]
    return (sum(usable)/(8+len(usable)) if len(usable)>=4 else None),len(usable)

def candidate(p,beta,x):
    if x is None or not beta or not x:
        return list(p)
    h=(1-p[1])*expit(np.log(p[0]/p[2])+beta*x)
    return [float(h),p[1],float(1-p[1]-h)]

def fit(rows):
    sel=[r for r in rows if r["x"] is not None and r["y"]!=1]
    if not sel:
        return 0.
    a=np.array([np.log(r["p"][0]/r["p"][2]) for r in sel])
    x=np.array([r["x"] for r in sel])
    y=np.array([r["y"]==0 for r in sel])
    def loss(b):
        z=a+b*x
        return np.mean(np.logaddexp(0,z)-y*z)+.01*b*b
    return min([0.,1.,minimize_scalar(loss,bounds=(0,1),method="bounded").x],key=loss)

def archive(history,teams):
    rows=[r for r in lines(BASE/"archive-inputs.jsonl.gz") if r["league"] in LEAGUES]
    skips=[r for r in lines(BASE/"archive-skips.jsonl.gz") if r["league"] in LEAGUES and r["season"]>"2024-25"]
    ids=set()
    for r in rows:
        key=(r["league"],r["event_id"])
        assert key not in ids
        ids.add(key)
        h,nh=signal(teams[r["league"],r["home"]],r["forecast_day"])
        a,na=signal(teams[r["league"],r["away"]],r["forecast_day"])
        r.update(x=None if h is None or a is None else h-a,home_n=nh,away_n=na,over=float(poisson.sf(2,r["lh"]+r["la"])))
    predictions,finals,fixtures=[],[],[]
    for r in skips:
        fixtures.append(dict(sport="football",cutoff_utc=r["forecast_day"]+"T00:00:00Z",**r))
    final_hist=history[history.status=="final"]
    for season in ("2025-26","2026-27"):
        target=[r for r in rows if r["season"]==season]
        train=[r for r in rows if r["season"]<season and r["day"]<min(t["forecast_day"] for t in target)]
        def err(r):
            return int(r["h"]+r["a"]>=3)-r["over"]
        for league in LEAGUES:
            local=[r for r in train if r["league"]==league]
            beta=fit(local)
            shift=(sum(map(err,local))+50*np.mean(list(map(err,train))))/(len(local)+50)
            for r in (x for x in target if x["league"]==league):
                ident=dict(sport="football",league=league,event_id=r["event_id"])
                past=final_hist[(final_hist.league==league)&(final_hist.date<r["forecast_day"])]
                overs=int(((past.home_goals+past.away_goals)>2).sum())
                common=dict(**ident,home=r["home"],away=r["away"],season=season,day=r["day"],
                    cutoff_utc=r["forecast_day"]+"T00:00:00Z",training_day=r["training_day"],input_version=SHA+"+5355dcc")
                fixtures.append(dict(**common,reason=None))
                predictions.append(dict(**common,reference_model="football-opponent-v1",winner_policy="sot-direction-v1",
                    totals_policy="over25-league-shrink-v1",p=r["p"],q=candidate(r["p"],beta,r["x"]),beta=beta,
                    x=r["x"],home_n=r["home_n"],away_n=r["away_n"],lh=r["lh"],la=r["la"],over=r["over"],
                    over_candidate=float(np.clip(r["over"]+shift,.001,.999)),majority=(overs+1)/(len(past)+2),
                    majority_pick=int(2*overs>=len(past))))
                finals.append(dict(**ident,h=r["h"],a=r["a"],y=r["y"],source=r["source"],first_published_utc=None))
    # Reconstruct only the eligible historical Opponent diagnostic intersection.
    diagnostics=[]
    training=[r for r in rows if r["season"]<"2026-27"]
    for r in map(json.loads,(OUT/"live-diagnostic.jsonl").read_text(encoding="utf8").splitlines()):
        if r["league"] not in LEAGUES or r["model"]!="football-opponent-v1":
            continue
        cut=r["cutoff"][:10]
        h,_=signal(teams[r["league"],r["home"]],cut)
        a,_=signal(teams[r["league"],r["away"]],cut)
        x=None if h is None or a is None else h-a
        b=fit([t for t in training if t["league"]==r["league"] and t["day"]<cut])
        q=candidate(r["p"],b,x)
        diagnostics.append(dict(event_id=r["event_id"],league=r["league"],cutoff=r["cutoff"],input_version=r["input_version"],
            reference=r["p"],counterfactual=q,signal=x,beta=b,y=r["post_y"],sport="football",policy="sot-direction-v1"))
    save("counterfactual-diagnostic.jsonl",diagnostics)
    save("fixtures.jsonl",fixtures);save("predictions.jsonl",predictions);save("finals.jsonl",finals)

def live():
    root=Path("data/football_ledger")
    original=[read(p) for p in (root/"forecasts").glob("*.json")]
    latest=read(root/"latest.json")
    evidence=read_settlement_evidence(Path("data/football_fixture_checks")/SETTLEMENT_FILE)
    games,_,counts,conflicts=_football_games(original,latest,evidence)
    lookup={(r["fixture"]["event_id"],pd.Timestamp(r["recorded_at_utc"])):r for r in original}
    result={r["fixture"]["event_id"]:r["result"] for r in latest["forecasts"]}
    rows=[]
    for g in games:
        rec=lookup[g.event_id,g.frozen_at]; f=rec["fixture"]; p=rec["prediction"]; fin=result[g.event_id]
        rows.append(dict(sport="football",league=g.league,event_id=g.event_id,season=f["season"],home=f["home"],away=f["away"],
            cutoff=g.frozen_at.isoformat(),input_version=rec["archive_sha256"],code=rec.get("source_code_sha256"),model=p["model"],
            prior=p.get("prior_team_games"),lh=p["expected_home_goals"],la=p["expected_away_goals"],
            gap=sorted(g.probabilities)[-1]-sorted(g.probabilities)[-2],p=g.probabilities,pick=p["predicted_outcome"],
            horizon_hours=(pd.Timestamp(f["verified_start_utc"])-g.frozen_at).total_seconds()/3600,
            over=p["over"]["2.5"],known=str(g.known_at) if g.known_at else None,
            post_h=fin["actual_home"],post_a=fin["actual_away"],post_y=g.outcome,source=f.get("source_url")))
    save("live-diagnostic.jsonl",rows)
    (OUT/"ledger-exclusions.json").write_text(json.dumps(dict(counts=counts,conflicts=conflicts),indent=2))

if __name__=="__main__":
    hist=load()
    live()
    archive(hist,data(hist))


