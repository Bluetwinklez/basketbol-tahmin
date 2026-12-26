"""Fixtures here are synthetic. API reads are exercised over the loopback server."""

import json
from pathlib import Path

import pytest

from bbtahmin.football.daily import digest
from bbtahmin.forecast_exchange import verify_delivery
from bbtahmin.match_detail import COVERAGE
from bbtahmin.prospective import canonical
from bbtahmin.shadow import forecast_path, save_new
from test_app import local_app, request  # noqa: F401


MATCH = "sport=football&league=FR1&event_id=fixture-1"
DETAIL = "/api/performance/match?" + MATCH
PREDICTIONS = "/api/performance/match/predictions.jsonl?" + MATCH
FINAL = "/api/performance/match/final.jsonl?" + MATCH
SOURCE = "https://www.espn.com/soccer/game/_/gameId/1234"
KICKOFF = "2025-12-04T19:45:00Z"
FREEZE = "2025-12-03T06:45:00Z"


def write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(payload) + b"\n")
    return path


def fixture(**changes):
    return dict(dict(league="FR1", season="2025-26", event_id="fixture-1", provider_event_id="1234",
                     home="toulouse fc", away="paris saint-germain fc", home_name="Toulouse",
                     away_name="Paris Saint-Germain", start_utc=KICKOFF, source_url=SOURCE), **changes)


def make_production(root, recorded=FREEZE, filename="first.json", **changes):
    data = fixture(verified_start_utc=KICKOFF, date="2025-12-04", **changes)
    payload = dict(spec="football-prospective-v1", fixture=data, recorded_at_utc=recorded,
                   prediction=dict(model="football-opponent-v1", probabilities=dict(home=.3, draw=.25, away=.45),
                                   training_cutoff_exclusive="2025-12-03"))
    return write(root / "data/football_ledger/forecasts" / filename, dict(payload, payload_sha256=digest(payload)))


def make_pair(root, *, candidate_changes=None, fixture_changes=None, with_final=False, version="fixed-v1"):
    data = fixture(**(fixture_changes or {}))
    protocol = dict(spec="paired-forward-policy-v4", policy=dict(utc_lead_days=1, version=version))
    from bbtahmin.shadow import checksum
    experiment = checksum(protocol)
    folder = root / "data/ligue1_davidson_shadow/experiments" / experiment
    save_new(folder / "protocol.json", protocol)
    write(folder.parents[1] / "latest.json", dict(experiment_id=experiment))
    shared = dict(league="FR1", home=data["home"], away=data["away"], class_labels=["home", "draw", "away"],
                  training_cutoff_utc_exclusive="2025-12-03T00:00:00Z", information_cutoff_utc=FREEZE, eligible=False)
    reference = dict(shared, model="football-opponent-v1", probabilities=[.3, .25, .45],
                     expected_home=1.2, expected_away=1.5)
    candidate = dict(shared, model="davidson-elo-v1", probabilities=[.2, .26, .54], score_forecast=False)
    candidate.update(information_cutoff_utc="2025-12-03T09:45:00+03:00")
    candidate.update(candidate_changes or {})
    path = forecast_path(folder, data)
    save_new(path, dict(spec="paired-forward-forecast-v1", experiment_id=experiment, recorded_at_utc=FREEZE,
                        fixture=data, predictions=dict(reference=reference, candidate=candidate)))
    if with_final:
        final = dict(data, status="final", start_utc="2025-12-04T22:45:00+03:00",
                     captured_at="2025-12-04T22:00:00Z", home_score=1, away_score=1)
        write(root / "data/football_fixture_checks/settlement_finals.json",
              dict(spec="football-settlement-evidence-v1", fixtures={"FR1:1234": [final]}))
    return path


def get(server, path):
    status, headers, body = request(server, path)
    return status, json.loads(body)


