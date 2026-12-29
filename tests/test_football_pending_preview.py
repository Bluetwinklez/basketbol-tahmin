import copy

import pytest

from bbtahmin.football.daily import digest
from bbtahmin.football_pending_preview import preview


def data():
    start = "2026-12-22T18:00:00Z"
    freeze = "2026-12-21T12:00:00Z"
    source = dict(league="TR1", event_id="one", home="h", away="a", season_year=2026,
                  provider_event_id="123", provider_home_id="1", provider_away_id="2",
                  start_utc=start, captured_at="2026-12-21T09:00:00Z",
                  source_url="https://www.espn.com/soccer/game/_/gameId/123", status="scheduled")
    fixture = dict(league="TR1", event_id="one", home="h", away="a", verified_start_utc=start,
                   independent_fixture=source)
    record = dict(spec="football-prospective-v1", fixture=fixture, recorded_at_utc=freeze,
                  prediction=dict(probabilities=dict(home=.6, draw=.2, away=.2)))
    record["payload_sha256"] = digest(record)
    row = dict(fixture=copy.deepcopy(fixture), recorded_at_utc=freeze, status="pending", result=None)
    report = dict(spec="football-daily-v1", checked_at_utc="2026-12-23T00:00:00Z", forecasts=[row])
    fact = dict(source, status="final", captured_at="2026-12-22T20:00:00Z", home_score=2, away_score=0)
    return [record], report, {"fixtures": {"TR1:123": [fact]}}


def test_preview_is_separate_and_does_not_mutate():
    args = data()
    original = copy.deepcopy(args)
    result = preview(*args)
    assert result["published_cohort"]["n"] == 0
    assert result["additions"]["correct"] == 1
    assert result["combined"]["n"] == 1
    assert result["combined"]["brier"] == pytest.approx(.24)
    assert result["rows"][0]["forecast_sha256"] == args[0][0]["payload_sha256"]
    assert args == original


@pytest.mark.parametrize("change", ["future", "early", "score", "teams", "provider_team",
                                    "disputed", "source_url", "wrong_start", "alias", "review",
                                    "result", "no_kickoff", "late_freeze", "late_source", "duplicate"])
def test_preview_rejects_unproved_pending_rows(change):
    records, report, evidence = data()
    row = report["forecasts"][0]
    fact = evidence["fixtures"]["TR1:123"][0]
    if change == "future":
        fact["captured_at"] = "2026-12-24T00:00:00Z"
    elif change == "early":
        fact["captured_at"] = "2026-12-22T17:00:00Z"
    elif change == "score":
        fact["home_score"] = True
    elif change == "teams":
        fact["home"], fact["away"] = fact["away"], fact["home"]
    elif change == "provider_team":
        fact["provider_home_id"] = "99"
    elif change == "disputed":
        evidence["fixtures"]["TR1:123"].append(dict(fact, home_score=3))
    elif change == "source_url":
        fact["source_url"] = "https://example.invalid/123"
    elif change == "wrong_start":
        fact["start_utc"] = "2026-12-22T17:00:00Z"
    elif change == "alias":
        evidence["fixtures"]["TR1:123"].append(dict(fact, event_id="another"))
    elif change == "review":
        row["fixture_review"] = {"reason": "held"}
    elif change == "result":
        row["result"] = {"actual_home": 0, "actual_away": 0}
    elif change == "no_kickoff":
        row["fixture"].pop("verified_start_utc")
    elif change == "late_freeze":
        row["recorded_at_utc"] = "2026-12-22T18:00:00Z"
    elif change == "late_source":
        row["fixture"]["independent_fixture"]["captured_at"] = "2026-12-21T13:00:00Z"
    elif change == "duplicate":
        second = copy.deepcopy(records[0])
        second["fixture"]["event_id"] = "duplicate"
        second.pop("payload_sha256")
        second["payload_sha256"] = digest(second)
        records.append(second)
    record = records[0]
    record["fixture"] = copy.deepcopy(row["fixture"])
    record["recorded_at_utc"] = row["recorded_at_utc"]
    record.pop("payload_sha256")
    record["payload_sha256"] = digest(record)
    assert preview(records, report, evidence)["additions"]["n"] == 0


def test_published_result_never_replaced():
    records, report, evidence = data()
    row = report["forecasts"][0]
    row.update(status="publisher_final", result=dict(actual_home=2, actual_away=0))
    result = preview(records, report, evidence)
    assert result["published_cohort"] == result["combined"]
    assert result["additions"]["n"] == 0
