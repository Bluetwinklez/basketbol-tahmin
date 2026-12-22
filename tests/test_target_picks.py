import hashlib
import json

import pandas as pd
import pytest

from bbtahmin.football.daily import digest
from bbtahmin.prospective import canonical
from bbtahmin.target_picks import build_list, candidates, choose_pick, hit, list_markdown, load_policy, score_list
from scripts import evaluate_target_picks as evaluation
from scripts.target_picks import run

REGISTERED = "2026-12-24T00:00:00+00:00"
NOW = "2026-12-24T06:00:00+00:00"


def rule(market, threshold=.7, league="EN1", low=.72, models=("football-opponent-v1",)):
    record = dict(n=100, hits=80, hit_rate=.8, ci95=[low, .87], mean_probability=.8)
    return dict(sport="basketball" if market == "winner" else "football", league=league, market=market,
                threshold=threshold, models=list(models), select=record, confirm=dict(record, season="2025-26"))


def policy(*rules):
    return dict(spec="target-picks-policy-v1", registered_at_utc=REGISTERED, rules=list(rules))


def football(event, start="2026-12-25T15:00:00+00:00", probabilities=(.7, .2, .1), over=.5, both=.5,
             recorded="2026-12-23T08:00:00+00:00", **extra):
    record = dict(spec="football-prospective-v1", recorded_at_utc=recorded,
                  fixture=dict(event_id=event, league="EN1", home="h", away="a", home_name=f"Home {event}",
                               away_name="Away", verified_start_utc=start),
                  prediction=dict(model="football-opponent-v1", over={"2.5": over}, both_teams_score=both,
                                  probabilities=dict(zip(("home", "draw", "away"), probabilities)), **extra))
    return dict(record, payload_sha256=digest(record))


def basketball(event, probability, start="2026-12-25T17:00:00+00:00", eligible=True):
    record = dict(spec="prospective-v1", recorded_at_utc="2026-12-24T01:00:00+00:00", forecasts=[dict(
        fixture=dict(event_id=event, league="TR_BSL", home="H", away="A", start_utc=start),
        prediction=dict(model="regional-prior-policy-v1/elo", ev_kazanir=probability, selection_eligible=eligible))])
    return dict(record, payload_sha256=hashlib.sha256(canonical(record)).hexdigest())


def report(records):
    return dict(forecasts=[dict(fixture=r["fixture"], status="pending", fixture_review=None) for r in records])


def picks(rules, records, now=NOW, football_report=None):
    return build_list(policy(*rules), [], None, records, football_report or report(records), now)


def test_threshold_boundary_includes_away_favourite():
    winner = rule("winner", .7, "TR_BSL", models=("regional-prior-policy-v1",))
    fixture = dict(league="TR_BSL")
    base = dict(model="regional-prior-policy-v1/elo", selection_eligible=True)
    chosen = choose_pick(policy(winner), "basketball", fixture, dict(base, ev_kazanir=.3))
    assert (chosen["pick"], chosen["market"]) == ("away", "winner")
    assert choose_pick(policy(winner), "basketball", fixture, dict(base, ev_kazanir=.7))["pick"] == "home"
    assert choose_pick(policy(winner), "basketball", fixture, dict(base, ev_kazanir=.6999)) is None


def test_rule_needs_its_own_model_and_the_data_gate():
    winner = rule("winner", .7, "TR_BSL", models=("regional-prior-policy-v1",))
    fixture = dict(league="TR_BSL")
    prediction = dict(model="other/elo", selection_eligible=True, ev_kazanir=.9)
    assert choose_pick(policy(winner), "basketball", fixture, prediction) is None
    prediction = dict(model="regional-prior-policy-v1/elo", selection_eligible=False, ev_kazanir=.9)
    assert choose_pick(policy(winner), "basketball", fixture, prediction) is None


def test_one_market_per_game_uses_highest_confirmed_lower_bound():
    rules = [rule("1x2", low=.71), rule("double_chance", low=.75), rule("over_under_2.5", low=.73)]
    result = picks(rules, [football("1", over=.95)])
    assert [(p["market"], p["pick"]) for p in result["picks"]] == [("double_chance", "1X")]


