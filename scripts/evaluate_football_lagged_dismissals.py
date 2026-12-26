"""Research-only Wyscout 2017-18 prior dismissal exposure on five leagues."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import zipfile

import numpy as np
import pandas as pd

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.data import key, load, write_json
from bbtahmin.football_rating_stack import Stack, with_log_odds
from scripts.evaluate_improvement_football import season_predictions

SEASON = '2017-18'
CUTOFF = '2018-01-01'
PENALTY = 25.
LEAGUES = {'EN1': 'England', 'DE1': 'Germany', 'ES1': 'Spain', 'IT1': 'Italy', 'FR1': 'France'}
ALIASES = {
    'EN1': {n: n+' FC' for n in ('Arsenal','Burnley','Chelsea','Everton','Liverpool','Southampton','Watford')},
    'DE1': {'Augsburg':'FC Augsburg', "Borussia M'gladbach":'Bor. Mönchengladbach', 'Freiburg':'SC Freiburg',
            'Hoffenheim':'1899 Hoffenheim','Köln':'1. FC Köln','Mainz 05':'1. FSV Mainz 05',
            'Schalke 04':'FC Schalke 04','Stuttgart':'VfB Stuttgart','Wolfsburg':'VfL Wolfsburg'},
    'ES1': {'Barcelona':'FC Barcelona','Celta de Vigo':'RC Celta','Deportivo Alavés':'CD Alavés',
            'Eibar':'SD Eibar','Espanyol':'Espanyol Barcelona','Getafe':'Getafe CF','Girona':'Girona FC',
            'Las Palmas':'UD Las Palmas','Leganés':'CD Leganés','Levante':'Levante UD','Málaga':'Málaga CF',
            'Sevilla':'Sevilla FC','Valencia':'Valencia CF','Villarreal':'Villarreal CF'},
    'IT1': {'Benevento':'Benevento Calcio','Bologna':'Bologna FC','Cagliari':'Cagliari Calcio','Chievo':'Chievo Verona',
            'Crotone':'FC Crotone','Fiorentina':'ACF Fiorentina','Genoa':'Genoa CFC','Internazionale':'Inter',
            'Lazio':'Lazio Roma','Milan':'AC Milan','Napoli':'SSC Napoli','Roma':'AS Roma','SPAL':'SPAL 2013 Ferrara',
            'Sassuolo':'Sassuolo Calcio','Torino':'Torino FC','Udinese':'Udinese Calcio'},
    'FR1': {'Angers':'Angers SCO','Bordeaux':'Girondins Bordeaux','Caen':'SM Caen','Dijon':'Dijon FCO',
            'Guingamp':'EA Guingamp','Lille':'Lille OSC','Metz':'FC Metz','Monaco':'AS Monaco','Montpellier':'Montpellier HSC',
            'Nantes':'FC Nantes','Nice':'OGC Nice','PSG':'Paris Saint-Germain','Rennes':'Stade Rennais',
            'Saint-Étienne':'AS Saint-Étienne','Strasbourg':'RC Strasbourg','Toulouse':'Toulouse FC','Troyes':'ESTAC Troyes'},
}
CONTROL = ['log_home','log_away','form_home','form_away','rest_home','rest_away']
EXTRA = ['dismissal_net_home','dismissal_net_away']
EXPECTED = {'EN1':380,'DE1':306,'ES1':380,'IT1':380,'FR1':380}
DIGESTS = {'matches.zip':'c8f92bb7533e5c127e043cee764c991b5c25b4f5e70a65be931baae0b1765ce9',
           'teams.json':'9f7a4a3b3d92c0be33f40613ad6e6eb4316c3b9771ec74c61a22c9b8ece23a4d'}


def team_key(name, league):
    name = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1],16)), name)
    return key(ALIASES[league].get(name,name))


def source_data(directory, archive):
    for filename, expected in DIGESTS.items():
        if hashlib.sha256((directory/filename).read_bytes()).hexdigest()!=expected:
            raise ValueError('Unexpected source file: '+filename)
    teams = {x['wyId']:x['name'] for x in json.loads((directory/'teams.json').read_text(encoding='utf8'))}
    by_fixture = {}
    coverage = {}
    with zipfile.ZipFile(directory/'matches.zip') as z:
        for league,country in LEAGUES.items():
            rows=json.loads(z.read('matches_'+country+'.json'))
            games=archive[archive.league==league]
            if len(rows)!=EXPECTED[league] or len(games)!=EXPECTED[league]:
                raise ValueError('Incomplete season '+league)
            ids={r['wyId'] for r in rows}
            if len(ids)!=len(rows):
                raise ValueError('Duplicate source match ID')
            index={}
            team_keys={}
            for r in rows:
                parts={s['side']:s for s in r['teamsData'].values()}
                if (set(parts)!={'home','away'} or r['status']!='Played' or r['duration']!='Regular'
                    or len(r['teamsData'])!=2):
                    raise ValueError('Invalid source match')
                for s in parts.values():
                    team_keys[s['teamId']]=team_key(teams[s['teamId']],league)
                k=(r['dateutc'][:10],team_keys[parts['home']['teamId']],team_keys[parts['away']['teamId']])
                if k in index:
                    raise ValueError('Duplicate source fixture')
                index[k]=(r,parts)
            if len(set(team_keys.values()))!=len(team_keys) or set(team_keys.values())!=set(games.home)|set(games.away):
                raise ValueError('Team mapping differs '+league)
            unmatched=[]; mismatches=[]; joined=0; valid=0
            for g in games.itertuples():
                found=index.get((g.date,g.home,g.away))
                if found is None:
                    unmatched.append(g.event_id)
                    continue
                r,parts=found
                joined+=1
                if (parts['home']['score'],parts['away']['score'])!=(g.home_goals,g.away_goals):
                    mismatches.append(g.event_id)
                    continue
                data={role: dismissal_exposure(part.get('formation',{})) for role,part in parts.items()}
                valid+=sum(v is not None for v in data.values())
                if all(v is not None for v in data.values()):
                    d=data['home']-data['away']
                    data={'home':d,'away':-d}
                else:
                    data={'home':None,'away':None}
                by_fixture[g.event_id]=data
            coverage[league]=dict(archive=len(games),source=len(rows),joined=joined,valid_team_dismissal_observations=valid,
                                 unmatched=unmatched,score_mismatches=mismatches)
    return by_fixture,coverage


def dismissal_exposure(formation):
    """Approximate regulation minutes with a player dismissed; unused bench cards don't count."""
    lineup,bench,subs=(formation.get(k) for k in ('lineup','bench','substitutions'))
    if not all(isinstance(v,list) for v in (lineup,bench,subs)) or len(lineup)!=11:
        return None
    players={}
    for player in lineup+bench:
        pid=player.get('playerId')
        red=player.get('redCards')
        # Actual Wyscout JSON stores the minute as a decimal string.
        if isinstance(red,str) and re.fullmatch(r'[0-9]{1,3}',red):
            red=int(red)
        if type(pid) is not int or pid<=0 or pid in players or type(red) is not int or not 0<=red<=120:
            return None
        players[pid]=red
    active={p['playerId'] for p in lineup}
    entered={pid:0 for pid in active}
    exited=set()
    for sub in subs:
        pin,pout,minute=(sub.get(k) for k in ('playerIn','playerOut','minute'))
        if type(minute) is not int or not 0<=minute<=120 or pin not in players or pin in entered or pout not in active:
            return None
        active.remove(pout)
        active.add(pin)
        entered[pin]=minute
        if players[pout] and players[pout]<=minute:
            return None
        exited.add(pout)
    if any(players[pid] and players[pid]<minute for pid,minute in entered.items()):
        return None
    return sum(max(0,90-players[pid]) for pid in entered if pid not in exited and players[pid])/90.


