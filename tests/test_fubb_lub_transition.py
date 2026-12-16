"""Synthetic checks for cross-snapshot FUBB validation."""

from datetime import datetime, timezone

import pytest

from scripts.audit_fubb_lub_source import COMPETITION, PHASE
from scripts.audit_fubb_lub_transition import compare

BEFORE = datetime(2026, 12, 15, tzinfo=timezone.utc)
AFTER = datetime(2026, 12, 17, tzinfo=timezone.utc)


def snapshot(mode, *, mid=42, scores=(87, 89), reversed_order=False, confirm=True):
    clock = "2026-12-16T22:15:00"
    local = "2026-12-16T19:15:00"
    ids = (2, 1) if reversed_order else (1, 2)
    final = mode == "COMPLETE"
    winner = int(scores[1] > scores[0])
    row = {
        "matchId": mid, "matchStatus": mode, "matchTimeUTC": clock,
        "matchTime": local, "matchDateUTC": clock[:10], "fulltimePlayed": int(final),
        "competitors": [
            {"competitorId": tid, "scoreString": str(scores[i]) if final else "",
             "resultPlacing": int(i == winner) if final else 0}
            for i, tid in enumerate(ids)
        ],
    }
    if final:
        row["live"] = {
            "status": "complete", "periodStatus": "confirmed" if confirm else "provisional",
            "clock": "00:00:00", "clockRunning": False, "scores": dict(zip(("1", "2"), scores)),
        }
    rows = [row] if mode else []
    teams = range(1, 13)
    feed = {"phases": [{"name": PHASE, "teams": [{"competitorId": i} for i in teams],
                       "matches": rows, "days": [{"day": local[:10], "matches": rows}]}]}
    table = {"standings_total": [
        {"competitionId": COMPETITION, "phaseName": PHASE, "competitorId": i,
         "played": int(final and i in ids),
         "won": int(final and i == ids[winner]), "lost": int(final and i == ids[1 - winner]),
         "scoredFor": scores[ids.index(i)] if final and i in ids else 0,
         "scoredAgainst": scores[1 - ids.index(i)] if final and i in ids else 0}
        for i in teams
    ]}
    return feed, table


def check(old, new, before=BEFORE, after=AFTER):
    return compare(old[0], new[0], old[1], new[1], before, after)


def test_new_final_is_reported_once():
    settlement = check(snapshot("SCHEDULED"), snapshot("COMPLETE"))
    assert settlement["new_finals"] == [
        {"match_id": 42, "kickoff_utc": "2026-12-16T22:15:00+00:00", "score": [87, 89]}
    ]
    assert check(snapshot("COMPLETE"), snapshot("COMPLETE"), AFTER,
                 datetime(2026, 12, 18, tzinfo=timezone.utc))["new_finals"] == []


def test_new_future_fixture():
    accepted = check(snapshot(None), snapshot("SCHEDULED"), BEFORE,
                     datetime(2026, 12, 16, tzinfo=timezone.utc))
    assert accepted["new_scheduled"] == [42]


@pytest.mark.parametrize(("mode", "kwargs", "reason"), [
    (None, {}, "previous match disappeared"),
    ("COMPLETE", {"reversed_order": True}, "fixture identity"),
    ("COMPLETE", {"confirm": False}, "lacks confirmed"),
    ("IN_PROGRESS", {}, "unsupported match status"),
])
def test_bad_transitions_refused(mode, kwargs, reason):
    with pytest.raises(ValueError, match=reason):
        check(snapshot("SCHEDULED"), snapshot(mode, **kwargs))


def test_final_rewrite_even_when_standings_agree():
    with pytest.raises(ValueError, match="previous final score changed"):
        check(snapshot("COMPLETE"), snapshot("COMPLETE", scores=(90, 89)), AFTER,
              datetime(2026, 12, 18, tzinfo=timezone.utc))


def test_untracked_historical_final_needs_review():
    with pytest.raises(ValueError, match="untracked final"):
        check(snapshot(None), snapshot("COMPLETE"))


def test_capture_order():
    with pytest.raises(ValueError, match="captures are out of order"):
        check(snapshot(None), snapshot(None), AFTER, BEFORE)
