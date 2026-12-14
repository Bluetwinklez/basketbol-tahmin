from copy import deepcopy

import pytest

from scripts.preview_bsl_scorecard_overlay import overlay


STAMP = "2026-12-14T13:00:00Z"


def test_preview_has_no_side_effect_and_groups_matching_checksums():
    prior = [dict(settlements=[dict(forecast_sha256="old", games=[dict(event_id="x", status="final")])])]
    snapshot = deepcopy(prior)
    facts = [("new", dict(event_id=event, status="final")) for event in ("a", "b")]
    after = overlay(prior, facts, STAMP)
    assert prior == snapshot
    assert after[0] == prior[0]
    assert after[1]["checked_at_utc"] == STAMP
    assert after[1]["settlements"][0]["games"] == [game for _, game in facts]
    assert overlay(prior, [], STAMP) == prior


def test_refuse_duplicate_match_or_nonfinal_fact():
    row = dict(event_id="a", status="final")
    checks = overlay([], [("sha", row)], STAMP)
    with pytest.raises(ValueError, match="Duplicate"):
        overlay(checks, [("sha", row)], STAMP)
    with pytest.raises(ValueError, match="Duplicate"):
        overlay([], [("sha", row), ("sha", row)], STAMP)
    with pytest.raises(ValueError, match="non-final"):
        overlay([], [("sha", dict(row, status="pending"))], STAMP)
