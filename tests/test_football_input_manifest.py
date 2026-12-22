import gzip
import hashlib
import json

import pandas as pd
import pytest

from bbtahmin.football import daily
from bbtahmin.football.data import load, row, write_json
from bbtahmin.football.input_manifest import save_input_manifest


def zipped(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps({"rows": rows}).encode(), mtime=0))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_archive_capture_tracks_only_bytes_consumed(tmp_path):
    match = row("EN1", "2026-27", "2026-08-01", "A", "B", [2, 1], "fixture", "2026-08-02")
    digest = zipped(tmp_path / "EN1_2026-27.json.gz", [match])
    overlay = zipped(tmp_path / "licensed_overlays/empty.json.gz", [])
    review = tmp_path / "fixture_reviews.json"
    write_json(review, {"spec": "football-fixture-reviews-v1", "reviews": {}})
    write_json(tmp_path / "collection.json", {"ignored_by_loader": True})
    files = {}
    assert load(tmp_path, input_files=files).iloc[0].event_id == match["event_id"]
    assert files == {"EN1_2026-27.json.gz": digest, "licensed_overlays/empty.json.gz": overlay,
                     "fixture_reviews.json": hashlib.sha256(review.read_bytes()).hexdigest()}
    unlicensed = {}
    load(tmp_path, include_licensed=False, input_files=unlicensed)
    assert unlicensed == {"EN1_2026-27.json.gz": digest}


def test_create_once_and_fail_closed_on_mismatch(tmp_path):
    checksum = save_input_manifest(tmp_path, {"b": "2", "a": "1"}, "frame")
    assert save_input_manifest(tmp_path, {"a": "1", "b": "2"}, "frame") == checksum
    path = tmp_path / "input_manifests" / (checksum + ".json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == checksum
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="input manifest mismatch"):
        save_input_manifest(tmp_path, {"a": "1", "b": "2"}, "frame")
    assert path.read_bytes() == b"corrupt"


def test_daily_freeze_links_real_archive_receipt_and_keeps_legacy_bytes(tmp_path):
    root = tmp_path / "football"
    archive = root / "EN1_2026-27.json.gz"
    output = tmp_path / "ledger"
    now = "2026-10-25T12:00Z"
    capture = "2026-10-25T11:00Z"
    history = [
        row("EN1", "2026-27", (pd.Timestamp("2026-04-25") + pd.Timedelta(days=i)).date().isoformat(),
            "A" if i % 2 else "B", "B" if i % 2 else "A", [i % 4, i % 3], "fixture", capture)
        for i in range(160)
    ]
    cases = [row("EN1", "2026-27", day, "A", "B", None, "fixture", capture)
             for day in ("2026-10-26", "2026-10-28", "2026-10-29")]
    archive_sha = zipped(archive, history + cases)
    write_json(root / "collection.json", dict(checked_at_utc=capture, errors=[]))
    output.joinpath("forecasts").mkdir(parents=True)
    legacy = dict(spec="football-prospective-v1", recorded_at_utc="2026-10-24T12:00Z",
                  fixture=cases[0], prediction={})
    legacy_path = output / "forecasts" / (cases[0]["event_id"] + ".json")
    write_json(legacy_path, dict(legacy, payload_sha256=daily.digest(legacy)))
    original = legacy_path.read_bytes()
    daily.run(root=root, output=output, now=now, require_fixture_confirmation=False)
    assert legacy_path.read_bytes() == original
    manifests = list((output / "input_manifests").glob("*.json"))
    assert len(manifests) == 1
    manifest = json.loads(manifests[0].read_bytes())
    assert manifest["files"] == {"EN1_2026-27.json.gz": archive_sha}
    for case in cases[1:]:
        path = output / "forecasts" / (case["event_id"] + ".json")
        frozen = json.loads(path.read_bytes())
        assert frozen["archive_input_manifest_sha256"] == manifests[0].stem
        assert frozen["archive_sha256"] == manifest["archive_sha256"]
        assert frozen.pop("payload_sha256") == daily.digest(frozen)
