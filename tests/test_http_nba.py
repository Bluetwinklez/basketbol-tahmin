import os
import pytest
import json
from pathlib import Path
from bbtahmin.veri.http import CachedHTTP

def test_rate_limit_and_fixed_spacing(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    clock=[100.]
    starts=[]
    monkeypatch.setattr('time.monotonic',lambda:clock[0])
    monkeypatch.setattr('time.sleep',lambda n:clock.__setitem__(0,clock[0]+n))
    def fake_run(args,**kwargs):
        starts.append(clock[0])
        Path(args[3]).write_bytes(b'ok')
        class Result:
            returncode=0
            stdout=json.dumps({'status':200,'url':args[2]})
        return Result()
    monkeypatch.setattr('subprocess.run',fake_run)
    http=CachedHTTP()
    for i in range(40):
        http.get(f'https://example.test/{i}',nba=True,robots=False)
    assert all(b-a>=6.099 for a,b in zip(starts,starts[1:]))
    assert all(sum(t<=s<t+60 for s in starts)<=10 for t in starts)

def test_429_stops_host(tmp_path,monkeypatch):
    import pytest
    monkeypatch.chdir(tmp_path)
    calls=[]
    def fake_run(args,**kwargs):
        calls.append(args)
        Path(args[3]).write_bytes(b'blocked')
        class Result:
            returncode=0
            stdout=json.dumps({'status':429,'url':args[2]})
        return Result()
    monkeypatch.setattr('subprocess.run',fake_run)
    http=CachedHTTP()
    with pytest.raises(RuntimeError,match='429'):http.get('https://example.test/a',robots=False)
    with pytest.raises(RuntimeError,match='429'):http.get('https://example.test/b',robots=False)
    assert len(calls)==1

def test_explicit_refresh_replaces_stale_success_cache(tmp_path,monkeypatch):
    import hashlib
    monkeypatch.chdir(tmp_path)
    url='https://example.test/current-season'
    path=Path('data/raw/example.test')/hashlib.sha256(url.encode()).hexdigest()
    path.parent.mkdir(parents=True)
    path.write_bytes(b'old')
    path.with_suffix('.json').write_text('{"status":200}')
    calls=[]
    def fake_run(args,**kwargs):
        calls.append(args)
        Path(args[3]).write_bytes(b'new')
        class Result:
            returncode=0
            stdout=json.dumps({'status':200,'url':args[2]})
        return Result()
    monkeypatch.setattr('subprocess.run',fake_run)
    http=CachedHTTP()
    assert http.get(url,robots=False)==b'old'
    assert http.get(url,robots=False,refresh=True)==b'new'
    assert http.get(url,robots=False)==b'new'
    assert len(calls)==1

def test_nba_schedule_fixture():
    from bbtahmin.veri.nba_bref import collect
    base='<div class="filter"><a href="/leagues/NBA_2025_games-october.html">Oct</a></div>'
    body='<table id="schedule"><tbody><tr>'
    fields={'date_game':'date','game_start_time':'7:30p','home_team_name':'Boston Celtics',
        'visitor_team_name':'New York Knicks','home_pts':'132','visitor_pts':'109','overtimes':''}
    for key,value in fields.items():
        extra=' csk="202410220BOS"' if key=='date_game' else ''
        body+=f'<td data-stat="{key}"{extra}>{value}</td>'
    body+='</tr></tbody></table>'
    class HTTP:
        def get(self,url,**kwargs):return (base if url.endswith('games.html') else body).encode()
    rows,details=collect(HTTP(),2024)
    assert len(rows)==1 and rows[0]['ev']=='BOS' and not details['partial']
    assert rows[0]['tarih_utc'].isoformat()=='2024-10-22T23:30:00+00:00'

    base2='<div class="filter"><a href="/leagues/NBA_2025_games-april.html">Apr</a><a href="/leagues/NBA_2025_games-may.html">May</a></div>'
    april=body.replace('202410220BOS','202504180BOS').replace('<tbody>','<tbody><tr><th>Playoffs</th></tr>')
    may=body.replace('202410220BOS','202505010BOS')
    class MultiHTTP:
        def get(self,url,**kwargs):
            return (base2 if url.endswith('games.html') else april if 'april' in url else may).encode()
    postseason,_=collect(MultiHTTP(),2024)
    assert len(postseason)==2 and all(r['asama']=='playoff' for r in postseason)


def _cache_paths(url):
    import hashlib
    path=Path('data/raw/example.test')/hashlib.sha256(url.encode()).hexdigest()
    return path,path.with_suffix('.json')


def _fake_fetch(status,body,calls):
    def fake_run(args,**kwargs):
        calls.append(args)
        Path(args[3]).write_bytes(body)
        class Result:
            returncode=0
            stdout=json.dumps({'status':status,'url':args[2]})
        return Result()
    return fake_run


def test_transient_failure_on_refresh_keeps_the_good_cache(tmp_path,monkeypatch):
    import pytest
    monkeypatch.chdir(tmp_path)
    url='https://example.test/current-season'
    path,meta=_cache_paths(url)
    path.parent.mkdir(parents=True)
    path.write_bytes(b'good')
    meta.write_text('{"status":200}')
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_fetch(503,b'<h1>busy</h1>',calls))
    http=CachedHTTP()
    with pytest.raises(RuntimeError,match='HTTP 503'):
        http.get(url,robots=False,refresh=True)
    assert http.get(url,robots=False)==b'good'
    assert len(calls)==1
    assert sorted(p.name for p in path.parent.iterdir())==sorted([path.name,meta.name])


