from copy import deepcopy

import pytest

from bbtahmin.quality import timestamp
from scripts.audit_nba_pretip_refresh import compare, verified_schedule

DAY = "2026-12-25"
TIP = "2026-12-25T17:00:00Z"
CLOCKS = ("2026-12-25T10:45:00Z", "2026-12-25T10:46:00Z",
          "2026-12-25T16:45:00Z", "2026-12-25T16:46:00Z", "2026-12-25T16:47:00Z")
FIXTURE = {"event_id": "1", "league": "NBA", "home": "NYK", "away": "SAS",
           "home_name": "New York Knicks", "away_name": "San Antonio Spurs",
           "start_utc": TIP, "captured_at": "2026-12-25T10:00:00Z", "status": "scheduled"}
EVENT = {"id": "1", "date": TIP, "competitions": [{"id": "1", "date": TIP,
         "status": {"type": {"state": "pre", "name": "STATUS_SCHEDULED", "completed": False}},
         "competitors": [{"homeAway": "home", "team": {"displayName": "New York Knicks"}},
                         {"homeAway": "away", "team": {"displayName": "San Antonio Spurs"}}]}]}


def schedule(event=EVENT):
    return verified_schedule([FIXTURE], {"events": [event]}, DAY, timestamp(CLOCKS[-1]))


def test_exact_ordered_pregame_schedule():
    assert schedule()[0]["home"] == "NYK"
    for mutation in ("date", "state", "team"):
        event = deepcopy(EVENT)
        c = event["competitions"][0]
        if mutation == "date":
            c["date"] = "2026-12-25T18:00:00Z"
        elif mutation == "state":
            c["status"]["type"]["state"] = "in"
        else:
            c["competitors"][0]["team"]["displayName"] = "San Antonio Spurs"
        with pytest.raises(ValueError):
            schedule(event)
    with pytest.raises(ValueError):
        verified_schedule([FIXTURE], {"events": [EVENT, EVENT]}, DAY, timestamp(CLOCKS[-1]))


def test_late_capture_rejected():
    with pytest.raises(ValueError):
        verified_schedule([FIXTURE], {"events": [EVENT]}, DAY, timestamp(TIP))
    with pytest.raises(ValueError):
        compare({}, {}, schedule(), *CLOCKS[:-1], TIP)


def test_changes_and_missing_stay_unknown():
    k = ("SAS@NYK", "NYK", "One,Test")
    lost = ("SAS@NYK", "SAS", "Two,Test")
    result = compare({k: "Questionable", lost: "Out"}, {k: "Available"}, schedule(), *CLOCKS)
    assert result["summary"]["earlier"]["teams_with_player_rows"] == 2
    assert result["summary"]["later"]["teams_with_player_rows"] == 1
    assert next(r for r in result["changes"] if r["player"] == "Two,Test")["later"] is None
    assert not result["model_changed"] and result["scored"] == 0


def test_unrelated_row_rejected():
    with pytest.raises(ValueError):
        compare({}, {("SAS@NYK", "LAL", "One,Test"): "Out"}, schedule(), *CLOCKS)
