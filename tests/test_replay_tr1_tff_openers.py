from copy import deepcopy

import pytest

from bbtahmin.football.daily import digest
from scripts.replay_tr1_tff_openers import CASES, check


def sample():
    _, event, espn_id, home, away, _, _ = CASES[0]
    date = "2026-12-18T17:00Z"
    f = dict(league="TR1", event_id=event, home=home, away=away, verified_start_utc=date,
             independent_fixture=dict(provider_event_id=espn_id, provider_home_id="1", provider_away_id="2"))
    raw = dict(fixture=f, recorded_at_utc="2026-12-13T19:42:50Z",
               prediction=dict(probabilities=dict(home=.29, draw=.24, away=.47)))
    pending = dict(deepcopy(raw), status="pending")
    frozen = dict(raw, payload_sha256=digest(raw))
    c = dict(id=espn_id, date=date, status=dict(type=dict(name="STATUS_FULL_TIME", completed=True)),
             competitors=[dict(id="2", homeAway="away", score="0"),
                          dict(id="1", homeAway="home", score="0")])
    return frozen, pending, dict(header=dict(competitions=[c]))


def test_verified_scoreless_draw_is_not_a_placeholder_or_a_hit():
    out = check(CASES[0], *sample())
    assert out["actual"] == "draw" and out["pick"] == "away" and not out["correct"]
    assert out["brier"] == pytest.approx(.8826)


@pytest.mark.parametrize("change", [
    {"date": "2026-12-18T18:00Z"}, {"id": "wrong"},
    {"status": {"type": {"name": "STATUS_SCHEDULED", "completed": False}}},
    {"competitors": [dict(id="2", homeAway="home", score="0"),
                     dict(id="1", homeAway="away", score="0")]},
    {"competitors": [dict(id="1", homeAway="home", score="1"),
                     dict(id="2", homeAway="away", score="0")]},
])
def test_source_mismatch_fails_closed(change):
    frozen, pending, espn = sample()
    espn["header"]["competitions"][0].update(change)
    with pytest.raises(ValueError, match="independent final"):
        check(CASES[0], frozen, pending, espn)


def test_frozen_hash_and_pending_status_are_not_optional():
    frozen, pending, espn = sample()
    with pytest.raises(ValueError, match="frozen fixture"):
        check(CASES[0], dict(frozen, payload_sha256="changed"), pending, espn)
    with pytest.raises(ValueError, match="frozen fixture"):
        check(CASES[0], frozen, dict(pending, status="publisher_final"), espn)
