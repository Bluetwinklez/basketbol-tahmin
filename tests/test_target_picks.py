import copy
import hashlib
import json

import pandas as pd
import pytest

from bbtahmin.football.daily import digest
from bbtahmin.prospective import canonical
from bbtahmin.target_picks import (LOOKS, _band, _rate, build_list, candidates, choose_pick, due_looks, hit,
                                   list_markdown, list_results, load_policy, read_looks, score_list, score_markdown, suspensions,
                                   wilson, write_looks)
from scripts import evaluate_core_tier as core_tier
from scripts import evaluate_target_picks as evaluation
from scripts import live_scorecard
from scripts import simulate_target_stop_rule as simulation
from scripts.target_picks import LEAGUE_NAMES, run, turkish_markdown, turkish_or_notice

REGISTERED = "2026-12-24T00:00:00+00:00"
NOW = "2026-12-24T06:00:00+00:00"
LATER = "2027-01-01T00:00:00+00:00"
GROUP_EVIDENCE = "football_list_extension/result.json"
SECOND_EVIDENCE = "second_list/result.json"
SECOND = "2027-01-08T00:00:00+00:00"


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
    games = [("football", pd.Timestamp(NOW), r["fixture"], r["prediction"], 1, 0, r["recorded_at_utc"])
             for r in records]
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
    games = [("football", pd.Timestamp(start), football("x")["fixture"], football("x")["prediction"], home, away,
              football("x")["recorded_at_utc"])
             for start, home, away in (("2026-12-23T23:59:59Z", 1, 0), (REGISTERED, 1, 0), (NOW, 0, 0))]
    section = score_list(policy(rule("1x2")), games)
    assert section["scored_games"] == 2
    assert (section["total"]["n"], section["total"]["hits"]) == (2, 1)
    assert section["total"]["mean_probability"] == pytest.approx(.7)
    assert section["total"]["gap"] == pytest.approx(.2)
    empty = score_list(policy(rule("1x2")), games[:1])["total"]
    assert empty == dict(n=0, hits=0, hit_rate=None, ci95=None, mean_probability=None, gap=None)


def test_score_reports_mean_probability_and_calibration_gap():
    def settled(event, probabilities, over, home, away):
        record = football(event, probabilities=probabilities, over=over)
        return "football", pd.Timestamp(NOW), record["fixture"], record["prediction"], home, away, record["recorded_at_utc"]

    configured = policy(rule("1x2", .7), rule("over_under_2.5", .7, low=.71), rule("both_teams_score", .7))
    games = [
        settled("1", (.8, .1, .1), .5, 1, 0),
        settled("2", (.5, .25, .25), .75, 2, 1),
        settled("3", (.9, .05, .05), .5, 0, 1),
    ]
    section = score_list(configured, games)
    assert section["total"]["mean_probability"] == pytest.approx(2.45 / 3)
    assert section["total"]["gap"] == pytest.approx(.15)
    by_market = {row["market"]: row for row in section["rules"]}
    assert by_market["1x2"]["mean_probability"] == pytest.approx(.85)
    assert by_market["1x2"]["gap"] == pytest.approx(.35)
    assert by_market["over_under_2.5"]["mean_probability"] == pytest.approx(.75)
    assert by_market["over_under_2.5"]["gap"] == pytest.approx(-.25)
    assert (by_market["both_teams_score"]["mean_probability"], by_market["both_teams_score"]["gap"]) == (None, None)
    text = "\n".join(score_markdown(section))
    assert "| Mean probability | Gap |" in text
    assert "descriptive only and no rule uses it." in text
    assert "| Total | All | | 3 | 66.7% [20.8%, 93.9%] | 81.7% | +15.0 pp | | |" in text
    assert "| EN1 | 1X2 | 70% | 2 | 50.0% [9.5%, 90.5%] | 85.0% | +35.0 pp |  | 80.0% [72.0%, 87.0%] |" in text
    assert "| EN1 | Over/under 2.5 goals | 70% | 1 | 100.0% [20.7%, 100.0%] | 75.0% | -25.0 pp |  | 80.0% [71.0%, 87.0%] |" in text
    assert "| EN1 | Both teams to score | 70% | 0 | — | — | — |  | 80.0% [72.0%, 87.0%] |" in text
    empty = score_list(configured, [])
    empty_text = "\n".join(score_markdown(empty))
    assert "| Total | All | | 0 | — | — | — | | |" in empty_text
    assert "| EN1 | 1X2 | 70% | 0 | — | — | — |  | 80.0% [72.0%, 87.0%] |" in empty_text
    # Zero gap must not print a negative sign from floating-point rounding.
    exact = score_list(policy(rule("1x2", .7)),
                       [settled(str(i), (.7, .2, .1), .5, 1 if i < 7 else 0, 0 if i < 7 else 1) for i in range(10)])
    assert exact["total"]["gap"] == pytest.approx(0.)
    exact_text = "\n".join(score_markdown(exact))
    assert "| 70.0% | +0.0 pp |" in exact_text
    assert "-0.0 pp" not in exact_text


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
    japanese = [item for item in published["rules"] if item.get("basis") == "japan-transfer"]
    for item in (item for item in published["rules"] if item not in added + japanese):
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
    japan = json.loads((root / "japan.json").read_text(encoding="utf-8"))
    tested = json.loads((root / japan["transfer"]["file"]).read_text(encoding="utf-8"))
    assert hashlib.sha256(canonical(tested)).hexdigest() == japan["transfer"]["canonical_sha256"]
    rows = {row["league"]: row for row in japan["leagues"]}
    assert {item["league"] for item in japanese} == {"JP_B1", "JP_B2"}
    for item in japanese:
        row, run_ = rows[item["league"]], tested["leagues"][item["league"]]
        assert row["passed"] and run_["passed"] and item["threshold"] == .75
        assert item["models"] == ["asia-separate-prior-policy-v1"]
        assert item["confirm"] == item["history"] == dict(season="2025-26", **row["confirm"])
        assert item["select"] == row["select"] and row["transfer"] == run_["season_picks"]
        for key in ("n", "hits"):
            assert sum(row[name][key] for name in ("select", "confirm", "transfer")) == run_["all_seasons_picks"][key]
    for name in ("select", "confirm", "live"):
        assert published["record"][name]["n"] == (floor["minimums"]["0.75"][name]["n"]
                                                  + sum(leagues[item["league"]][name]["n"] for item in added)
                                                  + sum(rows[item["league"]].get(name, {}).get("n", 0)
                                                        for item in japanese))
    folder = published_copy(tmp_path)
    assert load_policy(folder / "policy.json") == published
    for name in ("japan", "extension", "evidence"):
        original = (folder / f"{name}.json").read_bytes()
        (folder / f"{name}.json").write_text("{}", encoding="utf-8")
        with pytest.raises(ValueError, match=name):
            load_policy(folder / "policy.json")
        (folder / f"{name}.json").write_bytes(original)


