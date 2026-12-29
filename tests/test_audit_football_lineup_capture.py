from copy import deepcopy
from datetime import datetime
import pytest
from scripts.audit_football_lineup_capture import validate_summary

FIX = dict(provider_event_id='99',start_utc='2026-12-26T15:00:00+00:00',reference_recorded_at_utc='2026-12-23T00:00:00+00:00')
TEAMS = {'home':'1','away':'2'}


def payload():
    c = dict(id='99',date=FIX['start_utc'],competitors=[dict(homeAway=s,team={'id':v}) for s,v in TEAMS.items()],
             status={'type':dict(state='pre',name='STATUS_SCHEDULED',completed=False)})
    return dict(header={'id':'99','competitions':[c]}, rosters=[
        dict(homeAway=s,team={'id':v},roster=[dict(athlete={'id':str(i+int(v)*100)},starter=i<11) for i in range(20)])
        for s,v in TEAMS.items()])


def test_complete_and_missing():
    j=payload()
    at=datetime.fromisoformat('2026-12-26T14:15:00+00:00')
    assert len(validate_summary(j,FIX,TEAMS,at)['home']['starters'])==11
    j['rosters'][1].pop('roster')
    assert set(validate_summary(j,FIX,TEAMS,at))=={'home'}


def test_guard():
    at=datetime.fromisoformat('2026-12-26T14:30:00+00:00')
    for mutate in (
        lambda j:j['header']['competitions'][0]['status']['type'].update(state='in'),
        lambda j:j['rosters'][0]['team'].update(id='2'),
        lambda j:j['rosters'][0]['roster'][0].update(starter='true'),
        lambda j:j['rosters'][0]['roster'][0].update(starter=False),
        lambda j:j['rosters'][1]['roster'][0].update(athlete={'id':'100'}),
    ):
        j=deepcopy(payload());mutate(j)
        with pytest.raises(ValueError):
            validate_summary(j,FIX,TEAMS,at)
    with pytest.raises(ValueError,match='Outside'):
        validate_summary(payload(),FIX,TEAMS,datetime.fromisoformat('2026-12-26T14:30:01+00:00'))
