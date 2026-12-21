from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from scripts.replay_football_draw_decision import metrics, pick, select, training_rows

SPLIT = datetime(2026, 12, 13, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


def row(outcome, known_at=SPLIT - HOUR):
    return SimpleNamespace(league="TR1", event_id="e", frozen_at=SPLIT - 3 * HOUR,
                           known_at=known_at, probabilities=(.36, .32, .32), outcome=outcome)


def test_cutoff_requires_predecision_evidence_and_ordering():
    valid, same, future, missing, before_game = [
        row(1, value) for value in (SPLIT-HOUR, SPLIT, SPLIT+HOUR, None, SPLIT-4*HOUR)
    ]
    assert training_rows([valid, same, future, missing, before_game],
                         {("TR1", "e"): SPLIT - 2 * HOUR}, SPLIT) == [valid]


def test_smallest_tolerance_and_original_class_order():
    assert pick((.4, .4, .2), 0) == 0
    assert select([row(0), row(1)]) == 0
    assert select([row(1), row(1), row(0)]) == 4
    with pytest.raises(ValueError, match="No verified"):
        select([])


def test_decision_changes_accuracy_not_probability_scores():
    games = [row(1), row(1), row(0)]
    before, after = metrics(games, 0), metrics(games, 4)
    assert (after["wrong_to_right"], after["right_to_wrong"], after["candidate_correct"]) == (2, 1, 2)
    for key in ("brier_both", "log_loss_both"):
        assert before[key] == after[key]
