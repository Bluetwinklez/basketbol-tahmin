from datetime import date, datetime

from scripts.audit_list_coverage import CHECKED_LEAGUES, audit, past_misses, text

NOW = datetime.fromisoformat("2026-12-25T14:00:00+00:00")


def row(event_id, day, league="EN1", status="scheduled"):
    return dict(event_id=event_id, league=league, date=day, status=status,
                home=f"home {event_id}", away=f"away {event_id}")


def check(event_id, status, start=None):
    result = dict(event_id=event_id, status=status)
    if start:
        result["observation"] = dict(start_utc=start)
    return result


def test_every_missing_forecast_gets_a_named_reason():
    rows = [row("a", "2026-12-26"), row("b", "2026-12-27"), row("c", "2027-01-03"),
            row("d", "2027-01-01"), row("e", "2026-12-30"), row("f", "2026-12-28", "BR1"),
            row("g", "2026-12-26", status="final")]
    report = dict(skipped=[dict(event_id=i, reason="gate " + i) for i in "bcde"])
    checks = dict(reviews=[check("b", "unconfirmed"),
                           check("d", "confirmed", "2027-01-01T15:00:00+00:00"),
                           check("e", "confirmed", "2026-12-30T20:00:00+00:00")])
    result = {r["home"][-1]: r["reason"] for r in audit(rows, [rows[0]], report, checks, NOW)}
    assert set(result) == set("abcdef")  # A final is not upcoming.
    assert result["a"] is None
    assert result["b"].startswith("publisher match unconfirmed")
    assert result["c"].startswith("not checked yet")
    assert result["d"].startswith("kickoff is beyond")
    assert result["e"] == "gate e"
    assert result["f"] == "no independent source for this league"


def test_moved_fixture_counts_as_forecast_and_past_misses_are_counted():
    played, missed = row("a", "2026-11-08", status="final"), row("b", "2026-11-08", status="final")
    frozen = [dict(played, event_id="old", date="2026-11-06")]
    assert past_misses([played, missed], frozen, date(2026, 10, 23), NOW) == {"EN1": (2, 1)}


def test_text_lists_counts_per_day():
    result = dict(checked_at_utc="x", past={"EN1": (2, 1)}, upcoming=[
        dict(date="2026-12-26", league="EN1", reason=None),
        dict(date="2026-12-26", league="EN1", reason="why")])
    assert "2026-12-26: 1 / 1\n  EN1 1: why" in text(result)


def test_checked_leagues_match_the_confirmation_source():
    from bbtahmin.football.fixture_confirmation import CODES

    assert CHECKED_LEAGUES == set(CODES)
