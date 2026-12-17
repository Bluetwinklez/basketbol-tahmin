import json
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest

from bbtahmin.veri import ukraine


@pytest.fixture
def source(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    now=pd.Timestamp.now(tz='UTC')
    active=now.year if now.month>=7 else now.year-1
    called=[]
    def fetch(url,refresh=False):
        if url==ukraine.PAGE:
            return 'leagueID: 224'
        if url.endswith('script-federation.js'):
            return 'MBT.API.ApiId = "fixture"'
        q=parse_qs(urlparse(url).query)
        sid=q.get('request[0][param][season_id]',['111'])[0]
        called.append(sid)
        initial=q.get('request[0][param][season_id]') is None
        if initial:
            selected=' selected'
            options=[(str(active-2), '911'),(str(active-2), '912'),(str(active-1), '111'),
                     (str(active), '222')]
            sid='222'
            return '<select id="fixture-filter-season">'+''.join(
                f'<option value="{n}"{selected if n==sid else ""}>{y}-{int(y)+1}</option>'
                for y,n in options)+'</select>'
        return f'<select id="fixture-filter-season"><option value="{sid}" selected>ok</option></select>'
    monkeypatch.setattr(ukraine,'fetch',fetch)
    monkeypatch.setattr(ukraine,'widget_html',lambda text:text)
    monkeypatch.setattr(ukraine,'team_catalog',lambda html:{'A':'UKR_1','B':'UKR_2'})
    monkeypatch.setattr(ukraine,'fetch_bytes',lambda url,refresh: b'fake')
    def export(raw,year,catalog,captured,url,scheduled,*,diagnostics=None):
        row=dict(mac_id=f'UKR_{year}',lig='UKR',sezon=f'{year}-{str(year+1)[-2:]}',
                 tarih_utc=pd.Timestamp(year=year,month=9,day=1,tz='UTC'),
                 ev='UKR_1',dep='UKR_2',ev_skor=80,dep_skor=75)
        return ([row],[]) if not scheduled else ([],[])
    monkeypatch.setattr(ukraine,'parse_export',export)
    return active,called


def test_ambiguous_historical_year_does_not_abort_unambiguous_year(source):
    active,called=source
    result=ukraine.collect(first=active-2,last=active-1)
    assert result.mac_id.tolist()==[f'UKR_{active-1}']
    assert '911' not in called and '912' not in called
    with open('docs/kanit/competitions/UKR_collection.json',encoding='utf8') as file:
        report=json.load(file)
    assert report['errors'][0]['season']==f'{active-2}-{str(active-1)[-2:]}'
    assert report['errors'][0]['candidate_count']==2
    assert report['counts'][0]['year']==active-1


def test_backfill_does_not_call_an_ambiguous_only_range_a_success(source):
    active,called=source
    with pytest.raises(ValueError,match='No unambiguous'):
        ukraine.collect(first=active-2,last=active-2)
    assert '911' not in called and '912' not in called


def test_missing_current_season_still_fails(source,monkeypatch):
    active,_=source
    original=ukraine.fetch
    monkeypatch.setattr(ukraine,'fetch',lambda url,refresh=False:
        original(url,refresh).replace(f'{active}-{active+1}','unexpected'))
    with pytest.raises(ValueError,match='Missing or ambiguous FBU senior season'):
        ukraine.collect(first=active,last=active)


def test_scheduled_refresh_surfaces_gap_without_stopping_daily_forecasts(source,monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    from bbtahmin.veri import turkey,argentina
    from scripts import refresh_sports

    active,_=source
    Path('data/refresh').mkdir(parents=True)
    Path('data/refresh/known_missing.json').write_text('[]',encoding='utf8')
    actual_collect=ukraine.collect
    monkeypatch.setattr(turkey,'collect',lambda **kwargs: None)
    monkeypatch.setattr(argentina,'collect',lambda **kwargs: None)
    monkeypatch.setattr(ukraine,'collect',lambda **kwargs: actual_collect(active-2,active-1))
    called=[]
    monkeypatch.setattr(refresh_sports,'basketball_run',lambda **kwargs: called.append(kwargs) or {'sources':{}})
    assert refresh_sports.refresh(SimpleNamespace(sport='basketball',backfill=True))==1
    assert len(called)==1 and called[0]['update']
    report=json.loads(next(p for p in Path('data/refresh').glob('*.json') if p.name!='known_missing.json').read_text(encoding='utf8'))
    gap=report['basketball']['unexpected'][0]
    assert gap['league']=='UKR' and gap['stage']=='historical_backfill'
    assert gap['candidate_count']==2
