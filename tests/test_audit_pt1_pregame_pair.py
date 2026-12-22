import pytest

from scripts.audit_pt1_pregame_pair import inspect, stamp


def sample():
    id_ = "401885358"
    tip = "2026-12-22T20:45Z"
    teams = [{"homeAway": side, "team": {"id": str(i)}} for i, side in enumerate(("home", "away"))]
    row = {"status": "pending", "recorded_at_utc": "2026-12-16T00:00Z", "fixture": {
        "event_id": "PT1_test", "league": "PT1", "verified_start_utc": tip,
        "independent_fixture": {"provider_event_id": id_, "start_utc": tip,
                                "provider_home_id": "0", "provider_away_id": "1"}}}
    event = {"id": id_, "date": tip, "competitors": teams,
             "status": {"type": {"state": "pre", "completed": False}}}
    source = {"header": {"id": id_, "league": {"slug": "por.1"}, "competitions": [event]}, "rosters": []}
    return row, source, teams


def test_empty_rosters_are_not_evidence_of_lineups():
    row, source, _ = sample()
    observed = stamp("2026-12-22T20:10Z")
    result = inspect(row, source, observed)
    assert not result["two_complete_xi"]
    assert result["starter_counts"] == {"home": 0, "away": 0}


def test_eleven_per_ordered_team_before_deadline():
    row, source, teams = sample()
    source["rosters"] = [
        dict(team, roster=[{"starter": True, "athlete": {"id": str(n + i * 20)}}
                           for n in range(11)]) for i, team in enumerate(teams)
    ]
    assert inspect(row, source, stamp("2026-12-22T20:15Z"))["t_minus_30_proven"]
    assert not inspect(row, source, stamp("2026-12-22T20:16Z"))["t_minus_30_proven"]
    with pytest.raises(ValueError, match="pre-match"):
        inspect(row, source, stamp("2026-12-22T20:45Z"))
    source["rosters"][1]["roster"] = source["rosters"][0]["roster"]
    with pytest.raises(ValueError, match="overlap"):
        inspect(row, source, stamp("2026-12-22T20:15Z"))
