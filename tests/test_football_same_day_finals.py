"""Keep look-ahead and false fixture matches out of the research replay."""

from types import SimpleNamespace

import pandas as pd
import pytest

from scripts.evaluate_football_same_day_finals import eligible, summarize

CUTOFF = pd.Timestamp("2026-12-05T16:30:00Z")
ROW = SimpleNamespace(status="final", date="2026-12-05", league="EN1", event_id="earlier",
                      home="a", away="b", home_goals=2, away_goals=1)
FACT = dict(start_utc="2026-12-05T12:30:00Z", captured_at="2026-12-05T14:40:00Z",
            league="EN1", event_id="earlier", home="a", away="b", home_score=2, away_score=1)


def test_admits_exact_same_day_final_but_never_target():
    assert eligible(ROW, FACT, "target", CUTOFF)
    assert not eligible(ROW, FACT, ROW.event_id, CUTOFF)
    assert not eligible(ROW, None, "target", CUTOFF)


@pytest.mark.parametrize("change", [
    {"captured_at": CUTOFF.isoformat()},
    {"captured_at": "2026-12-05T16:31:00Z"},
    {"captured_at": FACT["start_utc"]},
    {"captured_at": "2026-12-05T14:40:00"},
    {"start_utc": "2026-12-04T23:00:00Z"},
    {"start_utc": "2026-12-05"},
    {"home_score": 0}, {"home": "b", "away": "a"}, {"event_id": "moved"},
])
def test_excludes_temporal_and_fixture_mismatches(change):
    assert not eligible(ROW, FACT | change, "target", CUTOFF)


def test_summary_retains_fallback_rows_in_every_arm():
    fallback = dict(outcome=0, frozen=(.8, .1, .1), date_only=(.8, .1, .1), same_day=(.8, .1, .1))
    active = dict(outcome=1, frozen=(.6, .3, .1), date_only=(.6, .3, .1), same_day=(.3, .6, .1))
    stats = summarize([fallback, active])
    assert all(stats[key]["n"] == 2 for key in ("frozen", "date_only", "same_day"))
    assert stats["date_only"]["correct"] == 1
    assert stats["same_day"]["correct"] == 2
    assert stats["same_day_pick_changes"] == 1
