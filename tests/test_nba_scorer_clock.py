from datetime import datetime, timedelta

import pytest

from scripts.audit_nba_scorer_clock import SCHEDULED_TIP, clock_bounds, longer_than

SCORER_TEXT = """FINAL BOX
October 24, 2026 Mortgage Matchup Center, Phoenix, AZ
OFFICIAL PLAY-BY-PLAY
Golden State Warriors at PHOENIX SUNS
12:00 Start of Period (7:13 PM)
End of Period (7:40 PM)
12:00 Start of Period (7:43 PM)
End of Period (8:14 PM)
12:00 Start of Period (8:30 PM)
End of Period (9:01 PM)
12:00 Start of Period (9:04 PM)
End of 4th QUARTER (131-122)
End of Period (9:32 PM)
1st OT
SUNS Starters:
Warriors Starters:
Time SUNS Score Lead Warriors
"""


def test_scorer_clock_uses_venue_local_wall_time_and_preserves_minute_uncertainty():
    tip, end, bounds = clock_bounds(SCORER_TEXT, datetime.fromisoformat(SCHEDULED_TIP))
    assert tip.isoformat() == "2026-10-25T02:13:00+00:00"
    assert end.isoformat() == "2026-10-25T04:32:00+00:00"
    assert bounds == (end - timedelta(minutes=1), end + timedelta(minutes=1))


@pytest.mark.parametrize(("before", "after"), [
    ("131-122", "130-122"), ("9:32 PM", "8:32 PM"),
    ("Warriors Starters:", "05:00 Jump Ball"),
    ("End of Period (9:32 PM)", ""), ("Phoenix, AZ", "Denver, CO"),
])
def test_scorer_rejects_unresolved_or_wrong_game(before, after):
    with pytest.raises(ValueError):
        clock_bounds(SCORER_TEXT.replace(before, after), datetime.fromisoformat(SCHEDULED_TIP))


def test_threshold_cannot_decide_inside_uncertain_interval():
    _, end, bounds = clock_bounds(SCORER_TEXT, datetime.fromisoformat(SCHEDULED_TIP))
    limit = timedelta(hours=30)
    assert longer_than(limit, end + limit, bounds) == (None, 1799, 1801)
    assert longer_than(limit, end + limit + timedelta(minutes=2), bounds) == (True, 1801, 1803)
    assert longer_than(limit, end + limit - timedelta(minutes=1), bounds) == (False, 1798, 1800)