def published_copy(tmp_path):
    """The published policy and everything it hashes, in a scratch folder."""
    folder = tmp_path / "target_picks"
    folder.mkdir()
    for name in ("policy", "evidence", "extension", "japan", "tiers"):
        (folder / f"{name}.json").write_bytes((evaluation.OUTPUT / f"{name}.json").read_bytes())
    for name in (GROUP_EVIDENCE, SECOND_EVIDENCE):
        (tmp_path / name).parent.mkdir()
        (tmp_path / name).write_bytes((evaluation.OUTPUT.parent / name).read_bytes())
    return folder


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
    check = dict(spec="football-daily-v1", checked_at_utc=NOW, forecasts=[
        dict(report([record])["forecasts"][0], recorded_at_utc=record["recorded_at_utc"])])
    (ledger.parent / "latest.json").write_text(json.dumps(check), encoding="utf-8")
    assert len(run(tmp_path, tmp_path / "out", now=NOW)["picks"]) == 1
    assert json.loads((tmp_path / "out/target_picks.json").read_text(encoding="utf-8"))["spec"] == "target-picks-v1"
    assert "Home 1" in (tmp_path / "out/target_picks.md").read_text(encoding="utf-8")
    assert "Home 1 – Away" in (tmp_path / "out/target_picks.tr.md").read_text(encoding="utf-8")


STOP = dict(look_every=4, min_picks=3, upper_bound_below=.75)
LOOKED = "2026-12-27T00:00:00+00:00"


def stopping(*rules):
    return dict(policy(*(rules or [rule("1x2")])), stop_rule=STOP)


def game(event, home=0, away=1, start="2026-12-25T15:00:00+00:00", recorded="2026-12-23T08:00:00+00:00"):
    record = football(event, start=start, recorded=recorded)
    return "football", pd.Timestamp(start), record["fixture"], record["prediction"], home, away, recorded


def test_looks_happen_only_at_multiples_and_use_the_first_picks_in_order():
    value = stopping()
    assert due_looks(value, [game(str(i)) for i in range(3)], [], LOOKED) == []
    # Four losses come first; the later wins (same start, later id) wait for the next look.
    games = [game(str(i), 1, 0) for i in range(5, 9)] + [game(str(i)) for i in range(1, 5)]
    first, second = due_looks(value, games, [], LOOKED)
    assert (first["settled_picks"], first["rules"][0]["n"], first["rules"][0]["hits"]) == (4, 4, 0)
    assert set(first["rules"][0]) == {"sport", "league", "market", "n", "hits", "hit_rate", "ci95"}
    assert [row["market"] for row in first["suspended"]] == ["1x2"]
    assert set(first["suspended"][0]) == {"sport", "league", "market", "n", "hits", "hit_rate", "ci95"}
    # A suspension is not lifted or repeated, however well the rule does afterwards.
    assert second["rules"][0]["hits"] == 4 and second["suspended"] == []
    assert list(suspensions([first, second])) == [("football", "EN1", "1x2")]
    assert due_looks(value, games, [first, second], LOOKED) == []


def test_stop_rule_needs_enough_picks_and_a_low_upper_bound():
    games = [game(str(i), 1, 0) for i in range(4)]
    assert due_looks(stopping(), games, [], LOOKED)[0]["suspended"] == []
    few = dict(stopping(), stop_rule=dict(STOP, min_picks=5))
    assert due_looks(few, [game(str(i)) for i in range(4)], [], LOOKED)[0]["suspended"] == []


def test_late_results_do_not_rewrite_a_recorded_look(tmp_path):
    value = stopping()
    games = [game(str(i), 1, 0) for i in range(4)]
    write_looks(tmp_path, due_looks(value, games, [], LOOKED))
    saved = read_looks(tmp_path, value)
    # Earlier games whose losses arrive afterwards would have changed the first look.
    late = games + [game(f"late{i}", start="2026-12-24T12:00:00+00:00") for i in range(3)]
    assert due_looks(value, late, saved, LOOKED) == [] and read_looks(tmp_path, value) == saved
    second = due_looks(value, late + [game("9", 1, 0)], saved, LOOKED)[0]
    assert (second["settled_picks"], second["rules"][0]["n"], second["rules"][0]["hits"]) == (8, 8, 5)
    with pytest.raises(FileExistsError):
        write_looks(tmp_path, saved)
    # A new registration starts with no looks.
    assert read_looks(tmp_path, dict(value, registered_at_utc="2027-02-01T00:00:00+00:00")) == []
    write_looks(tmp_path, [dict(second, settled_picks=12)])
    with pytest.raises(ValueError):
        read_looks(tmp_path, value)


def test_suspended_rule_adds_no_new_pick_but_earlier_picks_still_count():
    value = stopping(rule("1x2"), rule("double_chance", low=.71))
    looks = due_looks(value, [game(str(i)) for i in range(4)], [], LOOKED)
    before = football("old", start="2027-01-02T15:00:00+00:00")
    after = football("new", start="2027-01-02T15:00:00+00:00", recorded=LOOKED)
    result = build_list(value, [], None, [before, after], report([before, after]), "2026-12-28T00:00:00+00:00", looks)
    # The lower ranked rule of the same game is still used.
    assert {p["event_id"]: p["market"] for p in result["picks"]} == {"old": "1x2", "new": "double_chance"}
    assert "Suspended: EN1 1X2, 0 of 4 hit" in list_markdown(result)
    games = [game(str(i)) for i in range(4)]
    games += [game("old", 1, 0), game("new", 0, 0, recorded=LOOKED)]
    section = score_list(value, games, looks)
    assert [(row["market"], row["n"], row["hits"]) for row in section["rules"]] == [
        ("1x2", 5, 1), ("double_chance", 1, 1)]
    assert section["rules"][1]["always_12_hit_rate"] == 0.
    assert "Suspended: EN1 1X2" in "\n".join(score_markdown(section))
    only = stopping()
    result = build_list(only, [], None, [after], report([after]), "2026-12-28T00:00:00+00:00",
                        due_looks(only, games[:4], [], LOOKED))
    assert result["picks"] == []


def test_no_settled_picks_only_adds_the_stop_rule_text():
    section = score_list(stopping(), [])
    assert section["total"]["n"] == 0 and section["suspended"] == []
    assert "No rule is suspended." in "\n".join(score_markdown(section))


@pytest.mark.parametrize("change", [dict(look_every=0), dict(min_picks=2.5), dict(upper_bound_below=1.), dict(extra=1)])
def test_invalid_stop_rule_is_rejected(tmp_path, change):
    root = evaluation.OUTPUT
    published = load_policy(root / "policy.json")
    assert published["stop_rule"] == dict(look_every=200, min_picks=30, upper_bound_below=.75)
    for name in ("evidence.json", "extension.json", "japan.json"):
        (tmp_path / name).write_bytes((root / name).read_bytes())
    published["stop_rule"].update(change)
    (tmp_path / "policy.json").write_text(json.dumps(published), encoding="utf-8")
    with pytest.raises(ValueError, match="stop rule"):
        load_policy(tmp_path / "policy.json")