def test_minimum_probability_overrides_a_lower_rule_threshold():
    value = dict(policy(rule("double_chance", .5)), minimum_probability=.75)
    records = [football("below", probabilities=(.4, .26, .34)), football("at", probabilities=(.45, .25, .30))]
    result = build_list(value, [], None, records, report(records), NOW)
    assert [(p["event_id"], p["pick"], p["threshold"]) for p in result["picks"]] == [("at", "12", .75)]
    games = [("football", pd.Timestamp(NOW), r["fixture"], r["prediction"], 1, 0) for r in records]
    section = score_list(value, games)
    assert section["total"]["n"] == 1 and section["rules"][0]["threshold"] == .75


def test_no_pick_day_says_so():
    result = picks([rule("1x2", .8)], [football("1")])
    assert result["picks"] == [] and result["upcoming_forecasts"] == 1
    text = list_markdown(result)
    assert "No picks." in text and "| Kickoff" not in text


def test_started_games_and_games_before_registration_are_excluded():
    records = [football("started", start=NOW), football("later")]
    result = picks([rule("1x2")], records)
    assert [p["event_id"] for p in result["picks"]] == ["later"]
    early = [football("before", start="2026-12-23T23:59:59+00:00"), football("at", start=REGISTERED)]
    result = picks([rule("1x2")], early, now="2026-12-23T12:00:00+00:00")
    assert [p["event_id"] for p in result["picks"]] == ["at"] and not result["in_force"]


def test_unconfirmed_fixture_is_withheld_not_listed():
    record = football("1")
    reviewed = dict(forecasts=[dict(fixture=record["fixture"], status="fixture_review_required", fixture_review={})])
    result = picks([rule("1x2")], [record], football_report=reviewed)
    assert result["picks"] == [] and [p["event_id"] for p in result["withheld"]] == ["1"]


def test_basketball_needs_a_fresh_schedule_confirmation_and_shows_istanbul_time():
    records = [basketball("1", .8), basketball("2", .8), basketball("3", .8, eligible=False)]
    upcoming = [dict(fixture=r["forecasts"][0]["fixture"], source_confirmation_fresh=fresh)
                for r, fresh in zip(records, (True, False, True))]
    winner = rule("winner", .7, "TR_BSL", models=("regional-prior-policy-v1",))
    result = build_list(policy(winner), records, dict(upcoming=upcoming), [], None, NOW)
    assert [p["event_id"] for p in result["picks"]] == ["1"]
    assert result["picks"][0]["start_istanbul"] == "2026-12-25T20:00:00+03:00"
    text = list_markdown(result)
    assert "Fri 25 Dec 20:00" in text and "80.0% [72.0%, 87.0%]" in text


def test_tampered_forecast_is_rejected():
    record = football("1")
    record["prediction"]["probabilities"]["home"] = .9
    with pytest.raises(ValueError):
        picks([rule("1x2")], [record])


def test_score_counts_only_games_from_registration():
    games = [("football", pd.Timestamp(start), football("x")["fixture"], football("x")["prediction"], home, away)
             for start, home, away in (("2026-12-23T23:59:59Z", 1, 0), (REGISTERED, 1, 0), (NOW, 0, 0))]
    section = score_list(policy(rule("1x2")), games)
    assert section["scored_games"] == 2
    assert (section["total"]["n"], section["total"]["hits"]) == (2, 1)
    empty = score_list(policy(rule("1x2")), games[:1])["total"]
    assert empty == dict(n=0, hits=0, hit_rate=None, ci95=None)


def test_market_outcomes():
    assert candidates("football", football("1", probabilities=(.4, .2, .4))["prediction"])["double_chance"][0] == "12"
    assert hit("double_chance", "X2", 1, 1) and not hit("double_chance", "12", 1, 1)
    assert hit("over_under_2.5", "over", 2, 1) and hit("over_under_2.5", "under", 1, 1)
    assert hit("both_teams_score", "no", 3, 0) and not hit("1x2", "home", 1, 1)


def frame(probability, hits, n, home_or_draw=False):
    return pd.DataFrame(dict(probability=[probability] * n, hit=[i < hits for i in range(n)], home_or_draw=home_or_draw))


