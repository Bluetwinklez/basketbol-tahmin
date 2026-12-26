import asyncio
import json

import pandas as pd
import pytest


def test_readonly_mcp_discovery_and_local_dataset_call(tmp_path,monkeypatch):
    pytest.importorskip('mcp.server',reason='Install .[mcp] to run the protocol test')
    from mcp import Client
    from bbtahmin.mcp_server import create_server
    (tmp_path/'data').mkdir()
    pd.DataFrame([dict(mac_id='m',lig='NBA',tarih_utc=pd.Timestamp('2026-01-01',tz='UTC'))]).to_parquet(tmp_path/'data/maclar.parquet')
    def no_network(*args,**kwargs):
        raise AssertionError('Local MCP calls must not fetch providers')
    monkeypatch.setattr('urllib.request.urlopen',no_network)
    async def check():
        async with Client(create_server(tmp_path)) as client:
            tools=(await client.list_tools()).tools
            assert {t.name for t in tools}=={
                'dataset_status','bulletin_events','predict_bulletin_event','bulletin_history',
                'predict_live_cba','research_results','football_status','predict_football',
                'live_scorecard','experiment_status','refresh_health',
            }
            assert all(t.annotations.read_only_hint for t in tools)
            result=await client.call_tool('dataset_status',{})
            assert not result.is_error
            value=result.structured_content or json.loads(result.content[0].text)
            assert value['games']==1 and value['leagues']=={'NBA':1}
            football=await client.call_tool('football_status',{})
            assert not football.is_error
            result=await client.call_tool('bulletin_history',{'event_id':'not-present'})
            assert not result.is_error
            value=result.structured_content or json.loads(result.content[0].text)
            assert value['observations']==0
            for tool_name in ('live_scorecard','experiment_status','refresh_health'):
                missing=await client.call_tool(tool_name,{})
                assert not missing.is_error
                payload=missing.structured_content or json.loads(missing.content[0].text)
                assert payload['available'] is False

            (tmp_path/'docs/kanit/live_scorecard').mkdir(parents=True)
            (tmp_path/'docs/kanit/live_scorecard/scorecard.json').write_text(
                json.dumps({'spec':'live-scorecard-v1','data_cutoff_utc':'2026-12-06T00:00:00+00:00','sports':{}}),
                encoding='utf8',
            )
            (tmp_path/'docs/kanit/experiment_status').mkdir(parents=True)
            (tmp_path/'docs/kanit/experiment_status/status.json').write_text(
                json.dumps({'spec':'paired-forward-status-v1','active_experiment_id':'exp1','experiments':[]}),
                encoding='utf8',
            )
            (tmp_path/'data/refresh').mkdir(parents=True)
            (tmp_path/'data/refresh/known_missing.json').write_text(
                json.dumps([{'sport':'basketball','league':'NBA','reason':'blocked','review_by':'2099-01-01'}]),
                encoding='utf8',
            )
            sc=await client.call_tool('live_scorecard',{})
            assert not sc.is_error and (sc.structured_content or json.loads(sc.content[0].text))['spec']=='live-scorecard-v1'
            ex=await client.call_tool('experiment_status',{})
            assert not ex.is_error and (ex.structured_content or json.loads(ex.content[0].text))['active_experiment_id']=='exp1'
            rh=await client.call_tool('refresh_health',{})
            assert not rh.is_error and (rh.structured_content or json.loads(rh.content[0].text))['known_missing']['total']==1
    asyncio.run(check())