def test_empty_list_absent_pair_match_and_scorecard_are_independent(local_app):
    server, _ = local_app
    status, body = get(server, "/api/performance/matches?sport=football")
    assert status == 200 and body["matches"] == [] and body["shadow_published"] is False
    assert get(server, DETAIL)[1]["code"] == "match_not_found"
    root = Path.cwd()
    make_production(root, recorded="2025-12-03T07:45:00Z", filename="aaa-later.json")
    make_production(root)
    write(root / "docs/kanit/live_scorecard/scorecard.json", dict(spec="live-scorecard-v1", sports={}))
    assert get(server, "/api/performance")[0] == 200
    detail = get(server, DETAIL)[1]
    assert detail["production"]["recorded_at_utc"] == "2025-12-03T06:45:00+00:00"
    assert detail["production"]["hash_verified"] is True
    assert detail["pair_state"] == "ledger_not_published"
    write(root / "data/ligue1_davidson_shadow/latest.json", dict(new_pairs=0))
    assert get(server, DETAIL)[1]["pair_state"] == "pair_missing"
    assert get(server, PREDICTIONS)[1]["code"] == "pair_missing"
    filtered = get(server, "/api/performance/matches?sport=football&league=FR1&status=pending&q=1234")[1]
    assert len(filtered["matches"]) == 1 and "probabilities" not in filtered["matches"][0]


def test_verified_pair_exports_exact_raw_probabilities_without_writing_ledger(local_app):
    server, _ = local_app
    source = make_pair(Path.cwd())
    before = {p: p.read_bytes() for p in Path("data").rglob("*.json")}
    detail = get(server, DETAIL)[1]
    assert detail["pair_state"] == "verified" and detail["final"]["status"] == "pending"
    assert detail["pair"]["models"][1]["expected_home"] is None
    status, headers, data = request(server, PREDICTIONS)
    assert status == 200 and "attachment" in headers["Content-Disposition"]
    assert request(server, PREDICTIONS)[2] == data
    assert get(server, FINAL)[1]["code"] == "verified_final_missing"
    rows = [json.loads(line) for line in data.splitlines()]
    assert [row["variant"] for row in rows] == ["reference", "candidate"]
    assert "expected_home" not in rows[1] and rows[1]["probabilities"] == [.2, .26, .54]
    audit = verify_delivery(rows)
    assert audit["panels"][0]["pending_finals"] == 1
    assert source in {Path.cwd() / p for p in before}
    assert {p: p.read_bytes() for p in Path("data").rglob("*.json")} == before


def test_verified_final_is_a_separate_exchange_resource(local_app):
    server, _ = local_app
    make_pair(Path.cwd(), with_final=True)
    detail = get(server, DETAIL)[1]
    assert detail["final"]["score"] == [1, 1] and detail["final_exportable"]
    predictions = [json.loads(line) for line in request(server, PREDICTIONS)[2].splitlines()]
    final = json.loads(request(server, FINAL)[2])
    assert final["first_final_observed_utc"] == "2025-12-04T22:00:00+00:00"
    assert verify_delivery(predictions, [final], require_finals=True)["matched_finals"] == 1


@pytest.mark.parametrize("with_production", [False, True])
def test_final_is_blocked_by_another_provider_claiming_the_same_match(local_app, with_production):
    server, _ = local_app
    root = Path.cwd()
    if with_production:
        make_production(root)
    make_pair(root, with_final=True)
    path = root / "data/football_fixture_checks/settlement_finals.json"
    evidence = json.loads(path.read_bytes())
    original, = evidence["fixtures"]["FR1:1234"]
    other = dict(original, provider_event_id="5678", source_url=SOURCE.replace("1234", "5678"))
    evidence["fixtures"]["FR1:5678"] = [dict(other, event_id="unrelated-match")]
    write(path, evidence)
    assert get(server, DETAIL)[1]["final"]["status"] == "verified_final"

    evidence["fixtures"]["FR1:5678"] = [other]
    write(path, evidence)
    status, detail = get(server, DETAIL)
    assert status == 200 and detail["final"] == {"status": "final_conflict"}
    assert detail["pair_state"] == "verified" and not detail["final_exportable"]
    assert request(server, PREDICTIONS)[0] == 200
    status, error = get(server, FINAL)
    assert status == 404 and error["code"] == "verified_final_missing"


