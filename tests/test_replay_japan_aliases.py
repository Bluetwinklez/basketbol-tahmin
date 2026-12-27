import pandas as pd
from unittest.mock import patch

from bbtahmin import market_join as mj
from scripts.replay_japan_aliases import ALIASES, safe_output
import pytest

START = pd.Timestamp("2026-12-26T04:05:00Z")
FIXTURES = [
    dict(
        league="JP_B1",
        event_id="b1",
        home="JP_yb",
        away="JP_ns",
        home_name="横浜BC",
        away_name="神戸",
    ),
    dict(
        league="JP_B2",
        event_id="b2",
        home="JP_ex",
        away="JP_td",
        home_name="横浜EX",
        away_name="立川",
    ),
]


def book(
    home,
    away,
    league,
    captured="2026-12-25T22:00:00Z",
    start=START.isoformat(),
    fixtures=FIXTURES,
):
    rows = [
        dict(
            event_id="provider",
            home=home,
            away=away,
            league_name=league,
            start_utc=start,
            moneyline=dict(home_odds=1.5, away_odds=2.5),
        )
    ]
    with patch.dict(mj.BASKETBALL_ALIASES, ALIASES):
        return mj.MarketBook(
            "basketball", [dict(captured_at_utc=captured, events=rows)], fixtures
        )


def test_renames_are_league_scoped():
    b = book("Tokyo Excellence", "Tachikawa Dice", "Japonya B2.Ligi")
    assert b._find(FIXTURES[1], START)[1] == "matched"
    assert b._resolve("JP_B1", "Tokyo Excellence") is None
    assert b._resolve("JP_B2", "Yokohama B Corsairs") is None
    b = book("Yokohama B Corsairs", "Nishinomiya", "Japonya B.Ligi")
    assert b._find(FIXTURES[0], START)[1] == "matched"
    assert b._resolve("JP_B1", "Nishinomiya") == "JP_ns"


def test_exact_tip_and_reversed_teams_are_refused():
    b = book(
        "Tokyo Excellence",
        "Tachikawa Dice",
        "Japonya B2.Ligi",
        captured=START.isoformat(),
    )
    assert b._find(FIXTURES[1], START)[1] == "no_pre_tipoff_capture"
    b = book("Tachikawa Dice", "Tokyo Excellence", "Japonya B2.Ligi")
    assert b._find(FIXTURES[1], START)[1] != "matched"


def test_two_claimants_are_ambiguous():
    conflict = dict(
        league="JP_B2",
        event_id="b2-other",
        home="JP_ez",
        away="JP_td",
        home_name="Tokyo Excellence",
        away_name="立川",
    )
    b = book(
        "Tokyo Excellence",
        "Tachikawa Dice",
        "Japonya B2.Ligi",
        fixtures=[*FIXTURES, conflict],
    )
    assert b._find(FIXTURES[1], START)[1] == "unresolved_team"


def test_production_output_refused(tmp_path):
    for name in (
        "data/market_comparison/latest.json",
        "docs/kanit/live_scorecard/scorecard.json",
        "docs/kanit/target_picks/policy.json",
    ):
        with pytest.raises(ValueError, match="production"):
            safe_output(tmp_path, tmp_path / name)
    assert safe_output(tmp_path, tmp_path / "audit.json") == tmp_path / "audit.json"
