import pytest

from scripts.audit_nba_report_submission import audit, parse

HEADER = "Injury Report: 12/24/26 05:45 AM\n"
NOW = "2026-12-24T10:50:00Z"
DAY = "2026-12-25"


def fixture(away, home, event):
    return dict(event_id=event, league="NBA", away=away, home=home, status="scheduled",
                start_utc="2026-12-25T17:00:00Z", captured_at="2026-12-24T07:20:00Z",
                source_url="https://example.test/fixture")


def test_missing_is_not_healthy_and_does_not_inherit_team():
    text = HEADER + """12/25/2026 12:00(ET) SAS@NYK SanAntonioSpurs NOTYETSUBMITTED
NewYorkKnicks NOINJURIESREPORTED
MIA@BOS
Player,Unknown Out
BostonCeltics Doe,John Questionable
"""
    result = audit(text, [fixture("SAS", "NYK", "1"), fixture("MIA", "BOS", "2")], DAY, NOW, "hash")
    assert result["team_states"] == {"not_submitted": 1, "no_injuries_reported": 1,
                                     "missing_team": 1, "players_listed": 1}
    assert result["both_submitted"] == 0
    assert not result["model_changed"]


def test_explicit_listed_and_no_injuries_reported_are_distinct():
    text = HEADER + """12/25/2026 12:00(ET) SAS@NYK SanAntonioSpurs Doe,John Out
Page1of2
""" + HEADER + """Smith,Jane Available
NewYorkKnicks NO INJURIES REPORTED
"""
    result = audit(text, [fixture("SAS", "NYK", "1")], DAY, NOW, "hash")
    assert result["both_submitted"] == 1
    assert result["rows"][0]["submission"] == {"away": "players_listed", "home": "no_injuries_reported"}


def test_conflict_and_future_report_fail_closed():
    text = HEADER + """12/25/2026 12:00(ET) SAS@NYK SanAntonioSpurs NOTYETSUBMITTED
Doe,John Out
"""
    with pytest.raises(ValueError, match="Conflicting"):
        parse(text)
    with pytest.raises(ValueError, match="after the audit clock"):
        audit(HEADER, [fixture("SAS", "NYK", "1")], DAY, "2026-12-24T10:44:59Z", "hash")
    with pytest.raises(ValueError, match="not a verified future"):
        audit(HEADER, [fixture("SAS", "NYK", "1")], DAY, "2026-12-25T17:00:00Z", "hash")


def test_new_date_and_team_mismatch():
    text = HEADER + """12/25/2026 SAS@NYK SanAntonioSpurs NOTYETSUBMITTED
12/26/2026 MiamiHeat NOINJURIESREPORTED
"""
    _, states = parse(text)
    assert len(states) == 1
    with pytest.raises(ValueError, match="not in its matchup"):
        parse(HEADER + "12/25/2026 SAS@NYK MiamiHeat NOTYETSUBMITTED")


def test_unrecognized_team_prefix_is_not_a_player_row():
    text = HEADER + """12/25/2026 SAS@NYK SanAntonioSpurs NOTYETSUBMITTED
UnknownTeam Doe,John Out
Continued,Player Out
"""
    _, states = parse(text)
    assert list(states.values()) == ["not_submitted"]
