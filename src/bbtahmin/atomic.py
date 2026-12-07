"""Create-once files that are never visible half-written.

Frozen forecasts are append-only: once a file exists it may never change. A plain
``open(path, 'x')`` followed by ``json.dump`` breaks that promise on failure, because
an exception mid-serialisation (``allow_nan=False``), a full disk or a killed process
leaves a truncated file that no later run may replace. ``create_exclusive`` writes the
complete payload to a temporary file in the same directory, flushes it to disk and
only then links it into place, so the target either does not exist or is complete.
"""

import os
import tempfile
from pathlib import Path


def create_exclusive(path, data, encoding="utf8"):
    """Atomically create ``path`` with ``data``; raise FileExistsError if it exists."""
    path = Path(path)
    raw = data.encode(encoding) if isinstance(data, str) else bytes(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    fd, staged = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            # A hard link creates the name atomically and refuses to replace an existing file.
            os.link(staged, path)
        except FileExistsError:
            raise
        except OSError:
            # Filesystems without hard links: exclusive create of the fully prepared bytes.
            _write_new(path, raw)
    finally:
        try:
            os.unlink(staged)
        except FileNotFoundError:
            pass
    return path


def _write_new(path, raw):
    try:
        with path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        raise
    except BaseException:
        path.unlink(missing_ok=True)
        raise
