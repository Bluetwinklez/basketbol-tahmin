import json
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin import daily, runtime_history
from bbtahmin.veri import competitions


@pytest.fixture
def euro_refresh(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    clock = pd.Timestamp.now(tz="UTC")
    year = clock.year if clock.month >= 7 else clock.year - 1
    season = f"E{year}"
    game = {
        "identifier": f"{season}_1", "season": {"code": season},
        "utcDate": (clock - pd.Timedelta(days=1)).isoformat(),
        "local": {"club": {"code": "FEN", "name": "Fenerbahçe"}, "score": 81},
        "road": {"club": {"code": "ASV", "name": "ASVEL"}, "score": 80},
        "played": True, "gameStatus": "Confirmed",
    }
    scheduled = {
        **game, "identifier": f"{season}_2", "played": False,
        "utcDate": (clock + pd.Timedelta(days=1)).isoformat(),
        "confirmedDate": True, "confirmedHour": True,
    }
    Path("data").mkdir()
    pd.DataFrame(columns=["mac_id", "lig", "sezon", "tarih_utc", "ev", "dep", "ev_skor", "dep_skor"]).to_parquet(
        "data/maclar.parquet", index=False,
    )
    payload = {"data": [game, scheduled], "total": 2}
    monkeypatch.setattr(competitions, "fetch", lambda *args, **kwargs: json.dumps(payload).encode())
    assert daily.refresh(["E"])["E"]["status"] == "refreshed"
    paths = [Path("data/schedules/E.json"), runtime_history.PATH, runtime_history.PATH.with_suffix(".json")]
    return payload, year, {path: path.read_bytes() for path in paths}


@pytest.mark.parametrize("shape", ["missing_truncated", "bool", "float", "string", "mismatch", "empty", "object"])
def test_malformed_euro_envelope_preserves_all_last_good_files(euro_refresh, shape):
    payload, _, before = euro_refresh
    if shape == "missing_truncated":
        payload["data"].pop()  # A valid past final hides the missing future fixture.
        del payload["total"]
    elif shape == "bool":
        payload.update(total=True, data=payload["data"][:1])
    elif shape == "float":
        payload["total"] = 2.0
    elif shape == "string":
        payload["total"] = "2"
    elif shape == "mismatch":
        payload["data"].pop()
    elif shape == "empty":
        payload.update(total=0, data=[])
    else:
        payload.update(total=1, data={})
    outcome = daily.refresh(["E"])["E"]
    assert outcome["status"] == "failed"
    assert "envelope" in outcome["error"]
    assert {path: path.read_bytes() for path in before} == before


def test_missing_count_refused_by_direct_overlay_refresh(euro_refresh):
    payload, year, before = euro_refresh
    del payload["total"]
    with pytest.raises(ValueError, match="envelope"):
        runtime_history.refresh_europe(payload, pd.Timestamp.now(tz="UTC"), year=year)
    assert {path: path.read_bytes() for path in before} == before


def test_valid_verified_refresh_keeps_upcoming_fixture_and_final(euro_refresh):
    payload, _, before = euro_refresh
    fixture, final = daily.source_facts("E")
    assert [f["event_id"] for f in fixture] == [payload["data"][1]["identifier"]]
    assert [f["event_id"] for f in final] == [payload["data"][0]["identifier"]]
    assert len(pd.read_parquet(runtime_history.PATH)) == 1
    assert len(before) == 3


def test_failed_euro_refresh_does_not_freeze_from_preserved_snapshot(euro_refresh, monkeypatch):
    from bbtahmin import tahmin

    payload, _, _ = euro_refresh
    fixture_id = payload["data"][1]["identifier"]
    payload["data"].pop()
    del payload["total"]
    monkeypatch.setattr(tahmin, "tahmin_et", lambda *args: pytest.fail("Failed feed must not create a new forecast"))
    report = daily.run(["E"], update=True)
    assert report["sources"]["E"]["status"] == "failed"
    assert not report["upcoming"]
    assert any(row.get("event_id") == fixture_id and "Refresh failed" in row["reason"] for row in report["skipped"])
    assert not list(Path("rapor/daily/forecasts").glob("*.json"))
