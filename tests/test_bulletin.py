import json
import math

import pandas as pd
import pytest

from bbtahmin.bulletin import compare,list_events
from bbtahmin.veri.iddaa import coverage_problem,normalize,load


def payload():
    event=dict(i=1,sid=2,hn='Boston Celtics',an='New York Knicks',ci=7,d=2051222400,mbc=2,
        m=[dict(t=1,st=2,s=1,o=[dict(n='1',odd=1.8,wodd=1.7),dict(n='2',odd=2.1)]),
           dict(t=2,st=114,s=1,sov='220',o=[dict(n='Alt',odd=1.9),dict(n='Üst',odd=1.9)]),
           dict(t=2,st=621,s=1,o=[dict(n='1',odd=1.8),dict(n='0',odd=15),dict(n='2',odd=2)])])
    competitions=[dict(i=7,n='ABD Amerika Basketbol Ligi')]
    markets={'1_2':dict(n='Maç Sonucu (Uzt.Dahil)',st=2),'2_114':dict(n='Toplam Sayı Alt/Üst (Uzt.Dahil) {0}',st=2),
             '2_621':dict(n='1. Yarı Sonucu',st=2)}
    return event,competitions,markets


def test_market_semantics_overtime_and_three_way_separation():
    event,competitions,markets=payload()
    result=normalize([event],competitions,markets,'2034-01-01T00:00Z')['events'][0]
    assert result['model_league']=='NBA' and result['pre_match']
    assert result['moneyline']['home_odds']==1.8
    assert result['moneyline']['home_alternative_price']==1.7
    assert result['moneyline']['includes_overtime']
    assert result['moneyline']['minimum_combination_count']==2
    assert result['totals'][0]['push_possible']
    markets['1_2']['n']='Maç Sonucu'  # do not guess overtime settlement from two outcomes
    assert normalize([event],competitions,markets,'2034-01-01T00:00Z')['events'][0]['moneyline'] is None


def test_suspended_and_invalid_odds_are_not_compared():
    event,c,m=payload();event['m'][0]['s']=0
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]['moneyline'] is None
    event['m'][0]['s']=1;event['m'][0]['o'][0]['odd']=math.nan
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]['moneyline'] is None


def test_womens_competition_cannot_use_mens_euroleague_model():
    event,c,m=payload();c[0]['n']='Euroleague Kadınlar'
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]['model_league'] is None


def test_snapshot_age_and_future_capture(tmp_path):
    event,c,m=payload();snapshot=normalize([event],c,m,'2034-01-01T00:00Z')
    (tmp_path/'data/bulten').mkdir(parents=True)
    path=tmp_path/'data/bulten/latest.json';path.write_text(json.dumps(snapshot))
    assert not load(path,now='2034-01-01T00:10Z')['stale']
    assert load(path,now='2034-01-01T00:16Z')['stale']
    with pytest.raises(ValueError,match='future'):
        load(path,now='2033-12-31T23:59Z')
    assert list_events(tmp_path,'NBA',1,now='2034-01-01T00:10Z')['total_upcoming']==1


def test_integer_total_push_has_zero_profit_and_correct_expected_return():
    prediction=dict(ev_kazanir=.6,toplam=220.,toplam_80=(207.184484344554,232.815515655446))
    event=dict(moneyline=None,totals=[dict(line=220.,under_odds=2.,over_odds=2.)])
    result=compare(prediction,event)['totals'][0]
    assert sum(result[k] for k in ['under','over','push'])==pytest.approx(1)
    assert result['push']>0
    assert result['over_expected_return']==pytest.approx(0)
    event['totals'][0]['line']=220.5
    assert compare(prediction,event)['totals'][0]['push']==0


@pytest.mark.parametrize('spacing',['Uzt.Dahil','Uzt. Dahil'])
def test_market_names_match_with_or_without_a_space(spacing):
    event,c,m=payload()
    m['1_2']['n']=f'Maç Sonucu ({spacing})';m['2_114']['n']=f'Toplam Sayı Alt/Üst ({spacing})  {{0}}'
    row=normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]
    assert row['moneyline']['away_odds']==2.1 and row['totals'][0]['line']==220


@pytest.mark.parametrize('name',['1. Yarı Sonucu (Uzt. Dahil)','Maç Sonucu (Uzt. Dahil Değil)','1. Yarı Sonucu'])
def test_look_alike_market_names_are_rejected(name):
    event,c,m=payload();m['1_2']['n']=name;m['2_114']['n']='1. Yarı Toplam Sayı Alt/Üst (Uzt. Dahil) {0}'
    row=normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]
    assert row['moneyline'] is None and row['totals']==[]


def test_right_name_on_another_market_id_is_rejected():
    event,c,m=payload();event['m'][0]['st']=9;m['1_9']=m['1_2']
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]['moneyline'] is None


