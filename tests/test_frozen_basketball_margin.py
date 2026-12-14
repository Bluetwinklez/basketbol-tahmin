from datetime import datetime, timedelta, timezone

import pytest

from bbtahmin.live_scorecard import Game
from scripts.evaluate_frozen_basketball_margin import MINIMUM_PRIOR, candidate


NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def row(index, frozen, known, *, league="A", margin=5, actual=3):
    game = Game(league, str(index), frozen, known, int(actual < 0), (.60, .40), None)
    return game, margin, actual


def test_strict_capture_time_and_cold_start():
    past = NOW - timedelta(days=1)
    late = NOW + timedelta(seconds=1)
    history = [row(i, past, past + timedelta(hours=1)) for i in range(MINIMUM_PRIOR - 1)]
    at_cutoff = row("same", past, NOW)
    beyond_cutoff = row("late", past, late, actual=-3)
    target = row("target", NOW, None)
    later_target = row("next", NOW + timedelta(milliseconds=1), None)
    assert candidate([target, at_cutoff, beyond_cutoff, *history])[0] == (.60, False)
    p, active = candidate([later_target, beyond_cutoff, at_cutoff, *history])[0]
    assert active
    assert p == pytest.approx(.75 * .60 + .25 * ((MINIMUM_PRIOR + 1) / (MINIMUM_PRIOR + 2)))


def test_other_leagues_missing_margins_and_unknown_final_never_train():
    past = NOW - timedelta(days=1)
    known = past + timedelta(hours=1)
    history = [row(i, past, known, league="B") for i in range(MINIMUM_PRIOR)]
    unknown = [row(i, past, None) for i in range(MINIMUM_PRIOR)]
    assert candidate([row("target", NOW, None), *history, *unknown])[0] == (.60, False)
    assert candidate([row("target", NOW, None, league="B", margin=None), *history])[0] == (.60, False)


def test_zero_corrected_margin_gets_half_credit_and_order_does_not_matter():
    past = NOW - timedelta(days=1)
    history = [row(i, past, past + timedelta(hours=1), margin=8, actual=3)
               for i in range(MINIMUM_PRIOR)]
    target = row("target", NOW, None, actual=-12)
    assert candidate([target, *history])[0][0] == pytest.approx(.575)
    assert candidate([*reversed(history), target])[-1][0] == pytest.approx(.575)
