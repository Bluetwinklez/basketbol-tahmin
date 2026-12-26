import json

import pandas as pd

from scripts.evaluate_football_list_extension import (CHOICES, OUTPUT, judge, paired_gain, unlisted)


def frame(hits, season="2025-26", pick="over"):
    """One over/under pick a day; a hit means three goals, a miss none."""
    return pd.DataFrame([dict(season=season, date=f"2025-{index // 28 + 1:02d}-{index % 28 + 1:02d}",
                              pick=pick, probability=.8, hit=good, home_score=3 if good else 0, away_score=0)
                         for index, good in enumerate(hits)])


def test_always_the_same_side_cannot_beat_that_fixed_choice():
    result = judge(frame([True] * 90 + [False] * 10), "over_under_2.5", "2025-26")
    assert result["checks"] == dict(all_completed=True, confirm=True, beats_every_fixed_choice=False)
    assert result["against_fixed"]["over"]["ci95"] == [0, 0] and not result["passed"]
    assert result["against_fixed"]["under"]["ci95"][0] > 0


def test_paired_gain_uses_the_same_games():
    picks = frame([True, True, False, True])
    gain = paired_gain(picks, "over_under_2.5", "under")
    assert gain["fixed_hit_rate"] == .25 and gain["gain"] == .5


def test_counts_and_confirmation():
    few = judge(frame([True] * 19), "over_under_2.5", "2025-26")
    assert not few["checks"]["all_completed"] and not few["checks"]["confirm"]
    assert not judge(frame([True] * 200, season="2026-27"), "over_under_2.5", "2025-26")["all_completed"]["n"]


def test_unlisted_is_every_served_pair_without_a_rule():
    pairs = unlisted(dict(rules=[dict(sport="football", league="ES1", market="double_chance")]))
    assert ("football", "ES1", "double_chance") not in pairs and ("football", "ES1", "1x2") in pairs
    assert ("basketball", "KBL", "winner") in pairs


def test_stored_result_covers_the_fixed_pairs():
    result = json.loads(OUTPUT.read_text(encoding="utf-8"))
    assert len(result["pairs"]) == result["pairs_tested"] == 26
    for row in result["pairs"]:
        assert row["passed"] == all(row["checks"].values())
        assert set(row["against_fixed"]) in (set(), set(CHOICES[row["market"]]))