def prior_dismissals(last):
    if len(last)!=3 or any(x is None for x in last):
        return None
    return sum(last)/3

def features(games, source):
    # Source rows for the current day are never read until every fixture has been emitted.
    history=defaultdict(list)
    result=[]
    for day,group in games.sort_values(['date','event_id']).groupby('date'):
        for g in group.itertuples():
            row={'event_id':g.event_id}
            known=True
            for role,team in (('home',g.home),('away',g.away)):
                past=history[g.league,team][-3:]
                form=sum(x[1] for x in past)/max(1,len(past))
                rest=min(14,(pd.Timestamp(day)-pd.Timestamp(past[-1][0])).days) if past else 14
                context=prior_dismissals([x[2] for x in past])
                known=known and context is not None
                row.update({f'form_{role}':form,f'rest_{role}':rest,
                            f'dismissal_net_{role}':context if context is not None else 0.})
            row['known']=known
            result.append(row)
        for g in group.itertuples():
            diff=int(g.home_goals-g.away_goals)
            for role,team,margin in (('home',g.home,diff),('away',g.away,-diff)):
                if history[g.league,team] and history[g.league,team][-1][0]==day:
                    raise ValueError('Team twice on one day')
                history[g.league,team].append((day,margin,source.get(g.event_id,{}).get(role)))
    return pd.DataFrame(result)


