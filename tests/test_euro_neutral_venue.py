import json
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin import daily, euro_facts, prospective, tahmin

CAPTURE = "2026-05-22T12:00:00Z"
START = "2026-05-22T15:00:00Z"
SOURCE = "https://api-live.euroleague.net/v2/competitions/E/seasons/E2025/games"


def fixture(phase="FF", flag=False):
    game = dict(
        season={"code": "E2025"}, identifier="E2025_404", utcDate=START, played=False,
        local={"club": {"code": "OLY", "name": "Olympiacos"}},
        road={"club": {"code": "ULK", "name": "Fenerbahçe"}},
        confirmedDate=True, confirmedHour=True, gameStatus="Confirmed",
        phaseType={"code": phase}, isNeutralVenue=flag,
    )
    return euro_facts.facts({"data": [game], "total": 1}, CAPTURE, "E2025", SOURCE)[0][0]


def prediction():
    return dict(lig="E", ev="OLY", dep="ULK", tarih_utc=START, model="test",
                ev_kazanir=.75, ev_skor=85., dep_skor=75., fark=10., fark_80=[0, 20],
                toplam=160., toplam_80=[140, 180], selection_eligible=True)


def snapshot(fixtures):
    path = Path("data/schedules/E.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fixtures": fixtures, "results": []}), encoding="utf-8")


@pytest.mark.parametrize(("phase", "flag", "expected"), [("FF", False, True), ("RS", True, True), ("RS", False, False)])
def test_official_neutral_signal(phase, flag, expected):
    assert fixture(phase, flag).get("neutral_venue", False) is expected


def test_daily_does_not_invoke_home_model_for_neutral_game(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    snapshot([fixture()])
    calls = []
    def record(*args):
        calls.append(args)
        return [prediction()]
    monkeypatch.setattr(tahmin, "tahmin_et", record)
    report = daily.run(["E"], now="2026-05-22T12:30Z")
    assert not calls and not report["upcoming"]
    assert "Neutral venue" in report["skipped"][0]["reason"]
    assert not list(Path("rapor/daily/forecasts").glob("*.json"))


def test_daily_preserves_legacy_record_but_does_not_select_it(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = fixture()
    legacy = {k: v for k, v in f.items() if k != "neutral_venue"}
    path = Path("rapor/daily/forecasts/legacy.json")
    prospective.freeze([prediction()], [legacy], path, now="2026-05-22T12:15Z")
    before = path.read_bytes()
    snapshot([f])
    report = daily.run(["E"], now="2026-05-22T12:30Z")
    assert report["upcoming"][0]["record_status"] == "existing_immutable"
    assert not report["upcoming"][0]["selected"]
    assert path.read_bytes() == before
    assert prospective.verify(json.loads(before))


def test_regular_season_still_uses_standard_model(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    snapshot([fixture("RS", False)])
    monkeypatch.setattr(tahmin, "tahmin_et", lambda *args: [prediction()])
    report = daily.run(["E"], now="2026-05-22T12:30Z")
    assert report["upcoming"][0]["selected"]


def test_direct_freeze_refuses_neutral_official_fixture(tmp_path):
    out = tmp_path / "frozen.json"
    with pytest.raises(ValueError, match="Neutral venue"):
        prospective.freeze([prediction()], [fixture()], out, now="2026-05-22T12:30Z")
    assert not out.exists()


def test_generate_skips_neutral_before_model_call(tmp_path, monkeypatch):
    neutral = fixture()
    # Use a future time since generate takes the live clock.
    future = pd.Timestamp.now(tz="UTC") + pd.Timedelta(hours=6)
    neutral["start_utc"] = future.isoformat()
    source = tmp_path / "fixtures.json"
    source.write_text(json.dumps([neutral]), encoding="utf-8")
    monkeypatch.setattr(tahmin, "tahmin_et", lambda *args: pytest.fail("Neutral game reached home model"))
    with pytest.raises(ValueError, match="Not enough verified upcoming fixtures"):
        prospective.generate(source, tmp_path / "frozen.json", limit=1)
