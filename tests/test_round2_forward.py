from pathlib import Path

import pandas as pd
import pytest

from scripts import round2_forward as forward
from scripts.round2_sources import read, write


def test_record_preserves_first_pair_and_rejects_late(tmp_path, monkeypatch):
    stamp = pd.Timestamp("2026-12-06T12:00Z")
    monkeypatch.setattr(forward, "now", lambda: stamp)
    row = dict(event_id="E1", kickoff="2026-12-06T13:00Z", model_home=0.6)
    forward.record(tmp_path, row.copy())
    forward.record(tmp_path, dict(row, model_home=0.8))
    assert read(tmp_path / "predictions/E1.json", {})["model_home"] == 0.6
    forward.record(tmp_path, dict(row, event_id="late", kickoff=stamp.isoformat()))
    assert not (tmp_path / "predictions/late.json").exists()


def test_agreed_and_conflicting_provider_finals(tmp_path, monkeypatch):
    fixture = dict(
        event_id="EN1_x",
        league="EN1",
        home="h",
        away="a",
        kickoff="2026-12-01T12:00:00Z",
        frozen_utc="2026-11-30T12:00Z",
        source={"provider_event_id": "123"},
    )
    history = pd.DataFrame(
        [
            dict(
                **{k: fixture[k] for k in ("event_id", "league", "home", "away")},
                status="final",
                home_goals=2,
                away_goals=1,
                source_url="publisher",
            )
        ]
    )
    fact = dict(
        status="final",
        event_id="EN1_x",
        league="EN1",
        home="h",
        away="a",
        provider_event_id="123",
        source_url="https://www.espn.com/soccer/game/_/gameId/123",
        start_utc=fixture["kickoff"],
        captured_at="2026-12-01T15:00:00Z",
        home_score=2,
        away_score=1,
    )
    from bbtahmin.football.fixture_confirmation import SETTLEMENT_SPEC

    path = tmp_path / "data/football_fixture_checks/settlement_finals.json"
    monkeypatch.setattr(forward, "now", lambda: pd.Timestamp("2026-12-02T00:00Z"))
    for goals in (2, 3):
        write(
            path,
            dict(
                spec=SETTLEMENT_SPEC,
                fixtures={"EN1:123": [dict(fact, home_score=goals)]},
            ),
        )
        finals, review = forward.settle(tmp_path, {"EN1_x": fixture}, history, [])
        if goals == 2:
            assert finals["EN1_x"]["score"] == [2, 1] and not review
        else:
            assert not finals and "EN1_x" in review


def test_paired_double_chance_panel():
    p = [0.44, 0.31, 0.25]
    q = forward.double_chance(p, 1.4, 1)
    assert sum(q) == pytest.approx(1)
    row = dict(
        event_id="DE1_1",
        league="DE1",
        kickoff="2026-12-01T12:00Z",
        picks=["12", "1X", "1X"],
        reference=p,
        candidate=q,
    )
    panel = forward.report({"DE1_1": row}, {"DE1_1": {"score": [1, 1]}})["DE1"]
    assert (
        panel["counts"]["fixed"] == 1
        and panel["counts"]["broken"] == 0
        and not panel["review_ready"]
    )
