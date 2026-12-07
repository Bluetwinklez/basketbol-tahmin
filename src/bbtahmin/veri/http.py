import hashlib
import json
import os
import subprocess
import tempfile
import time
from collections import deque
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from .public_bytes import FILE_LIMIT, replace_atomic

AGENT = 'BBTahminResearch/0.1 (local basketball research)'
# Görev üst sınırı dakikada 15; ilk koşu 15/dk ile 429 aldığı için daha düşük tutulur.
MIN_SPACING = 6.1
PER_MINUTE = 10
# Statuses that describe the resource itself. Anything else (429, 5xx) is transient: it must
# not replace a good cached copy, and a later run must ask again instead of failing forever.
LASTING = frozenset({200, 404, 410})


class HTTPStatusError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class CachedHTTP:
    def __init__(self):
        self.calls = deque()
        self.last_call = 0
        self.robots = {}
        self.events = []
        self.blocked = set()
        self.last_url = None  # yönlendirme sonrası son adres

    def get(self, url, nba=False, robots=True, refresh=False):
        key = hashlib.sha256(url.encode()).hexdigest()
        path = Path('data/raw') / urlparse(url).netloc / key
        path.parent.mkdir(parents=True, exist_ok=True)
        meta_path = path.with_suffix('.json')
        if not refresh and path.exists() and meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text('utf8'))
                status = meta['status']
            except (ValueError, KeyError, TypeError):
                status = None  # unreadable metadata from an interrupted write: fetch again
            if status == 200:
                self.events.append(dict(url=url, cached=True, status=status))
                self.last_url = meta.get('url', url)
                return path.read_bytes()
            if status in LASTING:
                raise HTTPStatusError(status, f"Önbellekte HTTP {status}: {url}")
        if urlparse(url).netloc in self.blocked:
            raise RuntimeError(f'HTTP 429 sonrası bu oturumda kaynak durduruldu: {url}')
        if robots:
            origin = f'{urlparse(url).scheme}://{urlparse(url).netloc}'
            if origin not in self.robots:
                self.robots[origin] = self._robots(origin, nba)
            if not self.robots[origin].can_fetch(AGENT, url):
                raise RuntimeError(f'robots.txt engeli: {url}')
        if nba:
            now = time.monotonic()
            while self.calls and now-self.calls[0] >= 60:
                self.calls.popleft()
            delay = max(0, MIN_SPACING-(now-self.last_call))
            if len(self.calls) >= PER_MINUTE:
                delay = max(delay, 60.1-(now-self.calls[0]))
            time.sleep(delay)
            self.last_call = time.monotonic()
            self.calls.append(self.last_call)
        fd, staged = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.part')
        os.close(fd)
        try:
            result = subprocess.run(['node','scripts/fetch.mjs',url,staged,AGENT,str(FILE_LIMIT)],
                                    capture_output=True,text=True,timeout=55)
            if result.returncode:
                raise RuntimeError(f'{url}: {result.stderr}')
            meta = json.loads(result.stdout)
            meta['requested_url'] = url
            status = meta['status']
            self.last_url = meta.get('url', url)
            self.events.append(dict(url=url,cached=False,status=status))
            if status == 429:
                self.blocked.add(urlparse(url).netloc)
            if status in LASTING:
                # Drop the old status first: an interruption then leaves a cache miss, never a
                # new body under an old status or an old body under a new one.
                meta_path.unlink(missing_ok=True)
                os.chmod(staged, 0o644)
                os.replace(staged, path)
                replace_atomic(meta_path, json.dumps(meta,indent=2).encode('utf8'))
            if status != 200:
                raise HTTPStatusError(status, f"HTTP {status}: {url}")
            return path.read_bytes()
        finally:
            try:
                os.unlink(staged)
            except OSError:
                pass

    def _robots(self, origin, nba):
        """Read an origin's robots.txt with RFC 9309 status rules.

        A 4xx other than 429 means the file is unavailable and no rules apply; API hosts such
        as site.api.espn.com answer every unrouted path, robots.txt included, with 403. A 429,
        a 5xx or a transport failure leaves the rules unknown, so nothing on the origin is
        fetched in this session.
        """
        parser = RobotFileParser()
        try:
            raw = self.get(origin+'/robots.txt', nba=nba, robots=False)
        except HTTPStatusError as exc:
            if not (400 <= exc.status < 500 and exc.status != 429):
                raise
            parser.allow_all = True
            parser.modified()
            return parser
        parser.parse(raw.decode('utf8', errors='replace').splitlines())
        return parser