def test_selection_takes_the_lowest_qualifying_threshold():
    data = pd.concat([frame(.80, 90, 100), frame(.60, 40, 100)])
    threshold, result = evaluation.choose(data, "winner")
    assert threshold == .61 and result["n"] == 100
    assert evaluation.choose(frame(.80, 90, 99), "winner") == (None, None)
    assert evaluation.choose(frame(.80, 75, 100), "winner") == (None, None)


def test_double_chance_must_beat_home_or_draw():
    data = frame(.80, 90, 100)
    assert evaluation.choose(data.assign(home_or_draw=data.hit), "double_chance") == (None, None)
    assert evaluation.choose(data, "double_chance")[0] == .5


def test_published_policy_matches_its_evidence_and_every_rule_passed(tmp_path):
    root = evaluation.OUTPUT
    published = load_policy(root / "policy.json")
    evidence = json.loads((root / "evidence.json").read_text(encoding="utf-8"))
    passed = {(p["league"], p["market"]): p for p in evidence["pairs"] if p["status"] == "passed"}
    added = [item for item in published["rules"] if item.get("basis") == "extension"]
    for item in (item for item in published["rules"] if item not in added):
        pair = passed[item["league"], item["market"]]
        assert pair["threshold"] == item["threshold"] and item["confirm"]["hit_rate"] >= .7
        assert item["select"]["ci95"][0] >= .7 and item["select"]["n"] >= 100
    floor = json.loads((root / "floor.json").read_text(encoding="utf-8"))
    assert published["minimum_probability"] == floor["chosen"] == .75
    extension = json.loads((root / "extension.json").read_text(encoding="utf-8"))
    leagues = {row["league"]: row for row in extension["leagues"]}
    assert {item["league"] for item in added} == {name for name, row in leagues.items() if row["passed"]}
    assert not {item["league"] for item in added} & {league for league, _ in passed}
    for item in added:
        row = leagues[item["league"]]
        assert item["threshold"] == .75 and row["confirm"]["hit_rate"] >= .7 and row["confirm"]["n"] >= 20
        assert row["together"]["n"] >= 100 and row["together"]["ci95"][0] >= .7
        assert row["together"]["n"] == sum(row[name]["n"] for name in ("select", "confirm", "live"))
    for name in ("select", "confirm", "live"):
        assert published["record"][name]["n"] == (floor["minimums"]["0.75"][name]["n"]
                                                  + sum(leagues[item["league"]][name]["n"] for item in added))
    (tmp_path / "policy.json").write_text(json.dumps(published), encoding="utf-8")
    (tmp_path / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
    (tmp_path / "extension.json").write_text(json.dumps(extension), encoding="utf-8")
    assert load_policy(tmp_path / "policy.json") == published
    (tmp_path / "extension.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_policy(tmp_path / "policy.json")
    (tmp_path / "extension.json").write_text(json.dumps(extension), encoding="utf-8")
    (tmp_path / "evidence.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_policy(tmp_path / "policy.json")


def test_script_writes_both_files(tmp_path):
    source = tmp_path / "docs/kanit/target_picks"
    source.mkdir(parents=True)
    evidence = {"spec": "test"}
    (source / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
    value = dict(policy(rule("1x2")), evidence=dict(
        file="evidence.json", canonical_sha256=hashlib.sha256(canonical(evidence)).hexdigest()))
    (source / "policy.json").write_text(json.dumps(value), encoding="utf-8")
    ledger = tmp_path / "data/football_ledger/forecasts"
    ledger.mkdir(parents=True)
    record = football("1")
    (ledger / "1.json").write_text(json.dumps(record), encoding="utf-8")
    (ledger.parent / "latest.json").write_text(json.dumps(report([record])), encoding="utf-8")
    assert len(run(tmp_path, tmp_path / "out", now=NOW)["picks"]) == 1
    assert json.loads((tmp_path / "out/target_picks.json").read_text(encoding="utf-8"))["spec"] == "target-picks-v1"
    assert "Home 1" in (tmp_path / "out/target_picks.md").read_text(encoding="utf-8")
