from pathlib import Path

import pandas as pd
import pytest

from bbtahmin import runtime_history, shadow_models, tahmin


def row(event, when="2026-12-03T18:00:00Z", capture=None, home="H"):
    return dict(mac_id=event, lig="E", sezon="2026-27", tarih_utc=pd.Timestamp(when),
                ev=home, dep="A", ev_skor=81, dep_skor=80, captured_at_utc=capture)


@pytest.fixture
def records(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("data/recent").mkdir(parents=True)
    base = [row("base"), row("duplicate")]
    overlay = [
        row("before", capture="2026-12-04T13:59:59Z"),
        row("equal", capture="2026-12-04T14:00:00Z"),
        row("later", capture="2026-12-04T14:00:01Z"),
        row("naive", capture="2026-12-04T12:00:00"),
        row("missing"),
        row("duplicate", capture="2026-12-04T15:00:00Z", home="Wrong"),
    ]
    pd.DataFrame(base).to_parquet("data/maclar.parquet", index=False)
    pd.DataFrame(overlay).to_parquet(runtime_history.PATH, index=False)
    return "2026-12-04T14:00:00Z"


def test_as_of_uses_capture_not_only_match_date(records):
    actual = runtime_history.load(as_of=records)
    assert set(actual.mac_id) == {"base", "duplicate", "before", "equal"}
    assert set(actual.ev) == {"H"}


def test_live_compatibility_and_conflict_after_capture(records):
    with pytest.raises(ValueError, match="conflicts"):
        runtime_history.load(as_of="2026-12-04T16:00:00Z")
    with pytest.raises(ValueError, match="conflicts"):
        runtime_history.load()  # Explicit all-results analysis keeps existing behavior.


def test_naive_as_of_is_not_accepted(records):
    with pytest.raises(ValueError, match="timezone-aware"):
        runtime_history.load(as_of="2026-12-04T14:00:00")


def test_euro_reference_uses_one_clock_for_forecast_and_health(records, monkeypatch):
    from bbtahmin import quality
    inputs = []
    def reference(*args, as_of):
        inputs.append(as_of.isoformat())
        return [{"tarih_utc": "2026-12-04T17:00:00Z"}]
    def health(prediction, history, now=None):
        assert now.isoformat() == "2026-12-04T14:00:00+00:00"
        assert set(history.mac_id) == {"base", "duplicate", "before", "equal"}
        return {"diagnostic_gate_passed": True}
    monkeypatch.setattr(tahmin, "_tahmin_et", reference)
    monkeypatch.setattr(quality, "assess", health)
    tahmin.tahmin_et("E", [("H", "A")], "2026-12-04T17:00:00Z", as_of=records)
    assert inputs == ["2026-12-04T14:00:00+00:00"]


def test_euro_challenger_clock_reaches_overlay_before_feature_fit(records, monkeypatch):
    from bbtahmin import ozellik
    def features(data, **kwargs):
        assert set(data.mac_id) == {"base", "duplicate", "before", "equal", "SHADOW_QUERY"}
        raise RuntimeError("Past-only features checked")
    monkeypatch.setattr(ozellik, "build_features", features)
    with pytest.raises(RuntimeError, match="Past-only"):
        shadow_models.slow_form("E", dict(start_utc="2026-12-04T17:00:00Z", home="H", away="A"),
                                pd.Timestamp(records), dict(variant="baseline"))


def test_euro_core_and_shadow_withhold_capture_day_even_for_later_fixture(records, monkeypatch):
    from bbtahmin import ozellik

    path = Path("data/maclar.parquet")
    extra = pd.DataFrame([row("same-day", when="2026-12-04T09:00:00Z"),
                          row("after-clock", when="2026-12-05T10:00:00Z")])
    pd.concat([pd.read_parquet(path), extra], ignore_index=True).to_parquet(path, index=False)

    def features(data, **kwargs):
        assert not {"same-day", "after-clock", "later"}.intersection(data.mac_id)
        assert "equal" in data.mac_id.tolist()
        raise RuntimeError("Date cutoff checked")

    monkeypatch.setattr(tahmin, "parametreler", lambda *a, **k: ({"k": 20, "home_advantage": 50, "shrink": .25}, .2))
    monkeypatch.setattr(tahmin, "build_features", features)
    monkeypatch.setattr(ozellik, "build_features", features)
    with pytest.raises(RuntimeError, match="Date cutoff checked"):
        tahmin._tahmin_et("E", [("H", "A")], "2026-12-06T17:00:00Z", as_of=pd.Timestamp(records))
    with pytest.raises(RuntimeError, match="Date cutoff checked"):
        shadow_models.slow_form("E", dict(start_utc="2026-12-06T17:00:00Z", home="H", away="A"),
                                pd.Timestamp(records), dict(variant="baseline"))
