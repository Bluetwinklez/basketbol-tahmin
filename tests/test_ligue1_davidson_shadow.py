import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from scripts import run_ligue1_davidson_shadow as shadow


def fixture(**updates):
    result = dict(league="FR1", event_id="fr1-1", season_year=2026,
                  provider_event_id="1234", provider_home_id="1", provider_away_id="2",
                  home="home", away="away", start_utc="2026-11-30T20:00:00+00:00",
                  captured_at="2026-11-29T06:30:00+00:00", status="scheduled",
                  source_url="https://www.espn.com/soccer/game/_/gameId/1234")
    return dict(result, **updates)


def test_ligue1_window_is_the_preceding_utc_date():
    assert shadow.in_window(fixture(), pd.Timestamp("2026-11-29T00:01:00Z"))
    assert shadow.in_window(fixture(), pd.Timestamp("2026-11-29T23:59:00Z"))
    assert not shadow.in_window(fixture(), pd.Timestamp("2026-11-30T00:00:00Z"))
    assert not shadow.in_window(fixture(), pd.Timestamp("2026-11-28T23:59:00Z"))
    assert not shadow.in_window(fixture(league="EN1"), pd.Timestamp("2026-11-29T06:31:00Z"))


def test_elo_excludes_the_entire_cutoff_day_and_applies_earlier_days_together(monkeypatch):
    replayed = []
    rating = SimpleNamespace(observe_day=lambda games: replayed.append([g.event_id for g in games]))
    monkeypatch.setattr(shadow.elo, "DavidsonElo", lambda: rating)
    frame = pd.DataFrame([
        dict(status="final", date="2026-11-29", event_id="same-day"),
        dict(status="final", date="2026-11-28", event_id="b"),
        dict(status="unverified", date="2026-11-27", event_id="unverified"),
        dict(status="final", date="2026-11-28", event_id="a"),
        dict(status="final", date="2026-11-30", event_id="future"),
    ])
    assert shadow.fit_elo(frame, "2026-11-29") is rating
    assert replayed == [["a", "b"]]


def test_pair_is_frozen_once_and_settled_as_probabilities_only(tmp_path, monkeypatch):
    sources = tmp_path / "sources"
    sources.mkdir()
    facts = sources / "latest.json"
    evidence = sources / shadow.SETTLEMENT_FILE

    def write(path, obj):
        path.write_text(json.dumps(obj), encoding="utf-8")

    def confirm(observation, cutoff):
        write(facts, dict(spec="football-fixture-confirmation-v1", checked_at_utc=cutoff,
                          reviews=[dict(status="confirmed", event_id="fr1-1", observation=observation)]))

    write(sources / "fixture_reviews.json", dict(reviews={}))
    write(evidence, dict(spec="football-settlement-evidence-v1", fixtures={}))
    confirm(fixture(), "2026-11-29T06:31:00+00:00")
    monkeypatch.setattr(shadow, "ROOT", sources)
    monkeypatch.setattr(shadow, "FACTS", facts)
    monkeypatch.setattr(shadow, "load", lambda: pd.DataFrame([dict(
        league="FR1", event_id="fr1-1", status="scheduled", date="2026-11-30",
        home="home", away="away", season="2026-27",
    )]))
    monkeypatch.setattr(shadow, "assess", lambda *_: dict(diagnostic_gate_passed=True))

    def reference(_frame, league, cutoff, variant):
        assert (league, cutoff, variant) == ("FR1", "2026-11-29", "opponent")
        return SimpleNamespace(predict=lambda *_: dict(
            model="football-opponent-v1", issues=[],
            probabilities=dict(home=.6, draw=.2, away=.2),
            expected_home_goals=1.5, expected_away_goals=.8,
        ))

    monkeypatch.setattr(shadow, "fit", reference)
    monkeypatch.setattr(shadow, "fit_elo", lambda *_: SimpleNamespace(predict=lambda *_: np.array([.4, .45, .15])))
    root = tmp_path / "shadow"
    first = shadow.run(root, now="2026-11-29T06:45:00Z")
    assert first["new_pairs"] == 1
    assert first["verified_pairs"] == 1
    assert first["experiments"][0]["pending"] == 1
    path, = root.glob("experiments/*/forecasts/*.json")
    original = path.read_bytes()
    candidate = json.loads(original)["predictions"]["candidate"]
    assert candidate["training_cutoff_utc_exclusive"] == "2026-11-29T00:00:00+00:00"
    assert "expected_home" not in candidate
    confirm(fixture(start_utc="2026-11-30T21:00:00+01:00"), "2026-11-29T07:45:00Z")
    first_again = shadow.run(root, now="2026-11-29T08:00:00Z")
    assert first_again["reused_pairs"] == 1
    assert first_again["verified_pairs"] == 1
    assert path.read_bytes() == original

    confirm(fixture(status="final", home_score=1, away_score=1, captured_at="2026-11-30T22:01:00+00:00"),
            "2026-11-30T22:05:00+00:00")
    next_report = shadow.run(root, now="2026-11-30T22:10:00Z")
    cohort = next_report["experiments"][0]
    assert cohort["settled_games"] == 1
    league, = cohort["leagues"]
    assert not league["promotion_review_eligible"] and not next_report["production_default_changed"]
    assert league["summary"]["candidate"]["all"]["accuracy"] == 1
    assert league["summary"]["candidate"]["score_errors"] == {}
    assert path.read_bytes() == original

    confirm(fixture(status="final", start_utc="2026-12-01T00:10:00Z",
                    home_score=1, away_score=1, captured_at="2026-12-01T02:01:00Z"),
            "2026-12-01T02:05:00Z")
    shifted = shadow.run(root, now="2026-12-01T02:10:00Z")["experiments"][0]
    assert shifted["settled_games"] == 0
    assert "frozen UTC-day horizon" in shifted["rejected"][0]["reason"]
    assert path.read_bytes() == original

    altered = json.loads(original)
    altered["predictions"]["candidate"]["probabilities"] = [.3, .4, .3]
    write(path, altered)
    with pytest.raises(ValueError, match="hash mismatch"):
        shadow.verify_saved_pairs(path.parent.parent, first["experiment_id"])
