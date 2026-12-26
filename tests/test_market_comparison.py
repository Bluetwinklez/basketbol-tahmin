import json
import math
from pathlib import Path

import pytest

from scripts import run_market_comparison as comparison
from test_live_scorecard import basketball_checks, basketball_game, football_game, football_report, save, utc

ROOT = Path(__file__).resolve().parents[1]


def price(root, captured, start, odds, number):
    quote = dict(home_odds=odds[0], away_odds=odds[1])
    save(root / f"data/observations/odds/iddaa_{number}.json", dict(captured_at_utc=captured, events=[dict(
        event_id=number, home="H", away="A", start_utc=start, league_name="Euroleague", moneyline=quote)]))


def ledgers(root):
    basketball_checks(root, [basketball_game(root, "early", 5, .7, (80, 70)),
                             basketball_game(root, "priced", 10, .7, (80, 70), odds=(9, 1.1)),
                             basketball_game(root, "unpriced", 12, .7, (80, 70))])
    football_report(root, [football_game(root, "f", 11, (.5, .3, .2), (1, 0))])
    price(root, utc(5, 10), utc(5), (1.5, 3), "1")
    price(root, utc(10, 10), utc(10), (1.5, 3), "2")
    price(root, utc(10, 13), utc(10), (9, 1.1), "3")


def test_only_settled_priced_games_from_the_start_are_counted(tmp_path):
    ledgers(tmp_path)
    report = comparison.run(tmp_path / "out", root=tmp_path, start=utc(8), now=utc(25))
    row = report["sports"]["basketball"]
    assert row["settled"] == 2 and row["priced"]["games"] == 1 and row["primary_read"] is None
    assert row["priced"]["prices_captured_after_forecast"] == 1
    market = 2 / 3  # The bulletin price before the start, not the stored or later odds.
    blend = 1 / (1 + math.exp(-(.1 * math.log(.7 / .3) + .9 * math.log(market / (1 - market)))))
    assert row["priced"]["log_loss"]["blend"] == pytest.approx(-math.log(blend))
    assert row["priced"]["blend_minus_model"]["delta"] == pytest.approx(math.log(.7) - math.log(blend))
    assert row["coverage"]["E"]["games"] == 2 and row["coverage"]["E"]["matched"] == 1
    assert report["sports"]["football"]["priced"] == dict(games=0)
    assert "Descriptive only" in (tmp_path / "out/latest.md").read_text(encoding="utf-8")
    assert not (tmp_path / "out/basketball/primary_read.json").exists()


def test_primary_read_is_written_once(tmp_path, monkeypatch):
    ledgers(tmp_path)
    monkeypatch.setattr(comparison, "PRIMARY_GAMES", 1)
    first = comparison.run(tmp_path / "out", root=tmp_path, start=utc(1), now=utc(25))
    path = tmp_path / "out/basketball/primary_read.json"
    stored = path.read_bytes()
    read = first["sports"]["basketball"]["primary_read"]
    assert [game["event_id"] for game in read["games"]] == ["early"]
    assert read["decision"]["passed"] is (read["result"]["blend_minus_model"]["ci95"][1] < 0)
    again = comparison.run(tmp_path / "out", root=tmp_path, start=utc(8), now=utc(26))
    assert again["sports"]["basketball"]["primary_read"] == read and path.read_bytes() == stored
    path.write_text(json.dumps(dict(read, sport="football")), encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        comparison.run(tmp_path / "out", root=tmp_path, start=utc(8), now=utc(26))


def test_registration_matches_the_document():
    text = (ROOT / "docs/market-comparison.md").read_text(encoding="utf-8")
    assert comparison.timestamp(comparison.START) == comparison.timestamp("2026-12-24T00:00:00Z")
    assert "2026-12-24T00:00:00Z" in text and "500 settled priced games" in text
    assert (comparison.PRIMARY_GAMES, comparison.MODEL_WEIGHT) == (500, .1) and str(comparison.SEED) in text


def test_workflow_runs_and_persists_the_comparison():
    steps = (ROOT / ".github/workflows/sports-data.yml").read_text(encoding="utf-8").split("      - name: ")
    step = next(step for step in steps if "id: market_comparison" in step)
    assert "continue-on-error: true" in step and '--output "$comparison_dir"' in step
    persist = next(step for step in steps if "id: persist" in step)
    assert 'if [ "$MARKET_COMPARISON_OUTCOME" = success ]' in persist
