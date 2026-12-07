import json
import os

import pytest

from bbtahmin import atomic
from bbtahmin.atomic import create_exclusive
from bbtahmin.daily import write_check


def test_creates_file_with_exact_bytes_and_leaves_no_staging_file(tmp_path):
    target = tmp_path / "forecasts" / "a.json"
    create_exclusive(target, '{"x": 1}')
    assert target.read_text(encoding="utf8") == '{"x": 1}'
    assert sorted(p.name for p in target.parent.iterdir()) == ["a.json"]


def test_refuses_to_replace_an_existing_file(tmp_path):
    target = tmp_path / "a.json"
    target.write_text("original", encoding="utf8")
    with pytest.raises(FileExistsError):
        create_exclusive(target, "replacement")
    assert target.read_text(encoding="utf8") == "original"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.json"]


def test_failed_write_leaves_neither_target_nor_staging_file(tmp_path, monkeypatch):
    def broken_fsync(fd):
        raise OSError("disk full")

    monkeypatch.setattr(atomic.os, "fsync", broken_fsync)
    target = tmp_path / "a.json"
    with pytest.raises(OSError, match="disk full"):
        create_exclusive(target, "payload")
    assert list(tmp_path.iterdir()) == []


def test_without_hard_links_falls_back_to_exclusive_create(tmp_path, monkeypatch):
    def no_links(src, dst):
        raise OSError("hard links unsupported")

    monkeypatch.setattr(atomic.os, "link", no_links)
    target = tmp_path / "a.json"
    create_exclusive(target, b"bytes")
    assert target.read_bytes() == b"bytes"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.json"]
    with pytest.raises(FileExistsError):
        create_exclusive(target, b"other")


def test_check_report_with_nan_leaves_no_truncated_file(tmp_path):
    with pytest.raises(ValueError):
        write_check(tmp_path, "20260101T000000Z", {"value": float("nan")})
    assert list(tmp_path.iterdir()) == []


def test_check_reports_sharing_a_timestamp_both_survive(tmp_path):
    write_check(tmp_path, "20260101T000000Z", {"run": 1})
    write_check(tmp_path, "20260101T000000Z", {"run": 2})
    runs = sorted(json.loads(p.read_text(encoding="utf8"))["run"] for p in tmp_path.glob("check_*.json"))
    assert runs == [1, 2]
    assert not [p for p in tmp_path.iterdir() if p.name.startswith(".")]


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_frozen_file_gets_ordinary_permissions(tmp_path):
    target = create_exclusive(tmp_path / "a.json", "x")
    assert target.stat().st_mode & 0o777 == 0o644


def test_staging_file_that_cannot_be_removed_does_not_fail_a_frozen_write(tmp_path, monkeypatch):
    real_unlink = os.unlink

    def held_open(path, *args, **kwargs):
        if str(path).endswith(".part"):
            raise PermissionError("held by a scanner")
        return real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(atomic.os, "unlink", held_open)
    target = create_exclusive(tmp_path / "a.json", "payload")
    assert target.read_text(encoding="utf8") == "payload"
