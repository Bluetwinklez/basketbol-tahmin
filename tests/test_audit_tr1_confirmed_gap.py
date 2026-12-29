from copy import deepcopy
from datetime import datetime

import pytest

from scripts.audit_tr1_confirmed_gap import eligible, report_totals

F = dict(event_id="m", league="TR1", home="a", away="b", verified_start_utc="2026-12-01T16:00:00Z",
         independent_fixture=dict(provider_event_id="e", provider_home_id="1", provider_away_id="2"))
R = dict(fixture=F, status="pending", recorded_at_utc="2026-12-01T10:00:00Z")
O = dict(event_id="m", league="TR1", home="a", away="b", start_utc="2026-12-01T16:00:00Z",
         captured_at="2026-12-01T18:00:00Z", provider_event_id="e", provider_home_id="1", provider_away_id="2")
CUTOFF = datetime.fromisoformat("2026-12-01T20:00:00Z")


def test_pinned_pending_alt_result_is_exact_and_pregame():
    assert eligible(R, O, CUTOFF)
    assert not eligible({**R, "status": "publisher_final"}, O, CUTOFF)
    assert not eligible({**R, "fixture_review": True}, O, CUTOFF)
    late = deepcopy(R)
    late["recorded_at_utc"] = F["verified_start_utc"]
    assert not eligible(late, O, CUTOFF)


@pytest.mark.parametrize(("key", "value"), [
    ("captured_at", "2026-12-01T21:00:00Z"), ("captured_at", "2026-12-01T16:00:00Z"),
    ("provider_home_id", "2"), ("home", "b"), ("event_id", "other"),
    ("start_utc", "2026-12-01T17:00:00Z"),
])
def test_inexact_or_post_cutoff_result_is_held(key, value):
    assert not eligible(R, {**O, key: value}, CUTOFF)


def test_preview_does_not_mutate_published_metrics():
    old = dict(n=3, accuracy=2/3, brier=.5, log_loss=.8)
    got = report_totals(old, [dict(correct=True, brier=.2, log_loss=.4)])
    assert got["published"]["correct"] == 2 and "correct" not in old
    assert got["coverage_only_preview"]["correct"] == 3