@pytest.mark.parametrize(("change", "code"), [
    ({"information_cutoff_utc": "2025-12-03T06:46:00Z"}, "pair_mismatch"),
    ({"provider_event_id": "other"}, "pair_mismatch"),
    ({"away": "another club"}, "pair_mismatch"),
])
def test_pair_mismatches_keep_the_single_forecast_but_block_export(local_app, change, code):
    server, _ = local_app
    root = Path.cwd()
    make_production(root)
    make_pair(root, candidate_changes=change)
    status, body = get(server, DETAIL)
    assert status == 200 and body["pair"] is None and body["pair_state"] == code
    assert body["production"]["hash_verified"]
    assert get(server, PREDICTIONS)[1]["code"] == code


def test_corruption_unsafe_source_and_path_queries_are_distinct(local_app):
    server, _ = local_app
    root = Path.cwd()
    path = make_production(root, source_url="javascript:alert(1)")
    assert get(server, DETAIL)[1]["source_url"] is None
    make_pair(root, fixture_changes={"source_url": "https://evil.example@misleading.example"})
    assert get(server, PREDICTIONS)[1]["code"] == "pair_mismatch"
    original = json.loads(path.read_bytes())
    original["payload_sha256"] = "x"
    write(path, original)
    status, body = get(server, DETAIL)
    assert status == 409 and body["code"] == "record_corrupt"
    assert str(root) not in json.dumps(body)
    assert get(server, DETAIL + "&path=../../secrets")[1]["code"] == "invalid_query"
    assert get(server, DETAIL + "&event_id=alternate")[1]["code"] == "invalid_query"


def test_legacy_pair_with_the_same_native_model_id_is_not_corruption(local_app):
    server, _ = local_app
    make_production(Path.cwd())
    make_pair(Path.cwd(), candidate_changes={"model": "football-opponent-v1"})
    assert get(server, DETAIL)[1]["pair_state"] == "pair_model_same"
    assert get(server, PREDICTIONS)[1]["code"] == "pair_model_same"


def test_multiple_experiments_require_a_selection_and_legacy_coverage_is_optional(local_app):
    server, _ = local_app
    root = Path.cwd()
    first = make_pair(root)
    make_pair(root, version="second-v1")
    assert get(server, DETAIL)[1]["pair_state"] == "choose_experiment"
    assert get(server, DETAIL + "&experiment=" + first.parent.parent.name)[1]["pair_state"] == "verified"
    write(root / COVERAGE, dict(spec="older-spec", fixtures=[]))
    assert get(server, "/api/performance/matches?sport=football")[1]["coverage"] is None
    write(root / COVERAGE, dict(spec="ligue1-coverage-v1", as_of_utc=FREEZE, source_checked_at_utc=None,
                               window_start_utc="2025-12-04T00:00:00Z", window_end_utc="2025-12-05T00:00:00Z",
                               experiment_id=None, run_state="published", source_state="partial", counts_by_status={},
                               fixtures=[
                                   dict(fixture_key="diagnostic-1", league="FR1", event_id="fixture-1",
                                        provider_event_id="1234", status="confirmation_missing", reason_detail="Fixture source unavailable.",
                                        published_skip_reasons=["Less than 10 prior matches.", None, "", 5],
                                        window_membership="inside", kickoff_utc=KICKOFF),
                                   dict(fixture_key="diagnostic-2", league="FR1", window_membership="unknown", status="new_status"),
                               ]))
    coverage = get(server, "/api/performance/matches?sport=football")[1]["coverage"]
    assert coverage["inside"] == coverage["unknown"] == 1 and sum(coverage["counts_by_status"].values()) == 2
    assert coverage["fixtures"][0]["published_skip_reasons"] == ["Less than 10 prior matches."]
    assert "published_skip_reasons" not in coverage["fixtures"][1]
    assert get(server, DETAIL)[1]["coverage"] == coverage["fixtures"][0]
