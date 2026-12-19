from types import SimpleNamespace

import pandas as pd

from scripts.run_en2_refresh_pilot import admissible, capture_allowed


def test_capture_window_is_strict():
    assert not capture_allowed(pd.Timestamp("2026-12-19T13:44:59Z"))
    assert capture_allowed(pd.Timestamp("2026-12-19T13:45:00Z"))
    assert capture_allowed(pd.Timestamp("2026-12-19T13:59:59Z"))
    assert not capture_allowed(pd.Timestamp("2026-12-19T14:00:00Z"))


def test_recent_final_requires_exact_archived_and_independent_facts():
    frame = dict(event_id="a", league="EN2", home="-home", away="-away",
                 home_goals=1, away_goals=2, status="final", date="2026-12-12")
    fact = dict(event_id="a", league="EN2", home="-home", away="-away", home_score=1,
                away_score=2, start_utc="2026-12-12T15:00Z", captured_at="2026-12-12T17:00Z")
    asof = pd.Timestamp("2026-12-19T13:45Z")
    assert admissible(SimpleNamespace(**frame), fact, asof)
    for key, value in (("away_score", 3), ("event_id", "b"), ("home", "-away"),
                       ("start_utc", "2026-12-13T15:00Z"), ("captured_at", asof.isoformat()),
                       ("captured_at", "2026-12-12T14:00Z"), ("captured_at", "2026-12-12T17:00")):
        assert not admissible(SimpleNamespace(**frame), dict(fact, **{key: value}), asof)
    assert not admissible(SimpleNamespace(**dict(frame, status="unverified")), fact, asof)
    assert not admissible(SimpleNamespace(**frame), None, asof)
