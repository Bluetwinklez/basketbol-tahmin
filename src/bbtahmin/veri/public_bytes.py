"""Bounded, cached public GETs for domestic JSON and spreadsheet feeds."""
import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path

# Upper bounds for one public response. Real payloads are far smaller (release parquet
# files are about 1 MB); the caps only stop a broken or hostile server from exhausting
# memory or disk in an unattended data workflow.
JSON_LIMIT = 16_000_000
PDF_LIMIT = 32_000_000
FILE_LIMIT = 64_000_000


def read_limited(response, limit, label='Response'):
    """Read at most ``limit`` bytes; raise instead of silently truncating.

    ``HTTPResponse.read(amt)`` returns what arrived when the server closes the connection
    before ``Content-Length`` bytes, where a plain ``read()`` raised ``IncompleteRead``. A
    short body would then be cached as if complete, so the remaining length is checked.
    """
    raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f'{label} exceeds {limit} bytes')
    remaining = getattr(response, 'length', None)
    if isinstance(remaining, int) and remaining > 0:
        raise ValueError(f'{label} ended after {len(raw)} bytes; {remaining} announced bytes are missing')
    return raw


def replace_atomic(path, raw):
    """Replace a cache file so readers see the old bytes or the new ones, never a mix."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, staged = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.part')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
        # mkstemp creates 0600 files; a cache file is ordinary repository data.
        os.chmod(staged, 0o644)
        os.replace(staged, path)
    finally:
        try:
            os.unlink(staged)
        except OSError:
            pass
    return path


def fetch_bytes(url, refresh=False, headers=None):
    path = Path('data/raw/domestic_feeds')/(hashlib.sha256(url.encode()).hexdigest()+'.bin')
    if refresh or not path.exists():
        request = urllib.request.Request(url, headers={'User-Agent': 'bbtahmin research', **(headers or {})})
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = read_limited(response, 8_000_000, 'Domestic response')
        replace_atomic(path, raw)
    return path.read_bytes()
