from dataclasses import replace

import pandas as pd
import pytest

from bbtahmin.live_scorecard import Game
from scripts.replay_football_draw_odds import compare, draw_update

NOW = pd.Timestamp("2026-12-20T12:00:00Z")
HOUR = pd.Timedelta(hours=1)


def game(league="EN2", frozen=NOW, known=None, result=1, p=(0.42, 0.24, 0.34)):
    return Game(league, "synthetic", frozen, known, result, p, None)


def test_only_same_league_independently_observed_results_strictly_before_freeze():
    current = game()
    previous = game(frozen=NOW-3*HOUR, known=NOW-HOUR)
    excluded = [
        replace(previous, known_at=NOW),
        replace(previous, known_at=NOW + HOUR),
        replace(previous, known_at=previous.frozen_at),
        replace(previous, known_at=None),
        replace(previous, league="EN1"),
    ]
    assert draw_update(current, [previous]*11 + excluded) == (current.probabilities, 11)
    updated, n = draw_update(current, [previous]*12 + excluded)
    assert n == 12 and updated[1] > current.probabilities[1]
    assert sum(updated) == pytest.approx(1)
    assert updated[0] / updated[2] == pytest.approx(0.42 / 0.34)


def test_target_outcome_is_not_used_and_no_draw_history_decreases_it():
    current = game()
    previous = game(frozen=NOW-3*HOUR, known=NOW-HOUR, result=0)
    updated, _ = draw_update(current, [previous]*12)
    assert updated[1] < current.probabilities[1]
    assert updated == draw_update(replace(current, outcome=2), [previous]*12)[0]


def test_comparison_keeps_fallback_games_in_the_denominator():
    a = game(result=1)
    b = replace(a, probabilities=(0.30, 0.40, 0.30))
    c = game(result=0)
    paired = compare([(a, b, 12), (c, c, 0)])
    assert paired["active"] == 1
    assert paired["candidate"]["n"] == 2
    assert paired["reference"]["correct"] == 1
    assert paired["candidate"]["correct"] == 2
    assert paired["changed_to_correct"] == 1
    assert compare([]) is None
