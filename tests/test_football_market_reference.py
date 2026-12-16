"""No external fixture files are required for the market reference unit checks."""
import csv

import pandas as pd
import pytest

from scripts import evaluate_football_market_reference as market


def test_early_odds_ignore_close_and_apply_one_normalization():
    row = dict(AvgH="2.00", AvgD="4.00", AvgA="4.00", AvgCH="1.01")
    assert market.early_market(row) == pytest.approx([.5, .25, .25])
    for value in ("nan", "inf", "1", "", "-2"):
        assert market.early_market(dict(row, AvgH=value)) is None


def test_mirrors_and_result_conflicts_never_become_signal():
    key = ("2025-08-01", "arsenal", "manchester city")
    candidate = {key: ((2, 1), [.5, .25, .25])}
    assert market.match_market(key, (2, 1), candidate, candidate)[1] == "matched"
    assert market.match_market(key, (2, 1), candidate, {}) == (None, "mirror_disagreement")
    assert market.match_market(key, (1, 2), candidate) == (None, "score_conflict")
    assert market.match_market((key[0], key[2], key[1]), (2, 1), candidate) == (None, "missing_mirror_identity")


def source(path, rows):
    columns = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "AvgH", "AvgD", "AvgA"]
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)


def test_explicit_aliases_and_duplicate_identity(tmp_path):
    path = tmp_path / "source.csv"
    row = ["E0", "21/09/2025", "Man City", "Wolves", 2, 1, "H", 2, 4, 4]
    source(path, [row])
    assert ("2025-09-21", "manchester city", "wolverhampton wanderers") in market.read_source(path, "EN1")
    source(path, [row, row])
    with pytest.raises(ValueError, match="Duplicate"):
        market.read_source(path, "EN1")
    source(path, [row[:6] + ["D"] + row[7:]])
    with pytest.raises(ValueError, match="Inconsistent"):
        market.read_source(path, "EN1")


def test_missing_source_keeps_both_full_cohort_rows(monkeypatch):
    class Reference:
        def predict(self, home, away):
            return {"probabilities": {"home": .45, "draw": .35, "away": .2}}

    dates = []
    def mock_fit(local, league, day):
        dates.append(day)
        return Reference()

    monkeypatch.setattr(market, "fit", mock_fit)
    rows = []
    for i in (1, 2):
        rows.append(dict(league="EN1", status="final", season=market.SEASON, date=f"2025-09-0{i}",
                         event_id=f"id{i}", home="arsenal fc", away="chelsea fc", home_goals=1, away_goals=1))
    quote = {("2025-09-01", "arsenal", "chelsea"): ((1, 1), [.2, .6, .2])}
    replay = market.replay(pd.DataFrame(rows), "EN1", quote)
    assert dates == ["2025-09-01", "2025-09-02"]
    assert replay[0]["mix"] == pytest.approx([.325, .475, .2])
    assert replay[1]["mix"] == replay[1]["ref"]
    scored = market.summarize(replay)
    assert scored["coverage"] == {"matched": 1, "eligible": 2}
    assert scored["all_reference_and_mix_with_fallback"]["arms"]["mix"]["all"]["games"] == 2
    assert scored["same_market_eligible_fixtures"]["arms"]["market"]["all"]["games"] == 1
