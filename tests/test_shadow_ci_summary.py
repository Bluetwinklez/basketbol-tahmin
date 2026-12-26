import pytest

from scripts.run_shadow_ci import render_summary


def test_summary_uses_only_the_active_cohort():
    report = {
        "experiment_id": "active",
        "new_pairs": 3,
        "reused_pairs": 5,
        "skipped": [{}],
        "experiments": [
            {"active_experiment": False, "experiment_id": "pilot", "settled_games": 8},
            {
                "active_experiment": True,
                "experiment_id": "active",
                "settled_games": 2,
                "pending": 6,
                "rejected": [{}],
                "source_snapshot_verified": True,
                "leagues": [
                    {
                        "league": "KBL",
                        "paired": {"games": 2, "day_blocks": 1},
                        "promotion_review_eligible": False,
                    }
                ],
            },
        ],
    }

    summary = render_summary(report)

    assert "| Settled games in active experiment | 2 |" in summary
    assert "| Pending games in active experiment (excluding rejected settlements) | 5 |" in summary
    assert "| Rejected settlements in active experiment | 1 |" in summary
    assert "| Frozen source snapshot | Verified |" in summary
    assert "| KBL | 2 | 1 | No |" in summary
    assert "pilot" not in summary


@pytest.mark.parametrize(
    "experiments",
    [
        [],
        [{"active_experiment": True, "experiment_id": "other"}],
        [{"active_experiment": True, "experiment_id": "active"}] * 2,
    ],
)
def test_summary_rejects_missing_mismatched_or_ambiguous_active_experiments(experiments):
    with pytest.raises(ValueError, match="one active experiment"):
        render_summary({"experiment_id": "active", "experiments": experiments})
