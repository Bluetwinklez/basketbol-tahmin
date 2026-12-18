from datetime import timedelta

import pytest

from bbtahmin.live_scorecard import Game, timestamp
from scripts.audit_football_freeze_lead import lead_bucket, summarize


def test_lead_boundaries():
    assert lead_bucket(86399) == "under_24h"
    assert lead_bucket(86400) == "24_to_72h"
    assert lead_bucket(259199) == "24_to_72h"
    assert lead_bucket(259200) == "72h_or_more"
    with pytest.raises(ValueError, match="precede kickoff"):
        lead_bucket(0)


@pytest.mark.parametrize(("known_hours_before", "league", "away", "included"), [
    (2, "EN2", "common", True),
    (1, "EN2", "common", False),
    (0, "EN2", "common", False),
    (100, "EN2", "common", False),
    (96, "EN2", "common", True),
    (2, "EN1", "common", False),
    (2, "EN2", "unrelated", False),
])
def test_exact_club_league_and_time(known_hours_before, league, away, included):
    kickoff = timestamp("2026-12-18T17:00:00Z")
    freeze = kickoff - timedelta(hours=96)
    games = [
        Game("EN2", "target", freeze, None, 0, (.5, .25, .25), None),
        Game(league, "older", freeze - timedelta(days=5),
             kickoff - timedelta(hours=known_hours_before), 1, (.5, .25, .25), None),
    ]
    fixtures = {
        ("EN2", "target"): dict(verified_start_utc=kickoff.isoformat(), home="common", away="visitor"),
        (league, "older"): dict(verified_start_utc=(freeze - timedelta(days=1)).isoformat(),
                                home="other", away=away),
    }
    report = summarize(games, fixtures)
    assert report["total"]["all"]["n"] == 2
    assert report["total"]["with_newer_team_final"]["n"] == int(included)
    assert report["total"]["by_lead"]["72h_or_more"]["n"] == 2
    assert report["total"]["by_lead"]["under_24h"]["accuracy"] is None
