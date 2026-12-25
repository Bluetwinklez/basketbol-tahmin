import json

import pytest

from scripts import evaluate_double_chance_pick_type as study

POLICY = dict(minimum_probability=.75, rules=[
    dict(league="EN1", market="double_chance", threshold=.5, confirm=dict(ci95=[.71, .80])),
    dict(league="EN1", market="1x2", threshold=.59, confirm=dict(ci95=[.72, .80])),
    dict(league="BR1", market="double_chance", threshold=.5, confirm=dict(ci95=[.74, .83]))])


def row(event, pick="12", probability=.76, hit=True, season="2024-25", league="EN1", market="double_chance"):
    return dict(league=league, event_id=event, season=season, date="2025-03-01", market=market, pick=pick,
                probability=str(probability), hit=str(hit))


# A fixed toy frame: cache rows are text.
ROWS = [row("a"), row("a", pick="home", probability=.78, market="1x2", hit=False),
        row("b", pick="1X", probability=.80), row("c", pick="X2", probability=.95, hit=False),
        row("d", probability=.74), row("e", season="2025-26", hit=False),
        row("f", season="2026-27"), row("g", league="BR1", season="2025"),
        row("h", league="BR1", season="2026"), row("i", league="ZZ")]


def test_one_pick_per_game_floor_and_seasons():
    picks = {p["event_id"]: p for p in study.listed_picks(ROWS, POLICY)}
    assert sorted(picks) == ["a", "b", "c", "e", "g"]
    assert picks["a"]["market"] == "1x2" and picks["a"]["other_markets"] == 1
    assert [picks[k]["period"] for k in "abeg"] == ["earlier", "earlier", "confirm", "confirm"]


def test_classes_and_other_markets_sum_to_the_list():
    result = study.evaluate(study.listed_picks(ROWS, POLICY))
    for period in study.PERIODS:
        for key in ("n", "hits"):
            assert (sum(c[period][key] for c in result["classes"]) + result["other_markets"][period][key]
                    == result["list_total"][period][key])
    assert result["list_total"]["earlier"]["n"] == 3
    assert result["list_total"]["confirm"]["n"] == 2
    bands = {(c["pick"], c["band"]): c["earlier"]["n"] for c in result["classes"] if c["earlier"]["n"]}
    assert bands == {("1X", "80%-90%"): 1, ("X2", "90%-100%"): 1}


def test_criterion_needs_both_conditions():
    low = dict(n=1000, hit_rate=.72, ci95=[.69, .749])
    assert study.below_floor(low, dict(n=10, hit_rate=.749))
    assert not study.below_floor(low, dict(n=10, hit_rate=.75))
    assert not study.below_floor(dict(low, ci95=[.70, .77]), dict(n=10, hit_rate=.70))
    assert not study.below_floor(low, dict(n=0, hit_rate=None))


def test_totals_must_match_the_record():
    result = study.evaluate(study.listed_picks(ROWS, POLICY))
    record = dict(select=dict(n=3, hits=1), confirm=dict(n=2, hits=1))
    study.check_totals(result, record)
    with pytest.raises(ValueError):
        study.check_totals(result, dict(record, confirm=dict(n=3, hits=1)))


def test_published_result_matches_the_list_record():
    result = json.loads(study.OUTPUT.read_text(encoding="utf-8"))
    record = json.loads(study.POLICY.read_text(encoding="utf-8"))["record"]
    study.check_totals(result, record)
    assert (result["list_total"]["confirm"]["n"], result["list_total"]["earlier"]["n"]) == (2900, 25577)
    for period in study.PERIODS:
        assert (sum(c[period]["n"] for c in result["classes"]) + result["other_markets"][period]["n"]
                == result["list_total"][period]["n"])
