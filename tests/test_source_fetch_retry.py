import hashlib
import io
from urllib.error import HTTPError
import pytest
from bbtahmin.veri import competitions as c

URL='https://example.org/results'


def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path)
    p=tmp_path/(hashlib.sha256(URL.encode()).hexdigest()+'.html');p.write_text('old')
    sleeps=[];monkeypatch.setattr(c.time,'sleep',sleeps.append)
    return p,sleeps


def test_transient_503_recovers_and_cached_read_does_not_download(tmp_path,monkeypatch):
    p,sleeps=setup(tmp_path,monkeypatch);calls=[]
    def get(*a,**k):
        calls.append(1)
        if len(calls)==1:raise HTTPError(URL,503,'unavailable',{},None)
        return io.BytesIO('new ü'.encode())
    monkeypatch.setattr(c.urllib.request,'urlopen',get)
    assert c.fetch(URL,True)=='new ü'
    assert c.fetch(URL)=='new ü' and len(calls)==2 and sleeps==[1]
    assert not list(tmp_path.glob('*.part'))


@pytest.mark.parametrize('status,headers,attempts',[(503,{},3),(403,{},1),(429,{},1),(503,{'Retry-After':'60'},1),(503,{'Retry-After':'Wed, 01 Jan 2030 00:00:00 GMT'},1)])
def test_failure_preserves_previous_cache_and_stays_failure(tmp_path,monkeypatch,status,headers,attempts):
    p,sleeps=setup(tmp_path,monkeypatch);calls=[]
    def get(*a,**k):
        calls.append(1);raise HTTPError(URL,status,'failure',headers,None)
    monkeypatch.setattr(c.urllib.request,'urlopen',get)
    with pytest.raises(HTTPError):c.fetch(URL,True)
    assert p.read_text(encoding='utf8')=='old' and len(calls)==attempts
    assert sleeps==([1,2] if attempts==3 else [])


@pytest.mark.parametrize('payload,error',[(b'\xff',UnicodeDecodeError),(b'x'*6_000_001,ValueError)], ids=['invalid-utf8', 'oversized'])
def test_invalid_response_does_not_poison_cache(tmp_path,monkeypatch,payload,error):
    p,_=setup(tmp_path,monkeypatch)
    monkeypatch.setattr(c.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(payload))
    with pytest.raises(error):c.fetch(URL,True)
    assert p.read_text(encoding='utf8')=='old'


@pytest.mark.parametrize('recover', [True, False])
def test_incomplete_read_discards_partial_bytes_and_bounds_retry(tmp_path, monkeypatch, recover):
    from http.client import IncompleteRead
    p, sleeps = setup(tmp_path, monkeypatch)
    responses = []
    class Broken(io.BytesIO):
        def read(self, *args):
            raise IncompleteRead(b'partial', 100)
    def get(*args, **kwargs):
        response = io.BytesIO(b'complete') if recover and responses else Broken()
        responses.append(response)
        return response
    monkeypatch.setattr(c.urllib.request, 'urlopen', get)
    if recover:
        assert c.fetch(URL, True) == 'complete'
        assert len(responses) == 2 and sleeps == [1]
    else:
        with pytest.raises(IncompleteRead): c.fetch(URL, True)
        assert p.read_text(encoding='utf8') == 'old'
        assert len(responses) == 3 and sleeps == [1, 2]
    assert all(r.closed for r in responses)
    assert not list(tmp_path.glob('*.part'))


class _ShortServer:
    """Announce a body length, send half of it, then close: a truncated real HTTP response."""

    def __enter__(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        self.hits = []
        hits = self.hits

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.path)
                self.send_response(200)
                self.send_header('Content-Length', '2000')
                self.end_headers()
                self.wfile.write(b'[' + b'1,' * 499)
                self.close_connection = True

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}'
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def _direct_urlopen(monkeypatch, module):
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    monkeypatch.setattr(module.urllib.request, 'urlopen', opener.open)


def test_truncated_page_is_retried_and_never_cached(tmp_path, monkeypatch):
    from http.client import IncompleteRead
    monkeypatch.setattr(c, 'ROOT', tmp_path)
    sleeps = []
    monkeypatch.setattr(c.time, 'sleep', sleeps.append)
    _direct_urlopen(monkeypatch, c)
    with _ShortServer() as server:
        url = server.url + '/fixtures'
        old = tmp_path / (hashlib.sha256(url.encode()).hexdigest() + '.html')
        old.write_text('old', encoding='utf8')
        with pytest.raises(IncompleteRead):
            c.fetch(url, True)
        with pytest.raises(IncompleteRead):
            c.fetch(url, cache=False)
        assert len(server.hits) == 6
    assert old.read_text(encoding='utf8') == 'old'
    assert sleeps == [1, 2, 1, 2]


def test_truncated_cba_page_is_not_cached(tmp_path, monkeypatch):
    from bbtahmin.veri import cba
    monkeypatch.setattr(cba, 'ROOT', tmp_path)
    _direct_urlopen(monkeypatch, cba)
    with _ShortServer() as server:
        monkeypatch.setattr(cba, 'BASE', server.url)
        with pytest.raises(ValueError, match='missing'):
            cba.fetch('/schedule')
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize('module_name,call', [('korea', lambda m: m.get('x', refresh=True)), ('iddaa', lambda m: m._get('x'))])
def test_truncated_json_feed_reports_truncation(tmp_path, monkeypatch, module_name, call):
    import importlib
    module = importlib.import_module(f'bbtahmin.veri.{module_name}')
    monkeypatch.chdir(tmp_path)
    _direct_urlopen(monkeypatch, module)
    with _ShortServer() as server:
        monkeypatch.setattr(module, 'BASE', server.url + '/')
        with pytest.raises(ValueError, match='missing'):
            call(module)
    assert not (tmp_path / 'data').exists()