def test_scorecard_script_records_looks_only_when_asked(tmp_path, monkeypatch):
    source = tmp_path / "docs/kanit/target_picks"
    source.mkdir(parents=True)
    evidence = {"spec": "test"}
    (source / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
    value = dict(stopping(), evidence=dict(
        file="evidence.json", canonical_sha256=hashlib.sha256(canonical(evidence)).hexdigest()))
    (source / "policy.json").write_text(json.dumps(value), encoding="utf-8")
    monkeypatch.setattr("bbtahmin.live_scorecard.settled_games",
                        lambda *inputs: [game(str(i)) for i in range(4)])
    (tmp_path / "data/football_ledger").mkdir(parents=True)
    live_scorecard.run(tmp_path, tmp_path / "out")
    assert not (tmp_path / LOOKS).exists()
    result = live_scorecard.run(tmp_path, tmp_path / "out", record_looks=True, now=LOOKED)
    assert [row["league"] for row in result["target_picks"]["suspended"]] == ["EN1"]
    assert [path.name for path in (tmp_path / LOOKS).iterdir()] == ["20261224T000000Z_000004.json"]
    live_scorecard.run(tmp_path, tmp_path / "out", record_looks=True, now=LOOKED)
    assert len(list((tmp_path / LOOKS).iterdir())) == 1


@pytest.mark.parametrize("league", ["JP_B1", "JP_B2"])
def test_published_japan_rules_need_the_minimum_and_the_data_gate(league):
    published = load_policy(evaluation.OUTPUT / "policy.json")
    prediction = dict(model="asia-separate-prior-policy-v1/elo", ev_kazanir=.25, selection_eligible=True)
    chosen = choose_pick(published, "basketball", dict(league=league), prediction)
    assert (chosen["pick"], chosen["market"]) == ("away", "winner")
    assert choose_pick(published, "basketball", dict(league=league), dict(prediction, ev_kazanir=.74)) is None
    assert choose_pick(published, "basketball", dict(league=league), dict(prediction, selection_eligible=False)) is None


def japan_report(home, away, league="JP_B1"):
    row = dict(league=league, home=home, away=away, start_utc="2026-12-25T10:05:00+00:00", market="winner",
               pick="home", model_probability=.8, threshold=.7, history=dict(n=0), event_id="1")
    return dict(generated_at_utc=NOW, upcoming_forecasts=1, picks=[row], withheld=[], record=None,
                stop_rule=None, suspended=[], in_force=True, registered_at_utc=REGISTERED, note="Note.")


def test_japanese_club_is_shown_in_english_and_unknown_name_falls_back():
    text = list_markdown(japan_report("北海道", "群馬"))
    assert "| Levanga Hokkaido – Gunma Crane Thunders |" in text
    assert "Winner: Levanga Hokkaido" in text
    assert "北海道" not in text and "群馬" not in text
    text = list_markdown(japan_report("未知クラブ", "群馬"))
    assert "未知クラブ – Gunma Crane Thunders" in text
    text = list_markdown(japan_report("Home", "Away", league="EN1"))
    assert "| Home – Away |" in text


def test_display_names_leave_report_unchanged():
    result = japan_report("北海道", "群馬")
    before = json.dumps(result, ensure_ascii=False, sort_keys=True)
    list_markdown(result)
    assert json.dumps(result, ensure_ascii=False, sort_keys=True) == before
    assert result["picks"][0]["home"] == "北海道"


@pytest.mark.parametrize(("probability", "expected"), [
    (.7499, None),
    (.75, "75%–80%"),
    (.7999, "75%–80%"),
    (.80, "80%–90%"),
    (.8999, "80%–90%"),
    (.90, "90%–100%"),
    (1.0, "90%–100%"),
    (1.0 - .2, "80%–90%"),
    (.1 + .7, "80%–90%"),
    (.3 + .6, "90%–100%"),
])
def test_probability_band_edges(probability, expected):
    assert _band(probability) == expected


def test_probability_bands_leave_existing_tables_and_json_picks_unchanged():
    winner = rule("winner", .75, "TR_BSL", models=("regional-prior-policy-v1",))
    one_x_two = rule("1x2", .75, "EN1")
    configured = dict(policy(winner, one_x_two), minimum_probability=.75)
    b_records = [basketball("b1", .75), basketball("b2", .7999), basketball("b3", .90), basketball("b4", 1.0)]
    b_report = dict(upcoming=[dict(fixture=r["forecasts"][0]["fixture"], source_confirmation_fresh=True)
                              for r in b_records])
    f_records = [football("f1", probabilities=(.80, .10, .10))]
    listed = build_list(configured, b_records, b_report, f_records, report(f_records), NOW)
    assert set(listed) == {
        "spec", "generated_at_utc", "registered_at_utc", "in_force", "minimum_probability", "record",
        "upcoming_forecasts", "picks", "withheld", "stop_rule", "suspended", "note",
    }
    assert len(listed["picks"]) == 5
    for pick in listed["picks"]:
        assert set(pick) == {
            "sport", "league", "event_id", "start_utc", "start_istanbul", "home", "away",
            "market", "pick", "model_probability", "threshold", "history",
            "forecast_recorded_at_utc", "forecast_sha256",
        }
    assert "By probability band: 75%–80%: 2, 80%–90%: 1, 90%–100%: 2." in list_markdown(listed)
    empty_listed = build_list(configured, [], None, [], None, NOW)
    assert "By probability band: 75%–80%: 0, 80%–90%: 0, 90%–100%: 0." in list_markdown(empty_listed)

    games = [
        ("basketball", pd.Timestamp(NOW), b_records[0]["forecasts"][0]["fixture"],
         b_records[0]["forecasts"][0]["prediction"], 90, 80, b_records[0]["recorded_at_utc"]),
        ("basketball", pd.Timestamp(NOW), b_records[1]["forecasts"][0]["fixture"],
         b_records[1]["forecasts"][0]["prediction"], 80, 90, b_records[1]["recorded_at_utc"]),
        ("basketball", pd.Timestamp(NOW), b_records[2]["forecasts"][0]["fixture"],
         b_records[2]["forecasts"][0]["prediction"], 90, 80, b_records[2]["recorded_at_utc"]),
        ("basketball", pd.Timestamp(NOW), b_records[3]["forecasts"][0]["fixture"],
         b_records[3]["forecasts"][0]["prediction"], 90, 80, b_records[3]["recorded_at_utc"]),
        ("football", pd.Timestamp(NOW), f_records[0]["fixture"],
         f_records[0]["prediction"], 2, 0, f_records[0]["recorded_at_utc"]),
    ]
    section = score_list(configured, games)
    by_band = {(row["sport"], row["band"]): row for row in section["probability_bands"]}
    assert len(section["probability_bands"]) == 6
    assert by_band["basketball", "75%–80%"] == dict(
        sport="basketball", band="75%–80%", n=2, hits=1, hit_rate=.5, ci95=wilson(.5, 2),
        mean_probability=pytest.approx((.75 + .7999) / 2), gap=pytest.approx((.75 + .7999) / 2 - .5))
    assert by_band["basketball", "80%–90%"] == dict(
        sport="basketball", band="80%–90%", n=0, hits=0, hit_rate=None, ci95=None,
        mean_probability=None, gap=None)
    assert by_band["basketball", "90%–100%"] == dict(
        sport="basketball", band="90%–100%", n=2, hits=2, hit_rate=1.0, ci95=wilson(1.0, 2),
        mean_probability=pytest.approx(.95), gap=pytest.approx(-.05))
    assert by_band["football", "75%–80%"] == dict(
        sport="football", band="75%–80%", n=0, hits=0, hit_rate=None, ci95=None,
        mean_probability=None, gap=None)
    assert by_band["football", "80%–90%"] == dict(
        sport="football", band="80%–90%", n=1, hits=1, hit_rate=1.0, ci95=wilson(1.0, 1),
        mean_probability=pytest.approx(.80), gap=pytest.approx(-.20))
    assert by_band["football", "90%–100%"] == dict(
        sport="football", band="90%–100%", n=0, hits=0, hit_rate=None, ci95=None,
        mean_probability=None, gap=None)

    lines = score_markdown(section)
    header = ("| League | Market | Threshold | n | Hit rate (95% CI) | Mean probability | Gap | "
              "Always 12, same games | Rule's hit rate, last completed season |")
    assert lines[lines.index(header):lines.index("### Settled picks by model probability") - 1] == [
        header,
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
        f"| Total | All | | 5 | {_rate(section['total'])} | 85.0% | +5.0 pp | | |",
        f"| TR_BSL | Winner | 75% | 4 | {_rate(section['rules'][0])} | 86.2% | +11.2 pp |  | 80.0% [72.0%, 87.0%] |",
        "| EN1 | 1X2 | 75% | 1 | 100.0% [20.7%, 100.0%] | 80.0% | -20.0 pp |  | 80.0% [72.0%, 87.0%] |",
    ]
    assert "| Sport | Band | n | Hits | Hit rate (95% CI) | Mean probability | Gap |" in lines
    assert "| Basketball | 75%–80% | 2 | 1 | 50.0% [9.5%, 90.5%] | 77.5% | +27.5 pp |" in lines
    assert "| Basketball | 80%–90% | 0 | — | — | — | — |" in lines
    assert "| Basketball | 90%–100% | 2 | 2 | 100.0% [34.2%, 100.0%] | 95.0% | -5.0 pp |" in lines
    assert "| Football | 75%–80% | 0 | — | — | — | — |" in lines
    assert "| Football | 80%–90% | 1 | 1 | 100.0% [20.7%, 100.0%] | 80.0% | -20.0 pp |" in lines
    assert "| Football | 90%–100% | 0 | — | — | — | — |" in lines


def test_first_registration_is_unchanged_and_es1_double_chance_is_a_later_group():
    published = load_policy(evaluation.OUTPUT / "policy.json")
    group, _ = published.pop("groups")
    published.pop("core")
    # The first registration as published on 22 December 2026. A change needs a new registration.
    assert (hashlib.sha256(canonical(published)).hexdigest()
            == "685fee746e28d373c65d297bc4273709efe3c2e729f9183e32511e8cc00a581c")
    assert group["registered_at_utc"] == LATER and group["minimum_probability"] == .75
    assert group["stop_rule"] == published["stop_rule"]
    (added,) = group["rules"]
    assert (added["sport"], added["league"], added["market"]) == ("football", "ES1", "double_chance")
    assert added["threshold"] == .75 and added["models"] == ["football-opponent-v1"]
    assert (added["history"]["season"], added["history"]["hits"], added["history"]["n"]) == ("2025-26", 151, 190)


@pytest.mark.parametrize("change", [
    lambda group: group.update(registered_at_utc="2026-12-24T00:00:00+00:00"),
    lambda group: group.update(registered_at_utc="2026-12-01T00:00:00+00:00"),
    lambda group: group.update(minimum_probability=.7),
    lambda group: group.update(extra=1),
    lambda group: group.pop("stop_rule"),
    lambda group: group["stop_rule"].update(min_picks=0),
    lambda group: group["evidence"].update(canonical_sha256="0" * 64),
    lambda group: group["rules"][0].update(threshold=.7),
    lambda group: group["rules"][0].update(league="EN1"),
    lambda group: group["rules"][0]["history"].update(hits=170),
    lambda group: group["rules"][0]["confirm"].update(hits=170),
    lambda group: group["rules"][0]["select"].update(n=1),
])
def test_tampered_group_is_refused(tmp_path, change):
    folder = published_copy(tmp_path)
    value = load_policy(folder / "policy.json")
    change(value["groups"][0])
    (folder / "policy.json").write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError):
        load_policy(folder / "policy.json")


