import pandas as pd

from bbtahmin.football.fixture_confirmation import recover_recent_history

NOW = "2026-12-25T19:47:00Z"
FIXTURE = dict(event_id="old", league="EN1", season="2026-27", date="2026-12-19",
               home="chelsea fc", away="aston villa fc", status="unverified")
FINAL = dict(provider_event_id="123", league="EN1", season_year=2026,
             start_utc="2026-12-21T20:00:00Z", captured_at=NOW, home_name="Chelsea",
             away_name="Aston Villa", provider_home_id="1", provider_away_id="2",
             source_url="https://www.espn.com/soccer/game/_/gameId/123",
             status="final", home_score=0, away_score=2)
ALIASES = {"chelsea fc": "Chelsea", "aston villa fc": "Aston Villa"}


def fetch(request):
    return request[0], [FINAL] if request[2] == "20261221" else [], None


def test_delayed_final_outside_normal_lookback():
    frame = pd.DataFrame([FIXTURE, dict(FIXTURE, event_id="ancient", date="2026-12-10"),
                          dict(FIXTURE, event_id="done", status="final")])
    rows, errors = recover_recent_history(frame, NOW, 2, ALIASES, fetch, [])
    assert not errors and len(rows) == 1
    assert rows[0]["event_id"] == "old" and rows[0]["status"] == "date_conflict"
    assert rows[0]["observation"]["away_score"] == 2
    assert recover_recent_history(frame, NOW, 7, ALIASES, fetch, []) == ([], [])


def test_partial_history_keeps_row_unresolved():
    def broken(request):
        if request[2] == "20261217":
            return request[0], [], {"reason": "temporary failure"}
        return fetch(request)
    rows, errors = recover_recent_history(pd.DataFrame([FIXTURE]), NOW, 2, ALIASES, broken, [])
    assert rows == [] and errors[0]["event_id"] == "old"


def test_provider_already_bound_is_not_reused():
    primary = [dict(event_id="new", status="confirmed", observation=FINAL)]
    rows, errors = recover_recent_history(pd.DataFrame([FIXTURE]), NOW, 2, ALIASES, fetch, primary)
    assert not rows and errors[0]["reason"] == "Ambiguous historical provider identity"


def test_conflicting_historical_pages_not_accepted():
    def conflicting(request):
        return request[0], [dict(FINAL, away_score=1)] if request[2] == "20261220" else fetch(request)[1], None
    rows, errors = recover_recent_history(pd.DataFrame([FIXTURE]), NOW, 2, ALIASES, conflicting, [])
    assert not rows and "Conflicting" in errors[0]["reason"]
