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
        with pytest.raises(ValueError,match='Empty or (duplicate|invalid)|Invalid or duplicate'):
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
    saved=shadow.checked(json.loads(shadow.forecast_path(directory,fixture).read_text(encoding='utf8')))
    assert saved['recorded_at_utc']==CAPTURE.isoformat()


def test_round_api_uses_same_id_with_precise_source_and_rejects_wrong_round():
    fixture = dict(item(10, '2026-12-11T16:00', 'preMatch'), round=11)
    text = json.dumps({'Data':[fixture]})
    rows, finals = experiment.round_observations(text, 2026, CAPTURE, {}, 3986, 11)
    assert not finals
    assert rows[0]['event_id'] == 'TR_BSL_BID2026_10'
    assert rows[0]['source_url'] == 'https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=11&st=0'
    with pytest.raises(ValueError, match='wrong beIN round'):
        experiment.round_observations(text, 2026, CAPTURE, {}, 3986, 10)
    with pytest.raises(ValueError, match='Invalid publisher'):
        experiment.round_source('3986&extra=', 11)


def test_round_rollover_keeps_previous_final_and_ignores_bad_next_round(monkeypatch):
    fixture = item(1, '2026-12-11T16:00','preMatch')
    previous = dict(item(2,'2026-12-06T16:00','matchEnded',
                         {'homeScore': 91, 'awayScore': 73}), round=10)
    partial = dict(item(9,'2026-12-19T16:00','preMatch'), round=11)
    current = {'data':[fixture], 'orgData': {'activeRound':{'round':11, 'stageId':8},
        'activeSeason': {'id':3986, 'beinSportsFixtureWeekList': [
            {'round':n, 'stageId':8} for n in range(9,13) ]}}}
    monkeypatch.setattr(experiment, 'current_utc', lambda: CAPTURE)
    monkeypatch.setattr(turkey, 'next_data', lambda _html, _year: current)
    texts = {experiment.round_source(3986, 10):json.dumps({'Data':[previous]}),
             experiment.round_source(3986, 12):json.dumps({'Data':[partial]})}
    monkeypatch.setattr(turkey, 'fetch', lambda url, **_: texts.get(url,'mock-html'))
    _, upcoming, finals, coverage, errors = experiment.collect({})
    assert [row['provider_event_id'] for row in upcoming] == ['1']
    assert [(row['provider_event_id'], row['home_score']) for row in finals] == [('2',91)]
    assert len(finals[0]['source_sha256']) == 64
    assert {r['round'] for r in coverage} == {10,11}
    assert [(r['round'], r['error']) for r in errors] == [(12,'ValueError')]
    with pytest.raises(ValueError, match='not in the active'):
        experiment.collect({}, [14])


def test_rejected_final_does_not_reserve_the_append_only_slot(tmp_path, monkeypatch):
    fixture_time = '2026-12-07T16:00'
    now = pd.Timestamp('2026-12-08T00:30Z')
    directory, cohort = shadow.register(tmp_path, experiment.POLICY)
    fixtures, _ = experiment.observations({'data': [item(1, fixture_time, 'preMatch')]}, 2026, CAPTURE, {})
    fixture = fixtures[0]
    pair = {v: dict(league='TR_BSL', home=fixture['home'], away=fixture['away'],
                    probabilities=[.65, .35], class_labels=['home', 'away'],
                    expected_home=85., expected_away=71., information_cutoff_utc=CAPTURE.isoformat(),
                    eligible=True) for v in ('reference', 'candidate')}
    shadow.freeze(directory, cohort, fixture, pair, {}, now=CAPTURE)
    forecast_file = shadow.forecast_path(directory, fixture)
    original = forecast_file.read_bytes()
    score = {'homeScore': 85, 'awayScore': 71}
    _, bad = experiment.observations(
        {'data': [item(1, fixture_time, 'matchEnded', score, started='2026-12-07T23:30')]}, 2026, now, {})
    _, good = experiment.observations(
        {'data': [item(1, fixture_time, 'matchEnded', score)]}, 2026, now, {})
    current = bad
    monkeypatch.setattr(experiment, 'current_utc', lambda: now)
    monkeypatch.setattr(experiment, 'collect', lambda *_: (now, [], current, [], []))

    def cohort_report(summary):
        return next(r for r in summary['experiments'] if r['experiment_id'] == cohort)

    first = experiment.run(tmp_path)
    assert cohort_report(first)['settled_games'] == 0
    assert not list((directory / 'finals').glob('*.json'))
    assert 'Rescheduled' in first['skipped'][0]['reason']

    current = good
    second = experiment.run(tmp_path)
    assert cohort_report(second)['settled_games'] == 1
    [final_file] = (directory / 'finals').glob('*.json')
    final_bytes = final_file.read_bytes()

    current = bad
    again = experiment.run(tmp_path)
    assert cohort_report(again)['settled_games'] == 1
    assert not list((directory / 'held_finals').glob('*.json'))
    assert final_file.read_bytes() == final_bytes

    # An otherwise valid but different final still requires human review.
    current = [dict(good[0], away_score=91)]
    conflict = experiment.run(tmp_path)
    assert cohort_report(conflict)['settled_games'] == 0
    assert len(list((directory / 'held_finals').glob('*.json'))) == 1
    assert final_file.read_bytes() == final_bytes and forecast_file.read_bytes() == original