def test_tampered_group_evidence_is_refused(tmp_path):
    folder = published_copy(tmp_path)
    evidence = json.loads((tmp_path / GROUP_EVIDENCE).read_text(encoding="utf-8"))
    evidence["seed"] += 1
    (tmp_path / GROUP_EVIDENCE).write_text(json.dumps(evidence), encoding="utf-8")
    with pytest.raises(ValueError, match="group evidence"):
        load_policy(folder / "policy.json")


def grouped(*first, later=("double_chance",), at=LATER):
    """A first registration and one later group, both with the short stop rule."""
    rules = [dict(item, history=item["confirm"]) for item in (rule(market, low=.9) for market in later)]
    return dict(stopping(*(first or [rule("1x2")])), groups=[dict(
        registered_at_utc=at, minimum_probability=.7, stop_rule=STOP, rules=rules)])


# The first group's 1X2 rule needs 70%, so only the later double chance rule is met.
CLOSE = (.5, .3, .2)


def close(event, home=0, away=1, start="2027-01-02T15:00:00+00:00", recorded="2026-12-30T08:00:00+00:00",
          probabilities=CLOSE):
    record = football(event, start=start, recorded=recorded, probabilities=probabilities)
    return "football", pd.Timestamp(start), record["fixture"], record["prediction"], home, away, recorded


def test_each_group_starts_at_its_own_registration():
    value = grouped()
    early, at = "2026-12-31T23:59:59+00:00", LATER
    records = [football("before", start=early, probabilities=CLOSE), football("at", start=at, probabilities=CLOSE),
               football("first", start=early)]
    result = build_list(value, [], None, records, report(records), NOW)
    assert [(p["event_id"], p["market"], p.get("registered_at_utc")) for p in result["picks"]] == [
        ("first", "1x2", None), ("at", "double_chance", LATER)]
    assert result["in_force"] and [group["in_force"] for group in result["groups"]] == [False]
    text = list_markdown(result)
    assert "Double chance: 1X (rule from 01 Jan 2027)" in text and "1X2: Home first |" in text
    section = score_list(value, [close("before", 1, 0, early), close("at", 1, 0, at), game("first", 1, 0, early)])
    assert (section["scored_games"], section["total"]["n"]) == (3, 1)
    (group,) = section["groups"]
    assert (group["scored_games"], group["total"]["n"], group["total"]["hits"]) == (1, 1, 1)


def test_earlier_registration_keeps_priority_and_its_numbers():
    value = grouped()
    alone = {key: item for key, item in value.items() if key != "groups"}
    # Both rules are met by "both"; the later one has the better record but does not take it.
    records = [football("both", start="2027-01-02T15:00:00+00:00"),
               football("close", start="2027-01-02T15:00:00+00:00", probabilities=CLOSE)]
    old, new = (build_list(item, [], None, records, report(records), NOW) for item in (alone, value))
    assert [p["market"] for p in new["picks"] if p["event_id"] == "both"] == ["1x2"]
    assert [p for p in new["picks"] if "registered_at_utc" not in p] == old["picks"]
    assert "groups" not in old
    games = [game("both", 1, 0, "2027-01-02T15:00:00+00:00"), close("close", 0, 0)]
    old, new = score_list(alone, games), score_list(value, games)
    assert {key: item for key, item in new.items() if key != "groups"} == old
    (row,) = new["groups"][0]["rules"]
    assert (row["n"], row["hits"], row["always_12_hit_rate"]) == (1, 1, 0.)
    lines = score_markdown(new)
    assert "| EN1 | Double chance (from 01 Jan 2027) | 70% | 1 | 100.0% [20.7%, 100.0%] | 80.0% | -20.0 pp | 0.0% | " \
           "80.0% [90.0%, 87.0%] |" in lines
    assert [line for line in score_markdown(old) if line.startswith("|")] == [
        line for line in lines if line.startswith("|") and "(from" not in line]


