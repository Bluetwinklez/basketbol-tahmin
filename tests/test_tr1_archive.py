import json

import pytest

from scripts.evaluate_tr1_archive import OUTPUT, completed, match


def test_match_adds_only_unscored_games_and_rejects_conflicts():
    rows = [dict(event_id="a", date="2025-08-01", home="x", away="y", status="final", home_goals=1, away_goals=0),
            dict(event_id="b", date="2025-12-01", home="y", away="x", status="unverified",
                 home_goals=None, away_goals=None)]
    scores = [dict(home_name="X", away_name="Y", home_goals=1, away_goals=0),
              dict(home_name="Y", away_name="X", home_goals=2, away_goals=2)]
    assert match(rows, scores, {}) == [
        dict(event_id="b", date="2025-12-01", home="y", away="x", home_goals=2, away_goals=2)]
    with pytest.raises(ValueError):
        match(rows, [dict(scores[0], home_goals=3)], {})


def test_scores_complete_the_archive_without_changing_it():
    from bbtahmin.football.data import load
    frame = load()
    added = json.loads((OUTPUT / "scores.json").read_text(encoding="utf-8"))["rows"]
    full = completed(frame, added)
    season = full[(full.league == "TR1") & (full.season == "2025-26")]
    assert len(added) == 207 and len(season) == 306 and (season.status == "final").all()
    assert (frame.status == "final").sum() + 207 == (full.status == "final").sum()
