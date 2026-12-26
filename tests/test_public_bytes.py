import io
import os
import socket
import threading
import urllib.request

import pytest

from bbtahmin.veri.public_bytes import read_limited, replace_atomic


def test_read_limited_returns_bodies_up_to_the_limit():
    assert read_limited(io.BytesIO(b"x" * 10), 10) == b"x" * 10


def test_read_limited_rejects_oversized_bodies_instead_of_truncating():
    with pytest.raises(ValueError, match="exceeds 10 bytes"):
        read_limited(io.BytesIO(b"x" * 11), 10)


def test_replace_atomic_overwrites_and_leaves_no_staging_file(tmp_path):
    target = tmp_path / "cache" / "a.bin"
    replace_atomic(target, b"old")
    replace_atomic(target, b"new")
    assert target.read_bytes() == b"new"
    assert [p.name for p in target.parent.iterdir()] == ["a.bin"]


def test_failed_replace_keeps_the_previous_cache(tmp_path, monkeypatch):
    target = tmp_path / "a.bin"
    target.write_bytes(b"good")

    def broken_replace(src, dst):
        raise OSError("locked")

    monkeypatch.setattr("bbtahmin.veri.public_bytes.os.replace", broken_replace)
    with pytest.raises(OSError):
        replace_atomic(target, b"bad")
    assert target.read_bytes() == b"good"
    assert [p.name for p in tmp_path.iterdir()] == ["a.bin"]


def test_nba_release_download_rejects_a_non_parquet_body_and_keeps_the_cache(tmp_path, monkeypatch):
    from bbtahmin.veri import nba_kutu

    monkeypatch.setattr(nba_kutu, "ONBELLEK", tmp_path)
    good = io.BytesIO()
    import pandas as pd

    pd.DataFrame({"a": [1]}).to_parquet(good)
    (tmp_path / "team_box_2026.parquet").write_bytes(good.getvalue())

    class Body(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(nba_kutu.urllib.request, "urlopen", lambda *a, **k: Body(b"<html>503</html>"))
    with pytest.raises(Exception):
        nba_kutu._indir("espn_nba_team_boxscores", "team_box", 2026, yenile=True)
    assert (tmp_path / "team_box_2026.parquet").read_bytes() == good.getvalue()


def _serve_once(body, announced):
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)

    def answer():
        conn, _ = server.accept()
        with conn:
            conn.recv(4096)
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % announced + body)
        server.close()

    threading.Thread(target=answer, daemon=True).start()
    return f"http://127.0.0.1:{server.getsockname()[1]}/"


def test_read_limited_rejects_a_body_cut_short_of_content_length():
    url = _serve_once(b"x" * 16, 1000)
    with urllib.request.urlopen(url, timeout=5) as response:
        with pytest.raises(ValueError, match="ended after 16 bytes; 984 announced bytes are missing"):
            read_limited(response, 10_000)


def test_read_limited_accepts_a_complete_http_body():
    url = _serve_once(b"x" * 16, 16)
    with urllib.request.urlopen(url, timeout=5) as response:
        assert read_limited(response, 10_000) == b"x" * 16


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_replace_atomic_writes_ordinary_permissions(tmp_path):
    target = replace_atomic(tmp_path / "a.bin", b"x")
    assert target.stat().st_mode & 0o777 == 0o644