def test_looks_and_suspensions_are_counted_apart(tmp_path):
    value = grouped()
    alone = {key: item for key, item in value.items() if key != "groups"}
    first = [game(str(i), 1, 0, "2027-01-02T15:00:00+00:00") for i in range(4)]
    # Three later picks and four first ones: seven together, but only the first group is due.
    three = [close(f"c{i}", 0, 1) for i in range(3)]
    due = due_looks(value, first + three, [], LOOKED)
    assert due == due_looks(alone, first + three, [], LOOKED) and len(due) == 1
    write_looks(tmp_path, due)
    more = due_looks(value, first + three + [close("c3", 0, 1)], read_looks(tmp_path, value), LOOKED)
    assert [(look["registered_at_utc"], look["settled_picks"]) for look in more] == [(LATER, 4)]
    assert [row["market"] for row in more[0]["suspended"]] == ["double_chance"]
    write_looks(tmp_path, more)
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "20261224T000000Z_000004.json", "20270101T000000Z_000004.json"]
    looks = read_looks(tmp_path, value)
    assert looks == due + more and read_looks(tmp_path, alone) == due
    after = [football("new", start="2027-01-05T15:00:00+00:00", recorded=LOOKED, probabilities=CLOSE),
             football("still", start="2027-01-05T15:00:00+00:00", recorded=LOOKED)]
    result = build_list(value, [], None, after, report(after), "2027-01-04T00:00:00+00:00", looks)
    assert [p["event_id"] for p in result["picks"]] == ["still"]
    assert result["suspended"] == [] and [row["market"] for row in result["groups"][0]["suspended"]] == ["double_chance"]
    # A look saved under another registration's name is refused.
    (tmp_path / "20270101T000000Z_000004.json").write_text(json.dumps(due[0]), encoding="utf-8")
    with pytest.raises(ValueError):
        read_looks(tmp_path, value)


def test_a_look_of_one_group_does_not_stop_the_same_rule_of_another():
    value = grouped(rule("1x2", .7), later=("1x2",))
    games = [game(str(i), 0, 1) for i in range(4)]
    looks = due_looks(value, games, [], LOOKED)
    assert [row["market"] for row in looks[0]["suspended"]] == ["1x2"]
    record = football("new", start="2027-01-05T15:00:00+00:00", recorded=LOOKED)
    result = build_list(value, [], None, [record], report([record]), "2027-01-04T00:00:00+00:00", looks)
    assert [(p["market"], p["registered_at_utc"]) for p in result["picks"]] == [("1x2", LATER)]


def test_published_es1_double_chance_needs_no_existing_rule_met():
    published = load_policy(evaluation.OUTPUT / "policy.json")

    def listed(start, probabilities, over=.5):
        record = football("1", start=start, probabilities=probabilities, over=over)
        payload = copy.deepcopy(record)
        payload.pop("payload_sha256")
        payload["fixture"]["league"] = "ES1"
        record = dict(payload, payload_sha256=digest(payload))
        return [p["market"] for p in build_list(published, [], None, [record], report([record]), NOW)["picks"]]

    january = "2027-01-02T15:00:00+00:00"
    assert listed(january, (.5, .25, .25)) == ["double_chance"]
    assert listed(january, (.5, .26, .24)) == ["double_chance"]
    assert listed(january, (.4, .3, .3)) == []
    assert listed(january, (.8, .1, .1)) == ["1x2"]
    assert listed(january, (.5, .3, .2), over=.8) == ["over_under_2.5"]
    assert listed("2026-12-31T23:59:59+00:00", (.5, .3, .2)) == []


def test_published_second_list_is_the_passed_pairs_of_its_evidence(tmp_path):
    group = load_policy(evaluation.OUTPUT / "policy.json")["groups"][1]
    evidence = json.loads((evaluation.OUTPUT.parent / SECOND_EVIDENCE).read_text(encoding="utf-8"))
    assert group["registered_at_utc"] == SECOND
    assert (group["minimum_probability"], group["maximum_probability"]) == (.7, .75)
    assert group["stop_rule"] == dict(look_every=200, min_picks=30, upper_bound_below=.7)
    assert ([(row["league"], row["market"]) for row in group["rules"]]
            == [(pair["league"], pair["market"]) for pair in evidence["pairs"] if pair["passed"]]
            == [("E", "winner"), ("IT1", "double_chance"), ("NBA", "winner")])
    folder = published_copy(tmp_path)
    for change in (lambda item: item.update(maximum_probability=.8), lambda item: item.pop("maximum_probability")):
        value = load_policy(evaluation.OUTPUT / "policy.json")
        change(value["groups"][1])
        (folder / "policy.json").write_text(json.dumps(value), encoding="utf-8")
        with pytest.raises(ValueError, match="maximum"):
            load_policy(folder / "policy.json")


def banded():
    """A first list from 75% and a second list from 70% up to it, on the same rule."""
    value = grouped(rule("1x2"), later=("1x2",))
    value["minimum_probability"] = .75
    value["groups"][0]["maximum_probability"] = .75
    return value


def test_second_list_takes_only_its_band_and_leaves_the_first_list_alone():
    start = "2027-01-02T15:00:00+00:00"
    records = [football(event, start=start, probabilities=(p, .9 - p, .1))
               for event, p in (("a", .6999), ("b", .70), ("c", .7499), ("d", .75), ("e", .8))]
    result = build_list(banded(), [], None, records, report(records), NOW)
    assert [row["event_id"] for row in result["picks"] if "maximum_probability" in row] == ["b", "c"]
    first = dict(banded(), groups=[])
    assert ([row for row in result["picks"] if "maximum_probability" not in row]
            == build_list(first, [], None, records, report(records), NOW)["picks"])
    text = list_markdown(result)
    assert "75%–80%: 1, 80%–90%: 1" in text and text.count("| Kickoff") == 2
    assert text.index("| 80.0% |") < text.index("## Second list, 70% to 75%") < text.index("| 70.0% |")

    games = [("football", pd.Timestamp(start), record["fixture"], record["prediction"], 1, 0,
              pd.Timestamp("2026-12-23T08:00:00+00:00")) for record in records]
    section = score_list(banded(), games)
    assert section["total"] == score_list(first, games)["total"] and section["total"]["n"] == 2
    second = section["groups"][0]
    assert second["total"]["n"] == 2 and second["maximum_probability"] == .75
    assert [(row["sport"], row["band"], row["n"]) for row in second["probability_bands"]] == [
        ("basketball", "70%–75%", 0), ("football", "70%–75%", 2)]
    results = list_results(banded(), games, [], records, dict(forecasts=[]), "2027-01-04T06:00:00+00:00")
    assert [(row["n"], row.get("maximum_probability")) for row in results["totals"]] == [(2, None), (2, .75)]


def test_turkish_second_list_has_its_own_section_and_counts():
    mark = dict(registered_at_utc=SECOND, maximum_probability=.75)
    group = dict(mark, rules=[dict(league="NBA", market="winner")], suspended=[])
    done = dict(state="miss", home_score=90, away_score=99)
    results = dict(days=7, totals=[dict(registered_at_utc=REGISTERED, n=0, hits=0), dict(mark, n=1, hits=0)],
                   picks=[turkish_row("x", "2026-12-24T15:00:00+00:00", probability=.71, **mark, **done)])
    text = turkish_markdown(turkish_report(turkish_row(), turkish_row("y", probability=.72, **mark),
                                           groups=[group], results=results))
    assert "**1 tahmin**" in text and "ayrı sayılır" not in text and "## Son 7 gün" not in text
    order = ["İkinci liste (%70–75): 0/1 tuttu", "## Bugün", "**%88**", "## İkinci liste (%70–75)", "**%72**",
             "### Biten maçlar · 0/1 tuttu", "❌ tutmadı · 90–99", "İkinci liste (%70–75), 8 Ocak 2027 03:00"]
    assert [text.index(part) for part in order] == sorted(text.index(part) for part in order)


def turkish_row(event="1", start="2026-12-25T15:30:00+00:00", market="winner", pick="home",
                probability=.8844, league="TR_BSL", **extra):
    return dict(sport="basketball", league=league, event_id=event, start_utc=start, home="Ev", away="Konuk",
                market=market, pick=pick, model_probability=probability, **extra)


