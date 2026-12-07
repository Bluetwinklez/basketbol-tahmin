import json

import pandas as pd
import pytest

from scripts import run_bsl_calibration_shadow as experiment
from bbtahmin import regional_model, shadow
from bbtahmin.veri import turkey


CAPTURE = pd.Timestamp('2026-12-07T12:00Z')


def item(provider_id, when, status, score=None, started=None):
    h, a = list(turkey.BEIN_IDS)[:2]
    return dict(id=provider_id, matchDate=when, matchStarted=started or when,
                league={'id':393,'sportId':23}, homeTeam={'id':h,'name':'A'},
                awayTeam={'id':a,'name':'B'}, liteMatchStatus=status,score=score or {})


def test_observations_require_pregame_or_real_timestamped_final():
    data = [item(1,'2026-12-07T16:00','preMatch'),
            item(2,'2026-12-07T10:00','matchEnded',{'homeScore':85,'awayScore':71},'2026-12-07T10:04'),
            item(3,'2026-12-07T09:00','matchEnded',{'homeScore':1,'awayScore':1}),
            item(4,'2026-12-07T17:00','matchEnded',{'homeScore':85,'awayScore':71}),
            item(5,'2026-12-07T10:00','inProgress',{'homeScore':50,'awayScore':45}),
            item(6,'2026-12-07T10:00','matchEnded',{'homeScore':'85','awayScore':71}),
            item(7,'2026-12-07T09:00','preMatch')]
    upcoming, finals=experiment.observations({'data':data},2026,CAPTURE,{'2026:1':'legacy-stable'})
    assert [(f['event_id'],f['provider_event_id']) for f in upcoming]==[('legacy-stable','1')]
    assert [(f['provider_event_id'],f['start_utc']) for f in finals]==[('2','2026-12-07T10:04:00+00:00')]


def test_reject_duplicate_or_empty_publisher_fixture():
    row=item(1,'2026-12-07T16:00','preMatch')
    for data in ([],[row,row]):
        with pytest.raises(ValueError,match='Empty or duplicate'):
            experiment.observations({'data':data},2026,CAPTURE,{})


def test_live_time_cuts_off_older_than_future_match_day(monkeypatch):
    home, away = 'TR_BSL_81','TR_BSL_1'
    exact=pd.Timestamp('2026-12-09T17:00Z')
    archive=regional_model.load('TR_BSL')
    last=archive.iloc[-1].copy()
    last['mac_id']='SYNTHETIC-OUTSIDE-INFORMATION-CUTOFF'
    last['tarih_utc']=CAPTURE
    extra=pd.concat([archive,pd.DataFrame([last])],ignore_index=True)
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        original=regional_model.predict('TR_BSL',home,away,exact,
                  information_time=CAPTURE,calibration_challenger=True)
        monkeypatch.setattr(regional_model,'load',lambda _: extra)
        checked=regional_model.predict('TR_BSL',home,away,exact,
                  information_time=CAPTURE,calibration_challenger=True)
    assert checked['training_cutoff']=='2026-12-07T00:00:00+00:00'
    assert checked['tum_modeller']==original['tum_modeller']
    with pytest.raises(ValueError,match='predate tipoff'):
        regional_model.predict('TR_BSL',home,away,exact,information_time=exact)


def test_settle_by_stable_provider_and_reject_late_pair(tmp_path):
    directory, key=shadow.register(tmp_path,experiment.POLICY)
    upcoming,_=experiment.observations({'data':[item(1,'2026-12-07T16:00','preMatch')]},2026,CAPTURE,{})
    fixture=upcoming[0]
    pair={label:dict(league='TR_BSL',home=fixture['home'],away=fixture['away'],
          probabilities=p,class_labels=['home','away'],expected_home=85.,expected_away=70.,
          information_cutoff_utc=CAPTURE.isoformat(),eligible=True)
          for label,p in [('reference',[.7,.3]),('candidate',[.8,.2])]}
    pair_file=shadow.freeze(directory,key,fixture,pair,{},now=CAPTURE)
    final_clock=CAPTURE + pd.Timedelta(hours=7)
    _,results=experiment.observations({'data':[item(1,'2026-12-07T16:00','matchEnded',
                          {'homeScore':85,'awayScore':71})]},2026,final_clock,
                          {'2026:1':'changed-canonical-id'})
    report=shadow.evaluate(directory,results,now=final_clock,active=True)
    assert report['settled_games']==1 and report['pending']==0
    assert report['leagues'][0]['promotion_review_eligible'] is False
    assert {r['record_sha256'] for r in report['rows']}=={pair_file['sha256']}
    with pytest.raises(ValueError,match='pregame'):
        shadow.freeze(directory,key,fixture,pair,{},now=final_clock)
    saved=shadow.checked(json.loads(shadow.forecast_path(directory,fixture).read_text()))
    assert saved['recorded_at_utc']==CAPTURE.isoformat()
