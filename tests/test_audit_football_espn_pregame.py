import copy
from datetime import datetime

import pytest

from scripts.audit_football_espn_pregame import decimal_weights, pair, probabilities


@pytest.fixture
def sample():
    start = "2026-12-26T12:30:00+00:00"
    source = dict(provider_event_id="12", provider_home_id="1", provider_away_id="2", start_utc=start)
    ref = dict(status="pending", recorded_at_utc="2026-12-20T00:00:00+00:00",
               fixture=dict(event_id="EN1_a", league="EN1", date="2026-12-26", verified_start_utc=start,
                            independent_fixture=source, home_name="Home", away_name="Away"),
               prediction=dict(probabilities=dict(home=.45, draw=.3, away=.25)))
    c = dict(id="12", date=start, status=dict(type=dict(state="pre", name="STATUS_SCHEDULED", completed=False)),
             competitors=[dict(homeAway="away", id="2", team=dict(id="2")),
                          dict(homeAway="home", id="1", team=dict(id="1"))],
             odds=[dict(provider=dict(id="100", name="DraftKings"), drawOdds=dict(moneyLine=200),
                        moneyline=dict(displayName="Moneyline", home=dict(close=dict(odds="+120")),
                                       draw=dict(close=dict(odds="+200")), away=dict(close=dict(odds="+180"))))])
    event = dict(id="12", date=start, competitions=[c])
    return ref, event, datetime.fromisoformat("2026-12-23T19:55:00+00:00")


def test_exact_order_independent_pair(sample):
    ref, event, observed = sample
    output = pair(ref, event, "eng.1", observed)
    for key in ("reference", "market", "fixed_blend"):
        assert sum(output[key].values()) == pytest.approx(1)
    assert output["provider_event_id"] == "12"
    assert output["market"]["home"] > output["market"]["away"]


@pytest.mark.parametrize("wrong", ["id", "start", "status", "team", "duplicate", "provider", "draw", "review", "league"])
def test_reject_bad_evidence(sample, wrong):
    ref, event, observed = copy.deepcopy(sample)
    c = event["competitions"][0]
    if wrong == "id":
        event["id"] = "13"
    elif wrong == "start":
        c["date"] = "2026-12-26T13:30:00+00:00"
    elif wrong == "status":
        c["status"]["type"]["state"] = "post"
    elif wrong == "team":
        c["competitors"][0]["id"] = "1"
    elif wrong == "duplicate":
        c["odds"].append(c["odds"][0])
    elif wrong == "provider":
        c["odds"][0]["provider"]["id"] = "99"
    elif wrong == "draw":
        c["odds"][0]["drawOdds"]["moneyLine"] = 300
    elif wrong == "review":
        ref["fixture_review"] = "held"
    else:
        ref["fixture"]["league"] = "EN2"
    with pytest.raises(ValueError):
        pair(ref, event, "eng.1", observed)


def test_no_postkickoff_or_before_reference(sample):
    ref, event, _ = sample
    for t in [ref["recorded_at_utc"], ref["fixture"]["verified_start_utc"]]:
        with pytest.raises(ValueError):
            pair(ref, event, "eng.1", datetime.fromisoformat(t))


@pytest.mark.parametrize("unsafe", [100, "100", "+99", "-99", "+1e4", "NaN", "+0"])
def test_invalid_price(unsafe):
    with pytest.raises(ValueError):
        decimal_weights(unsafe)


def test_no_two_way_market(sample):
    _, event, _ = sample
    c = event["competitions"][0]
    del c["odds"][0]["moneyline"]["draw"]
    with pytest.raises(ValueError):
        probabilities(c)


def test_price_arithmetic():
    assert decimal_weights("+200") == pytest.approx(1/3)
    assert decimal_weights("-200") == pytest.approx(2/3)