def turkish_report(*rows, **extra):
    return dict(dict(generated_at_utc="2026-12-25T00:36:00+00:00", registered_at_utc=REGISTERED, in_force=True,
                     picks=list(rows), withheld=[], suspended=[], record=None), **extra)


@pytest.mark.parametrize(("market", "pick", "text"), [
    ("winner", "home", "Ev kazanır"), ("winner", "away", "Konuk kazanır"), ("1x2", "draw", "beraberlik"),
    ("double_chance", "1X", "Ev kaybetmez"), ("double_chance", "X2", "Konuk kaybetmez"),
    ("double_chance", "12", "beraberlik olmaz"), ("over_under_2.5", "over", "2,5 gol üstü"),
    ("over_under_2.5", "under", "2,5 gol altı"), ("both_teams_score", "yes", "karşılıklı gol var"),
    ("both_teams_score", "no", "karşılıklı gol yok")])
def test_turkish_pick_words(market, pick, text):
    result = turkish_markdown(turkish_report(turkish_row(market=market, pick=pick)))
    assert f"\n{text} · **%88**\n" in result


def test_turkish_layout_sorts_by_kickoff_under_istanbul_days():
    rows = [turkish_row("late", "2026-12-26T12:00:00+00:00"),
            # 22:30 UTC on the 25th is already the 26th in Istanbul.
            turkish_row("night", "2026-12-25T22:30:00+00:00", probability=.7999999999999999),
            turkish_row("first", probability=.95)]
    before = copy.deepcopy(turkish_report(*rows))
    report = copy.deepcopy(before)
    text = turkish_markdown(report)
    assert report == before and turkish_markdown(report) == text
    assert "Hazırlanma: 25 Aralık 2026 03:36 (İstanbul)" in text
    assert "**3 tahmin** · %75–80: 0 · %80–90: 2 · %90–100: 1" in text
    assert "## Bugün · 25 Aralık Cuma\n\n**18:30** · Basketbol Süper Ligi · Ev – Konuk\\\nEv kazanır · **%95**" in text
    assert text.index("**18:30**") < text.index("## 26 Aralık Cumartesi") < text.index("**01:30**")
    assert text.index("**01:30**") < text.index("**15:00**")
    assert text.count("Bahis tavsiyesi değildir") == 1 and "|" not in text
    assert "[karne](scorecard.md)" in text and "Canlı kayıt" not in text


def test_turkish_empty_list_live_record_and_start():
    live = dict(n=413, hits=339, hit_rate=339 / 413)
    text = turkish_markdown(turkish_report(in_force=False, record=dict(live=live)))
    assert "**0 tahmin**" in text and "listelenecek tahmin yok" in text and "## " not in text
    assert "339/413 tuttu (%82)" in text and "geriye dönük" in text
    assert "Liste başlangıcı: 24 Aralık 2026 03:00 (İstanbul)" in text


def test_turkish_held_picks_say_why():
    text = turkish_markdown(turkish_report(withheld=[turkish_row(league="ABA")]))
    assert "Bekletilen: 1 maç." in text and "program kontrolü maçı doğrulayamadı" in text
    assert "- 25 Aralık 18:30 · Adriyatik Ligi (ABA) · Ev – Konuk" in text


def test_turkish_later_es1_group_and_its_picks_are_marked():
    since = "2027-01-01T00:00:00+00:00"
    group = dict(registered_at_utc=since, rules=[dict(league="ES1", market="double_chance")], suspended=[])
    row = turkish_row(league="ES1", market="double_chance", pick="1X", start="2027-01-02T15:00:00+00:00",
                      registered_at_utc=since)
    text = turkish_markdown(turkish_report(row, groups=[group]))
    assert "Ek kural, 1 Ocak 2027 03:00 (İstanbul)" in text and "İspanya La Liga çifte şans. Ayrı sayılır." in text
    assert "Ev kaybetmez · **%88** · ayrı sayılır" in text


@pytest.mark.parametrize("change", [dict(market="handicap"), dict(pick="draw"), dict(league="XX1"),
                                    dict(probability=1.2), dict(probability=float("nan"))])
def test_turkish_unknown_values_raise(change):
    with pytest.raises(ValueError):
        turkish_markdown(turkish_report(turkish_row(**change)))


def test_every_policy_league_has_a_turkish_name():
    published = load_policy(evaluation.ROOT / "docs/kanit/target_picks/policy.json")
    codes = {r["league"] for group in [published, *published.get("groups", [])] for r in group["rules"]}
    assert codes <= set(LEAGUE_NAMES)


def test_turkish_failure_leaves_a_notice_instead_of_stopping_the_list(capsys):
    good = turkish_report(turkish_row())
    assert turkish_or_notice(good) == turkish_markdown(good)
    assert "::warning::" not in capsys.readouterr().out
    text = turkish_or_notice(turkish_report(turkish_row(league="XX")))
    assert "target_picks.md" in text and "%88" not in text
    assert "::warning::" in capsys.readouterr().out


def finished(event, start, home, away, league="EN1"):
    return ("football", pd.Timestamp(start), dict(football(event, start=start)["fixture"], league=league),
            football(event)["prediction"], home, away, pd.Timestamp("2026-12-23T08:00:00+00:00"))


def test_results_match_the_scorecard_and_keep_a_week():
    value = policy(rule("1x2"))
    games = [finished("old", "2026-12-25T15:00:00+00:00", 2, 0), finished("won", "2027-01-02T15:00:00+00:00", 2, 0),
             finished("lost", "2027-01-03T15:00:00+00:00", 0, 1)]
    # 21:30 UTC on the 3rd is already the 4th in Istanbul.
    records = [football("won", start="2027-01-02T15:00:00+00:00"), football("open", start="2027-01-03T21:30:00+00:00"),
               football("held", start="2027-01-03T16:00:00+00:00"), football("next", start="2027-01-09T15:00:00+00:00")]
    check = dict(forecasts=[dict(fixture=records[2]["fixture"], status="fixture_review_required")])
    result = list_results(value, games, [], records, check, "2027-01-04T06:00:00+00:00")
    total = score_list(value, games)["total"]
    assert (result["totals"][0]["n"], result["totals"][0]["hits"]) == (total["n"], total["hits"]) == (3, 2)
    assert [(row["event_id"], row["state"], row["home_score"]) for row in result["picks"]] == [
        ("won", "hit", 2), ("lost", "miss", 0), ("held", "excluded", None), ("open", "pending", None)]


def test_turkish_results_come_first_and_every_state_is_shown():
    def done(event, start, state, score=(None, None), **extra):
        return turkish_row(event, start, state=state, home_score=score[0], away_score=score[1], **extra)
    since = "2027-01-01T00:00:00+00:00"
    results = dict(days=7, totals=[dict(registered_at_utc=REGISTERED, n=4, hits=3),
                                   dict(registered_at_utc=since, n=1, hits=1)],
                   picks=[done("a", "2026-12-23T12:00:00+00:00", "miss", (70, 80)),
                          done("b", "2026-12-24T12:00:00+00:00", "hit", (90, 80)),
                          done("c", "2026-12-24T13:00:00+00:00", "pending"),
                          done("d", "2026-12-24T14:00:00+00:00", "excluded"),
                          done("e", "2026-12-24T22:00:00+00:00", "hit", (81, 80), registered_at_utc=since)])
    text = turkish_markdown(turkish_report(turkish_row(), turkish_row("z", "2026-12-26T12:00:00+00:00"),
                                           results=results))
    order = ["Listenin başından beri: 3/4 tuttu (%75)", "ayrı): 1/1 tuttu", "## Bugün · 25 Aralık Cuma\n", "81–80",
             "**18:30**", "## Son 7 gün · 1/2 tuttu", "### 24 Aralık Perşembe · 1/1 tuttu", "✅ tuttu · 90–80",
             "⏳ sonuç bekliyor", "➖ sayılmadı", "### 23 Aralık Çarşamba · 0/1 tuttu", "❌ tutmadı · 70–80",
             "## 26 Aralık Cumartesi"]
    assert [text.index(part) for part in order] == sorted(text.index(part) for part in order)
    assert "sonuçları bu kez hazırlanamadı" in turkish_markdown(turkish_report(turkish_row(), results=None))


