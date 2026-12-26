import pytest

from bbtahmin.live_feed import espn_clock_seconds, parse_espn


@pytest.mark.parametrize(("clock", "period", "seconds"), [
    ("4:25", 2, 265), ("12:00", 4, 720), ("23.2", 4, 23.2), ("0.0", 4, 0),
    ("0:23.2", 4, 23.2), ("0:00.001", 5, .001), ("5:00", 5, 300),
])
def test_known_clock_formats(clock, period, seconds):
    assert espn_clock_seconds(clock, period) == pytest.approx(seconds)


@pytest.mark.parametrize(("clock", "period"), [
    ("60.0", 4), ("0:60.0", 4), ("12:00.1", 4), ("5:00.1", 5), ("-0.1", 4),
    ("NaN", 4), ("23,2", 4), (None, 4), ("23.2", 0), ("23.2", True),
])
def test_invalid_inputs_fail_closed(clock, period):
    with pytest.raises(ValueError):
        espn_clock_seconds(clock, period)


def test_fractional_live_clock_archives_without_activating_prediction():
    teams = [dict(homeAway="home", team=dict(abbreviation="BKN"), score="100"),
             dict(homeAway="away", team=dict(abbreviation="WAS"), score="99")]
    live = dict(id="1", date="2026-12-21T03:00:00Z", competitions=[
        dict(competitors=teams, status=dict(type=dict(state="in"), period=4, displayClock="23.2"))
    ])
    got, = parse_espn(dict(leagues=[dict(abbreviation="NBA")], events=[live]), "2026-12-21T05:00:00Z")
    assert got["remaining_seconds"] == pytest.approx(23.2)
    assert got["home"] == "BRK"
    assert not got["source_freshness_verified"] and not got["used_for_prediction"]
