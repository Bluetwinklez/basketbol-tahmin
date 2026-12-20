from types import SimpleNamespace

import pytest

from scripts.audit_football_scorecard_delta import changes, summarize_shadow_reports


def game(event, *, p=(.5, .2, .3), outcome=0, known=3):
    return SimpleNamespace(event_id=event, league="FR1", frozen_at=1, known_at=known,
                           outcome=outcome, probabilities=p, market=None)


def test_only_new_fixtures_contribute_to_addition():
    before = [game("a"), game("b")]
    after = [game("a", known=4), game("b"), game("c", outcome=1)]
    result = changes(before, after)
    assert result["added"]["actual"] == {"draw": 1}
    assert result["added"]["correct"] == 0
    assert result["common"] == 2
    assert result["changed"] == []
    assert result["observation_time_changes"] == [("FR1", "a")]


def test_distinguishes_removal_from_outcome_change():
    result = changes([game("a"), game("b")], [game("a", outcome=1)])
    assert result["changed"] == [("FR1", "a")]
    assert result["removed_ids"] == [("FR1", "b")]
    with pytest.raises(ValueError, match="Duplicate"):
        changes([game("a"), game("a")], [])


def test_pair_audit_rejects_duplicate_and_inconsistent_forward_evidence():
    row = dict(event_id="a", league="FR1", day="2026-12-13", y=0,
               record_sha256="same", source_url="https://example.com", p=(.5, .2, .3))
    report = dict(source_snapshot_verified=True, production_default_changed=False,
                  rejected=[], pending=0, rows=[dict(row, variant=arm) for arm in ("reference", "candidate")])
    assert summarize_shadow_reports([report])["reference"]["correct"] == 1
    with pytest.raises(ValueError, match="duplicate"):
        summarize_shadow_reports([report, report])
    with pytest.raises(ValueError, match="Inconsistent"):
        summarize_shadow_reports([dict(report, rows=[report["rows"][0], dict(report["rows"][1], y=1)])])