def test_failed_results_or_old_football_report_do_not_stop_the_list(tmp_path, monkeypatch, capsys):
    test_script_writes_both_files(tmp_path)
    assert json.loads((tmp_path / "out/target_picks.json").read_text(encoding="utf-8"))["results"]["picks"] == []
    monkeypatch.setattr("scripts.live_scorecard.load_inputs", lambda root: 1 / 0)
    result = run(tmp_path, tmp_path / "out", now=NOW)
    assert result["results"] is None and len(result["picks"]) == 1 and "::warning::" in capsys.readouterr().out
    path = tmp_path / "data/football_ledger/latest.json"
    path.write_text(json.dumps(dict(json.loads(path.read_text(encoding="utf-8")),
                                    checked_at_utc="2026-12-22T00:00:00+00:00")), encoding="utf-8")
    result = run(tmp_path, tmp_path / "out", now="2026-12-24T10:00:00+00:00")
    assert not result["picks"] and len(result["withheld"]) == 1


def test_workflow_lists_basketball_when_football_fails_and_skips_only_the_daily_backup():
    text = (evaluation.ROOT / ".github/workflows/sports-data.yml").read_text(encoding="utf-8")
    steps = {step.split("id: ")[1].split()[0]: step for step in text.split("      - name: ") if "        id: " in step}
    restored = "(steps.football.outcome == 'success' || steps.football_restore.outcome == 'success')"
    assert all(restored in steps[name] for name in ("scorecard", "target_picks", "persist"))
    assert "steps.football.outcome != 'success'" in steps["football_restore"]
    assert "steps.shadow.outcome != 'success'" in steps["shadow_restore"]
    assert "(steps.shadow.outcome == 'success' || steps.shadow_restore.outcome == 'success')" in steps["persist"]
    assert "github.event.schedule == '30 6 * * *'" in steps["recent"] and "|| recent=0" in steps["recent"]
    assert "needs.gate.outputs.needed != 'false'" in text


CORE_START = "2026-12-28T00:00:00+00:00"
CORE_GAME = "2026-12-29T15:00:00+00:00"


def cored(value=None, look_every=4):
    """A main list from 75% with a core tier on it."""
    past = dict(n=10, hits=9, hit_rate=.9, ci95=wilson(.9, 10), mean_probability=.88, picks_per_week=2.)
    both = dict(confirm=past, select=past)
    return dict(value or dict(policy(rule("1x2")), minimum_probability=.75), core=dict(
        registered_at_utc=CORE_START, minimum_probability=.8, marked_probability=.85,
        stop_rule=dict(look_every=look_every, upper_bound_below=.8), evidence={}, record=dict(core=both, marked=both)))


def without_core(value):
    return {key: item for key, item in value.items() if key != "core"}


def core_records(start=CORE_GAME):
    return [football(event, start=start, probabilities=(p, .95 - p, .05)) for event, p in (
        ("a", .75), ("b", .7999), ("c", .80), ("d", .8499), ("e", .85))]


def core_game(event, won, start=CORE_GAME, recorded="2026-12-23T08:00:00+00:00", probability=.8):
    record = football(event, start=start, recorded=recorded, probabilities=(probability, .95 - probability, .05))
    return ("football", pd.Timestamp(start), record["fixture"], record["prediction"], int(won), int(not won),
            recorded)


def test_core_tier_edges_and_marks():
    records = core_records()
    core = build_list(cored(), [], None, records, report(records), NOW)["core"]
    assert [(row["event_id"], row["marked"]) for row in core["picks"]] == [("c", False), ("d", False), ("e", True)]
    assert not core["in_force"] and core["withdrawn"] is None


def test_core_tier_is_a_view_that_changes_no_other_output():
    value = cored(dict(banded(), stop_rule=STOP))
    start = "2027-01-02T15:00:00+00:00"
    records = [*core_records(start), football("second", start=start, probabilities=(.72, .2, .08))]
    new, old = (build_list(item, [], None, records, report(records), NOW) for item in (value, without_core(value)))
    assert [row["event_id"] for row in old["picks"]] == ["a", "b", "c", "d", "e", "second"]
    core = new.pop("core")
    assert json.dumps(new) == json.dumps(old)
    assert [{key: item for key, item in row.items() if key != "marked"} for row in core["picks"]] == old["picks"][2:5]
    english = list_markdown(dict(new, core=core))
    table = "| Kickoff (Istanbul)"
    assert english.endswith(list_markdown(old)[list_markdown(old).index(table):])
    turkish = turkish_markdown(dict(new, core=core))
    assert turkish.index("## Çekirdek liste (%80 ve üzeri)") < turkish.index("## Bugün")
    today = turkish_markdown(old).index("\n## Bugün")
    assert turkish.startswith(turkish_markdown(old)[:today]) and turkish.endswith(turkish_markdown(old)[today:])

    games = [core_game(str(i), i % 2, start) for i in range(9)]
    old_looks, looks = due_looks(without_core(value), games, [], LOOKED), due_looks(value, games, [], LOOKED)
    assert looks[:len(old_looks)] == old_looks and len(old_looks) == 2 and len(looks) > 2
    scored, before = score_list(value, games, looks), score_list(without_core(value), games, old_looks)
    assert scored.pop("core")["total"]["n"] > 0 and json.dumps(scored) == json.dumps(before)
    check = dict(forecasts=[])
    shown = list_results(value, games, [], records, check, "2027-01-04T06:00:00+00:00", looks)
    assert shown.pop("core")["n"] > 0
    assert shown == list_results(without_core(value), games, [], records, check, "2027-01-04T06:00:00+00:00", old_looks)


def test_core_tier_counts_only_games_from_its_registration():
    early = "2026-12-27T23:59:59+00:00"
    records = [football("before", start=early, probabilities=(.9, .05, .05)),
               football("at", start=CORE_START, probabilities=(.9, .05, .05))]
    result = build_list(cored(), [], None, records, report(records), NOW)
    assert len(result["picks"]) == 2 and [row["event_id"] for row in result["core"]["picks"]] == ["at"]
    games = [core_game("before", True, early), core_game("at", True, CORE_START), core_game("low", True, probability=.79),
             core_game("lost", False, probability=.9)]
    section = score_list(cored(), games)
    assert section["total"]["n"] == 4
    core = section["core"]
    assert (core["total"]["n"], core["total"]["hits"], core["marked"]["n"]) == (2, 1, 1)
    assert [(row["league"], row["n"]) for row in core["leagues"]] == [("EN1", 2)]
    text = "\n".join(score_markdown(section))
    assert "### Core list" in text and "| All core picks | 2 | 1 |" in text and "| ★ at least 85% | 1 | 0 |" in text


