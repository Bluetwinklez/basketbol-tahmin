import pytest

from scripts.replay_aba_venue_dec21 import EVENT, exact_ledger_status, extend, final

ROW = {
    "event_id": EVENT, "reference_sha256": "frozen", "home": "ABA_ILI", "away": "ABA_SCD",
    "fixture_source": "https://www.aba-liga.com/exact",
    "reference_frozen_at": "2026-12-15T02:31:10+00:00",
    "scheduled_tip_utc": "2026-12-21T17:30:00+00:00",
}
BODY = '''<link rel="canonical" href="https://www.aba-liga.com/exact">
<!-- POST MATCH -->Season 2026/27
<div class="col-sm-6 dateAndVenue_container">Monday, 21.12.2026 18:30 CET
<span class="club"><a href="/team/92/26/1/0/
<span class="club"><a href="/team/74/26/1/0/
<td class="gameScore">73 : 84</td>
<table id="match_cetrtine_rezultat"><strong>Q1</strong><strong>Q2</strong><strong>Q3</strong><strong>Q4</strong>
<td>24:21</td><td>18:21</td><td>19:24</td><td>12:18</td></table>
<!-- END OF POST MATCH -->
<table id="playbyplay-res">game finished</td></tr><tr><td></td><td></td><td>end of 4. quarter</td></tr>
<td class="td-rezultat">73 : 84</td></table>'''


def test_terminal_and_quarter_scores_must_agree():
    assert final(ROW, BODY)[0] == (73, 84)
    with pytest.raises(ValueError, match="score streams"):
        final(ROW, BODY.replace("12:18", "12:19"))


@pytest.mark.parametrize("old,new", [("game finished", "in play"), ("/team/92", "/team/93")])
def test_refuses_nonfinal_or_mismatched_fixture(old, new):
    with pytest.raises(ValueError):
        final(ROW, BODY.replace(old, new))


def test_checks_exact_frozen_reference_and_prevents_double_counting():
    match = {k: ROW[k] for k in ("event_id", "home", "away")} | {"status": "pending"}
    record = {"forecast_sha256": "frozen", "games": [match]}
    assert exact_ledger_status([record], ROW) == "pending"
    with pytest.raises(ValueError, match="pending"):
        exact_ledger_status([record, record], ROW)
    with pytest.raises(ValueError, match="pending"):
        exact_ledger_status([record | {"forecast_sha256": "later"}], ROW)
    with pytest.raises(ValueError, match="population"):
        extend({"n": 32}, {"n": 1})
