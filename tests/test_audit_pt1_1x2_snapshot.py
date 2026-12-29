from datetime import datetime

import pytest

from scripts.audit_pt1_1x2_snapshot import FIXTURES, inspect, price_probabilities

DEF = {"st": 1, "n": "Maç Sonucu", "o": {"1": "1", "2": "0", "3": "2"}}
TIP = "2026-12-22T18:45:00+00:00"
FREEZE = "2026-12-16T02:31:30+00:00"


def inputs():
    lid, sid, h, a, hid, aid = FIXTURES["401885363"]
    e = dict(i=sid, sid=1, ci=566, s=0, hn=h, an=a+" ", phi=hid, pai=aid,
             d=int(datetime.fromisoformat(TIP).timestamp()), m=[dict(t=1, st=1, s=1, o=[
                dict(n=n, no=i, odd=odd, wodd=30) for i, (n, odd) in enumerate(
                    (("1", 2), ("0", 4), ("2", 4)), 1) ])])
    f = dict(event_id=lid, league="PT1", verified_start_utc=TIP,
             independent_fixture=dict(provider_event_id="401885363"))
    r = dict(fixture=f, status="pending", recorded_at_utc=FREEZE,
             prediction=dict(probabilities=dict(home=.5, draw=.25, away=.25)))
    return r, e


def test_standard_outcomes_normalize_and_do_not_use_alternative_field():
    _, e = inputs()
    assert price_probabilities(e, DEF) == dict(home=.5, draw=.25, away=.25)


def test_valid_frozen_pair_is_research_only():
    r, e = inputs()
    x = inspect(r, [e], DEF, datetime.fromisoformat("2026-12-22T13:48:54+00:00"))
    assert x["lead_seconds"] == 17766
    assert x["reference_probabilities"] == x["research_probabilities"]


@pytest.mark.parametrize("changes", [
    {"phi": 9999}, {"ci": 567}, {"d": 0}, {"s": 1}, {"hn": "Wrong club"},
])
def test_identity_time_and_pregame_checks_fail_closed(changes):
    r, e = inputs()
    with pytest.raises(ValueError):
        inspect(r, [{**e, **changes}], DEF, datetime.fromisoformat("2026-12-22T13:48:54+00:00"))


@pytest.mark.parametrize("capture", [FREEZE, TIP, "2026-12-22T19:00:00Z", "2026-12-22T15:00:00"])
def test_invalid_capture_rejected(capture):
    r, e = inputs()
    with pytest.raises(ValueError):
        inspect(r, [e], DEF, datetime.fromisoformat(capture))


@pytest.mark.parametrize("changes", [{"n": "X"}, {"no": 1}, {"odd": 1}, {"odd": float("nan")}])
def test_anomalous_market_is_not_used(changes):
    _, e = inputs()
    e["m"][0]["o"][1].update(changes)
    with pytest.raises(ValueError):
        price_probabilities(e, DEF)


def test_duplicate_source_row_rejected():
    r, e = inputs()
    with pytest.raises(ValueError):
        inspect(r, [e, e], DEF, datetime.fromisoformat("2026-12-22T13:48:54+00:00"))