def test_transient_failure_cached_by_an_older_run_is_fetched_again(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    url='https://example.test/old-season'
    path,meta=_cache_paths(url)
    path.parent.mkdir(parents=True)
    path.write_bytes(b'busy')
    meta.write_text('{"status":503}')
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_fetch(200,b'fresh',calls))
    assert CachedHTTP().get(url,robots=False)==b'fresh'
    assert json.loads(meta.read_text(encoding='utf8'))['status']==200
    assert len(calls)==1


def test_missing_page_is_remembered(tmp_path,monkeypatch):
    import pytest
    monkeypatch.chdir(tmp_path)
    url='https://example.test/gone'
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_fetch(404,b'not found',calls))
    with pytest.raises(RuntimeError,match='HTTP 404'):
        CachedHTTP().get(url,robots=False)
    with pytest.raises(RuntimeError,match='Önbellekte HTTP 404'):
        CachedHTTP().get(url,robots=False)
    assert len(calls)==1


def test_unreadable_cache_metadata_is_a_miss(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    url='https://example.test/interrupted'
    path,meta=_cache_paths(url)
    path.parent.mkdir(parents=True)
    path.write_bytes(b'partial')
    meta.write_text('{"sta')
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_fetch(200,b'whole',calls))
    assert CachedHTTP().get(url,robots=False)==b'whole'


def test_fetch_script_refuses_an_oversized_body(tmp_path):
    import shutil
    import subprocess
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import pytest
    node=shutil.which('node')
    if node is None:
        pytest.skip('node is not installed')

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()  # no Content-Length: the limit must hold while streaming
            for _ in range(64):
                self.wfile.write(b'x'*1024)

        def log_message(self,*args):
            pass

    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        script=Path(__file__).resolve().parents[1]/'scripts'/'fetch.mjs'
        url=f'http://127.0.0.1:{server.server_address[1]}/big'
        target=tmp_path/'body'
        env={k:v for k,v in os.environ.items() if not k.upper().endswith('_PROXY')}
        small=subprocess.run([node,str(script),url,str(target),'test','4096'],capture_output=True,text=True,timeout=60,env=env)
        assert small.returncode==1 and 'exceeds 4096 bytes' in small.stderr
        assert not target.exists()
        enough=subprocess.run([node,str(script),url,str(target),'test','1000000'],capture_output=True,text=True,timeout=60,env=env)
        assert enough.returncode==0, enough.stderr
        assert json.loads(enough.stdout)['status']==200 and target.stat().st_size==64*1024
    finally:
        server.shutdown()
        server.server_close()


def _fake_site(robots_status,robots_body,calls):
    def fake_run(args,**kwargs):
        url=args[2];calls.append(url)
        status,body=(robots_status,robots_body) if url.endswith('/robots.txt') else (200,b'page')
        Path(args[3]).write_bytes(body)
        class Result:
            returncode=0
            stdout=json.dumps({'status':status,'url':url})
        return Result()
    return fake_run


@pytest.mark.parametrize('status',[401,403,404,410])
def test_unavailable_robots_file_means_no_rules(tmp_path,monkeypatch,status):
    # RFC 9309 2.3.1.3: site.api.espn.com answers every unrouted path with 403.
    monkeypatch.chdir(tmp_path)
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_site(status,b'<h1>Access Denied</h1>',calls))
    assert CachedHTTP().get('https://example.test/apis/schedule')==b'page'
    assert CachedHTTP().get('https://example.test/apis/schedule',refresh=True)==b'page'
    assert calls.count('https://example.test/robots.txt')==(1 if status in (404,410) else 2)


@pytest.mark.parametrize('status',[429,500,503])
def test_unreachable_robots_file_stops_the_origin(tmp_path,monkeypatch,status):
    monkeypatch.chdir(tmp_path)
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_site(status,b'busy',calls))
    with pytest.raises(RuntimeError,match=f'HTTP {status}'):
        CachedHTTP().get('https://example.test/apis/schedule')
    assert calls==['https://example.test/robots.txt']


def test_robots_rules_are_obeyed(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls=[]
    monkeypatch.setattr('subprocess.run',_fake_site(200,b'User-agent: *\nDisallow: /private/\n',calls))
    http=CachedHTTP()
    assert http.get('https://example.test/public')==b'page'
    with pytest.raises(RuntimeError,match='robots.txt engeli'):
        http.get('https://example.test/private/x')
    assert calls==['https://example.test/robots.txt','https://example.test/public']
