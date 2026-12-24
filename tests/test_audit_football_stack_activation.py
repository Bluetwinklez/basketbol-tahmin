import copy

import pandas as pd
import pytest

from bbtahmin.football_rating_stack import fixture_features
from scripts.audit_football_stack_activation import blob_sha, capture_summary, require_unsettled_report, verify_score_mask


def reports():
    initial = dict(pairs=2, new_pairs=2, reused_pairs=0, unsettled=2, settled={"games": 0},
                   primary_read=None, primary_pairs=500, production_default_changed=False, skipped=[],
                   checked_at_utc="2026-12-24T01:00:00+00:00")
    repeat = dict(initial, new_pairs=0, reused_pairs=2, checked_at_utc="2026-12-24T01:01:00+00:00")
    return initial, repeat


def test_local_run_is_not_a_primary_result():
    require_unsettled_report(*reports(), 2)


@pytest.mark.parametrize("patch", [
    {"checked_at_utc": "2026-12-23T23:59:00+00:00"}, {"new_pairs": 1}, {"primary_read": {}},
    {"settled": {"games": 1}}, {"production_default_changed": True}, {"skipped": [{}]},
])
def test_report_rejects_outcome_or_clock_changes(patch):
    initial, repeat = reports()
    repeat.update(patch)
    with pytest.raises(ValueError):
        require_unsettled_report(initial, repeat, 2)


def example():
    games = pd.DataFrame([
        dict(event_id="a", league="EN2", season="2026-27", date="2026-12-18", home="H", away="A",
             status="final", home_goals=1, away_goals=0, captured_at_utc="2026-12-20T01:00:00+00:00"),
        dict(event_id="b", league="EN2", season="2026-27", date="2026-12-20", home="A", away="H",
             status="final", home_goals=3, away_goals=1, captured_at_utc="2026-12-21T01:00:00+00:00"),
    ])
    fixture = dict(event_id="c", league="EN2", season="2026-27", date="2026-12-26", home="H", away="A")
    cutoff = "2026-12-19"
    row = fixture_features(games, [fixture], cutoff).to_dict("records")[0]
    event = row.pop("event_id")
    pair = dict(event_id=event, stack=dict(features=row))
    return games, fixture, cutoff, pair


def test_future_score_mutation_does_not_change_features():
    games, fixture, cutoff, pair = example()
    assert verify_score_mask(games, [fixture], cutoff, [pair]) == 1


def test_changed_stored_feature_is_rejected():
    games, fixture, cutoff, pair = example()
    other = copy.deepcopy(pair)
    other["stack"]["features"]["pi"] += 1.
    with pytest.raises(ValueError):
        verify_score_mask(games, [fixture], cutoff, [other])


def test_capture_time_counts_are_not_first_availability_claims():
    games, _, cutoff, _ = example()
    result = capture_summary(games, cutoff, [{"recorded_at_utc": "2026-12-19T01:00:00+00:00"}])
    assert result == dict(prior_final_rows=1, missing_capture_time=0,
                          capture_after_earliest_base=1, capture_after_latest_base=1)


def test_git_blob_hash_known():
    assert blob_sha(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
