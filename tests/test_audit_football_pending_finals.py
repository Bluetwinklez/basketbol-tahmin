"""Strict final receipt and chronological checks for the pending fixture audit."""

import pytest

from scripts.audit_football_pending_finals import matches

START = "2026-12-13T14:00:00Z"
FREEZE = "2026-12-06T14:07:31Z"
KNOWN = "2026-12-13T19:41:40Z"
CUTOFF = "2026-12-17T07:00:00Z"


def sample():
    source = dict(provider_event_id="401880096", provider_home_id="314", provider_away_id="381",
                  season_year=2026)
    identity = dict(league="EN2", event_id="event", home="lincoln", away="norwich")
    f = dict(identity, verified_start_utc=START, independent_fixture=source)
    row = dict(fixture=f, recorded_at_utc=FREEZE, status="pending", fixture_review=None)
    frozen = dict(fixture=f.copy(), recorded_at_utc=FREEZE)
    official = dict(source, **identity, status="final", start_utc=START, captured_at=KNOWN,
                    source_url="https://www.espn.com/soccer/game/_/gameId/401880096")
    return row, frozen, official


def test_exact_pending_fixture_matches():
    assert matches(*sample(), CUTOFF)


@pytest.mark.parametrize("field,value", [
    ("start_utc", "2026-12-12T14:00:00Z"), ("captured_at", "2026-12-18T14:00:00Z"),
    ("provider_away_id", "314"), ("event_id", "different"), ("away", "lincoln"),
    ("source_url", "https://example.com/"), ("status", "scheduled"),
])
def test_rejects_bad_receipts(field, value):
    row, frozen, official = sample()
    official[field] = value
    assert not matches(row, frozen, official, CUTOFF)


def test_refuses_review_and_late_freeze():
    row, frozen, official = sample()
    row["fixture_review"] = {"reason": "held"}
    assert not matches(row, frozen, official, CUTOFF)
    row["fixture_review"] = None
    row["recorded_at_utc"] = frozen["recorded_at_utc"] = START
    assert not matches(row, frozen, official, CUTOFF)
