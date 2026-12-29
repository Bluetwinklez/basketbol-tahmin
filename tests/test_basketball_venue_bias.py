"""Checks for venue calibration without future or cross-league labels."""

from types import SimpleNamespace

import pandas as pd
import pytest

from scripts.evaluate_basketball_venue_bias import adjust, summarize

FREEZE = pd.Timestamp("2026-12-15T19:00:00Z")


def g(idx, known_at=None, *, outcome=0, league="KBL"):
    return SimpleNamespace(event_id=str(idx), league=league, known_at=known_at,
                           frozen_at=FREEZE, probabilities=(.48, .52), outcome=outcome)


def test_cutoff_fallback_and_no_other_leagues():
    earlier = FREEZE - pd.Timedelta(seconds=1)
    history = [g(i, earlier) for i in range(19)]
    history.extend([g(20, FREEZE), g(21, FREEZE + pd.Timedelta(seconds=1)), g(22),
                    g(23, earlier, league="NBA"), g(99, earlier)])
    assert adjust(g(99), history) == ((.48, .52), 19)


def test_home_and_away_bias_in_opposite_directions():
    earlier = FREEZE - pd.Timedelta(seconds=1)
    target = g(100)
    prefer_home, used = adjust(target, [g(i, earlier) for i in range(20)])
    prefer_away, _ = adjust(target, [g(i, earlier, outcome=1) for i in range(20)])
    assert used == 20
    assert sum(prefer_home) == pytest.approx(1)
    assert prefer_home[0] > .5 > prefer_away[0]


def test_paired_summary_retains_fallbacks_and_reports_flips():
    rows = [(g(0), (.52, .48), 20), (g(1, outcome=1), (.48, .52), 0)]
    result = summarize(rows)
    assert result["n"] == 2 and result["active"] == 1 and result["flips"] == 1
    assert result["reference"]["correct"] == 1 and result["candidate"]["correct"] == 2