def test_favourite_listed_at_one_is_archived_but_is_not_a_price():
    event,c,m=payload();event['m'][0]['o'][0]['odd']=1.0
    row=normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]
    assert row['moneyline'] is None
    assert row['incomplete_price']['listed_odds']=={'1':1.0,'2':2.1}


def handicap(line='-14.5',name='Handikaplı Maç Sonucu (Uzt. Dahil) {h}',st=113):
    event,c,m=payload()
    event['m'].append(dict(t=2,st=st,s=1,sov=line,o=[dict(n='1',odd=1.66),dict(n='2',odd=1.6)]))
    m[f'2_{st}']=dict(n=name,st=2)
    return normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]


def test_handicap_line_is_archived_with_its_sign_and_never_as_a_winner_price():
    row=handicap()
    assert row['handicaps']==[dict(market_id='2_113',market_name='Handikaplı Maç Sonucu (Uzt. Dahil) {h}',
        price_field='odd',includes_overtime=True,minimum_combination_count=2,home_line=-14.5,home_odds=1.66,
        away_odds=1.6,push_possible=False)]
    assert row['moneyline']['home_odds']==1.8
    assert handicap('abc')['handicaps']==[] and handicap(st=115)['handicaps']==[]
    assert handicap(name='Handikaplı 1. Yarı Sonucu {h}')['handicaps']==[]
    event,c,m=payload()
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events'][0]['handicaps']==[]


def football_payload(league='Portekiz Premier Lig'):
    event=dict(i=5,sid=1,hn='Braga',an='A. de Viseu ',ci=9,d=2051222400,mbc=1,
        m=[dict(t=1,st=1,s=1,o=[dict(n='1',odd=1.5),dict(n='0',odd=4.0),dict(n='2',odd=6.0)])])
    return event,[dict(i=9,n=league)],{'1_1':dict(n='Maç Sonucu',st=1)}


def test_football_three_way_quote_and_league_map():
    event,c,m=football_payload()
    row=normalize([event],c,m,'2034-01-01T00:00Z','football')['events'][0]
    assert row['model_league']=='PT1' and 'moneyline' not in row
    assert [row['three_way'][k] for k in ('home_odds','draw_odds','away_odds')]==[1.5,4.0,6.0]
    assert row['three_way']['includes_overtime'] is False
    assert normalize([event],c,m,'2034-01-01T00:00Z')['events']==[]
    m['1_1']['n']='1. Yarı Sonucu'
    assert normalize([event],c,m,'2034-01-01T00:00Z','football')['events'][0]['three_way'] is None
    event,c,m=football_payload('Portekiz 2. Lig')
    assert normalize([event],c,m,'2034-01-01T00:00Z','football')['events'][0]['model_league'] is None


def test_coverage_problem_needs_enough_pre_match_events():
    empty=dict(pre_match=True,moneyline=None,totals=[])
    assert coverage_problem(dict(events=[empty]*19)) is None
    assert 'moneyline' in coverage_problem(dict(events=[empty]*20))
    assert coverage_problem(dict(events=[dict(empty,pre_match=False)]*50)) is None
    priced=dict(pre_match=True,moneyline=dict(home_odds=2),totals=[dict(line=1)])
    assert coverage_problem(dict(events=[empty]*20+[priced])) is None
    assert 'three_way' in coverage_problem(dict(events=[dict(pre_match=True,three_way=None)]*20),'football')


def test_collector_archives_and_flags_an_unpriced_snapshot(tmp_path,monkeypatch,capsys):
    from scripts import collect_observations as job
    from bbtahmin.veri import iddaa
    monkeypatch.chdir(tmp_path)
    event,c,m=payload();m['1_2']['n']='Renamed market'
    events=[dict(event,i=i) for i in range(20)]
    football,fc,fm=football_payload()
    replies={'events':dict(events=events),'football_events':dict(events=[football]),
             'competitions':c+fc,'markets':dict(m=dict(m,**fm))}
    monkeypatch.setattr(iddaa,'_get',lambda endpoint,limit=0:
                        replies[next(k for k,v in iddaa.ENDPOINTS.items() if v==endpoint)])
    monkeypatch.setattr(job,'archive_injuries',lambda hours:dict(rows=0))
    def broken():
        raise OSError('x\n::error::injected')
    monkeypatch.setattr(job,'capture',broken)
    job.main()
    lines=capsys.readouterr().out.splitlines()
    report=json.loads(next((tmp_path/'data/observations/runs').glob('*.json')).read_text('utf8'))['providers']
    assert report['iddaa_observed_odds']['status']=='degraded'
    assert 'moneyline' in report['iddaa_observed_odds']['reason']
    assert report['iddaa_football_odds']['status']=='captured'
    assert len(list((tmp_path/'data/observations/odds').glob('iddaa_*.json')))==1
    assert len(list((tmp_path/'data/observations/football_odds').glob('iddaa_*.json')))==1
    assert sum(line.startswith('::warning') for line in lines)==2
    assert not any(line.startswith('::error') for line in lines)