def evaluate(data):
    train=data[(data.date<CUTOFF)&data.known]
    test=data[data.date>=CUTOFF].copy()
    if train.empty or test.empty:
        raise ValueError('Empty chronological split')
    control=Stack(train,CONTROL,PENALTY)
    candidate=Stack(train,CONTROL+EXTRA,PENALTY)
    a=control.predict(test)
    b=a.copy()
    b[test.known]=candidate.predict(test[test.known])
    rows=[]
    for variant,probs in [('raw',np.array(test.base.tolist())),('control',a),('dismissal',b)]:
        rows.extend(dict(event_id=g.event_id,day=g.date,league=g.league,y=int(g.y),variant=variant,p=p.tolist())
                    for g,p in zip(test.itertuples(),probs,strict=True))
    def summary(subset):
        out={}
        for name in ('raw','control','dismissal'):
            items=[r for r in subset if r['variant']==name]
            y=np.array([r['y'] for r in items]); p=np.array([r['p'] for r in items])
            stat=metrics(y,p)
            out[name]=dict(stat['all'],correct=int((p.argmax(1)==y).sum()),confusion=stat['confusion_actual_by_predicted'])
        return dict(arms=out,comparison=paired(subset,'control','dismissal',replicates=2000))
    return dict(train_known=len(train),train_all=int((data.date<CUTOFF).sum()),test_all=len(test),test_known=int(test.known.sum()),
                exact_fallback=int((~test.known).sum()),pooled=summary(rows),
                leagues={l:summary([r for r in rows if r['league']==l]) for l in LEAGUES},
                rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False).encode()).hexdigest(),
                control=control.coefficients(),candidate=candidate.coefficients())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    frame=load()
    games=frame[(frame.season==SEASON)&frame.league.isin(LEAGUES)&(frame.status=='final')].copy()
    source,coverage=source_data(args.source,games)
    base=[]
    for league in LEAGUES:
        rows, skipped=season_predictions(frame,league,SEASON,variants=('opponent',))
        if skipped or len(rows)!=EXPECTED[league]:
            raise ValueError('Missing base predictions '+league)
        base.extend(dict(event_id=r['event_id'],base=r['p'],y=r['y']) for r in rows)
    data=with_log_odds(games.merge(pd.DataFrame(base),on='event_id',validate='1:1').merge(
        features(games,source),on='event_id',validate='1:1'))
    if len(data)!=sum(EXPECTED.values()):
        raise ValueError('Cohort changed')
    result=dict(spec='football-lagged-dismissal-v1',season=SEASON,cutoff=CUTOFF,penalty=PENALTY,
                source_sha256=DIGESTS,coverage=coverage,model_changed=False,**evaluate(data))
    write_json(args.output,result)
    print(json.dumps({'coverage':coverage,'pooled':result['pooled']['arms'],'comparison':result['pooled']['comparison']['changes']},indent=2))


if __name__=='__main__':
    main()