def test_core_looks_are_append_only_and_can_withdraw_the_tier(tmp_path):
    value = cored()
    bad = [core_game(str(i), i == 0) for i in range(4)]
    assert due_looks(value, bad[:3], [], LOOKED) == []
    due = due_looks(value, bad, [], LOOKED)
    assert [(look["settled_picks"], look["total"]["hits"], look["withdrawn"]) for look in due] == [(4, 1, True)]
    write_looks(tmp_path, due)
    (path,) = tmp_path.iterdir()
    assert path.name == "core_20261228T000000Z_000004.json"
    saved = path.read_bytes()
    looks = read_looks(tmp_path, value)
    assert looks == due
    with pytest.raises(FileExistsError):
        write_looks(tmp_path, due)
    # Late wins do not rewrite it, no further look follows, and the main list has no such look.
    late = bad + [core_game(f"late{i}", True, CORE_START) for i in range(8)]
    assert due_looks(value, late, looks, LOOKED) == [] and path.read_bytes() == saved
    assert read_looks(tmp_path, without_core(value)) == []

    records = [football("old", start=CORE_GAME), football("new", start=CORE_GAME, recorded=LOOKED)]
    result = build_list(dict(value, minimum_probability=.5), [], None, records, report(records), CORE_START, looks)
    assert len(result["picks"]) == 2 and result["core"]["picks"] == [] and result["core"]["withdrawn"] == due[0]
    assert "**Withdrawn** at the 4-pick look: 1 of 4 hit" in list_markdown(result)
    assert "Geri çekildi" in turkish_markdown(dict(result, picks=[]))
    # Forecasts frozen before the withdrawal stay counted, later ones do not.
    after = bad + [core_game("frozen before", True), core_game("frozen after", True, recorded=LOOKED)]
    assert score_list(value, after, looks)["core"]["total"]["n"] == 5
    # A new registration starts with no looks; a wrong file is refused.
    moved = copy.deepcopy(value)
    moved["core"]["registered_at_utc"] = "2027-03-01T00:00:00+00:00"
    assert read_looks(tmp_path, moved) == []
    path.write_text(json.dumps(dict(due[0], settled_picks=8)), encoding="utf-8")
    with pytest.raises(ValueError, match="core_"):
        read_looks(tmp_path, value)


def test_good_core_looks_follow_each_other():
    games = [core_game(str(i), True) for i in range(9)]
    assert [(look["settled_picks"], look["withdrawn"]) for look in due_looks(cored(), games, [], LOOKED)] == [
        (4, False), (8, False)]


@pytest.mark.parametrize("now", [NOW, "2026-12-28T06:00:00+00:00"])
def test_pages_render_with_zero_core_picks(now):
    result = build_list(cored(), [], None, [], None, now)
    result["results"] = list_results(cored(), [], [], [], None, now)
    assert result["results"]["core"] == dict(n=0, hits=0)
    text = turkish_markdown(result)
    assert "## Çekirdek liste (%80 ve üzeri)" in text and "Şu anda çekirdek tahmin yok." in text
    assert ("Başlangıç: 28 Aralık 2026 03:00" in text) == (now == NOW)
    assert ("sonrasındaki maçlar: henüz sonuç yok" in text) == (now != NOW)
    assert "No core picks now." in list_markdown(result)


def test_turkish_core_picks_are_marked():
    records = core_records()
    text = turkish_markdown(build_list(cored(), [], None, records, report(records), NOW))
    section = text[text.index("## Çekirdek"):text.index("## Bugün")]
    assert section.count("**%84**\n") == 1 and section.count("**%85** ★") == 1 and "%79" not in section
    assert "★" not in text[text.index("## Bugün"):] and "söz değildir" in section


def test_double_chance_types_are_split_and_descriptive():
    value = policy(rule("double_chance"))
    games = [close("x", 1, 0), close("y", 0, 0), close("z", 0, 0, probabilities=(.45, .1, .45))]
    rows = score_list(value, games)["double_chance_types"]
    assert [(row["type"], row["n"], row["hits"]) for row in rows] == [("12", 1, 0), ("1X or X2", 2, 2)]
    assert "| 12 | 1 | 0 |" in "\n".join(score_markdown(score_list(value, games)))


def test_published_core_tier_matches_its_evidence(tmp_path):
    published = load_policy(evaluation.OUTPUT / "policy.json")
    result = json.loads((evaluation.OUTPUT / "tiers.json").read_text(encoding="utf-8"))
    core_tier.check(result, published)
    core = published["core"]
    assert (core["minimum_probability"], core["marked_probability"]) == (.8, .85)
    assert core["stop_rule"] == dict(look_every=200, upper_bound_below=.8)
    assert core["record"] == core_tier.record(result)
    assert (core["record"]["core"]["select"]["n"], core["record"]["marked"]["select"]["n"]) == (11541, 5575)
    assert core["evidence"]["canonical_sha256"] == core_tier.digest(result)
    assert core_tier.digest(result) == hashlib.sha256(canonical(result)).hexdigest()
    assert core_tier.wilson(.87, 1363) == wilson(.87, 1363)
    folder = published_copy(tmp_path)
    before = json.loads((folder / "policy.json").read_text(encoding="utf-8"))
    core_tier.register(folder, pd.Timestamp("2027-02-01T00:00:00+00:00").to_pydatetime())
    after = load_policy(folder / "policy.json")
    assert after["core"].pop("registered_at_utc") == "2027-02-01T00:00:00+00:00"
    before["core"].pop("registered_at_utc")
    assert after == before


@pytest.mark.parametrize("change", [
    lambda value: value["core"].update(minimum_probability=.79),
    lambda value: value["core"].update(marked_probability=.9),
    lambda value: value["core"].update(extra=1),
    lambda value: value["core"].update(registered_at_utc=REGISTERED),
    lambda value: value["core"]["stop_rule"].update(look_every=0),
    lambda value: value["core"]["stop_rule"].update(min_picks=30),
    lambda value: value["core"]["record"]["core"]["confirm"].update(hits=1300),
    lambda value: value["core"]["record"].pop("marked"),
    lambda value: value["core"]["evidence"].update(canonical_sha256="0" * 64),
    lambda value: value["rules"][0].update(threshold=.6),
    lambda value: value["rules"].pop(),
])
def test_core_tier_that_differs_from_its_evidence_is_refused(tmp_path, change):
    folder = published_copy(tmp_path)
    value = load_policy(folder / "policy.json")
    change(value)
    (folder / "policy.json").write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match="[Cc]ore tier"):
        load_policy(folder / "policy.json")


def test_core_evaluation_takes_the_main_pick_before_the_floor():
    rules = {("ES1", item["market"]): item for item in (rule("1x2", low=.67), rule("over_under_2.5", low=.55))}
    rows = [dict(league="ES1", event_id="1", market="1x2", probability="0.7529"),
            dict(league="ES1", event_id="1", market="over_under_2.5", probability="0.8266"),
            dict(league="ES1", event_id="2", market="over_under_2.5", probability="0.8266"),
            dict(league="ES1", event_id="3", market="double_chance", probability="0.9")]
    assert [(row["event_id"], row["market"]) for row in core_tier.main_picks(rows, rules, .75)] == [
        ("1", "1x2"), ("2", "over_under_2.5")]


def test_core_withdrawal_simulation(monkeypatch):
    monkeypatch.setattr(simulation, "RUNS", 200)
    stop = dict(look_every=200, upper_bound_below=.8)
    assert simulation.simulate_core(stop, .87, wilson) == [0.] * 5
    bad = simulation.simulate_core(stop, .7, wilson)
    assert bad == sorted(bad) and bad[-1] > .95
