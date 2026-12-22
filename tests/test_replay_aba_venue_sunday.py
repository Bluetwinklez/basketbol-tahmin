import pytest

from scripts.replay_aba_venue_sunday import extend, final

PAIR = dict(event_id="ABA_2026_118", fixture_source="https://example.invalid/118/",
            home="ABA_ZAD", away="ABA_CLU", reference_frozen_at="2026-12-17T04:15:00Z",
            scheduled_tip_utc="2026-12-20T16:00:00Z")
BODY = """<link rel="canonical" href="https://example.invalid/118/">
<!-- POST MATCH --> Season 2026/27
<div class="col-sm-6 dateAndVenue_container">Sunday, 20.12.2026 17:00 CET
<span class="club"><a href="/team/3/26/1/0/zadar/">
<span class="club"><a href="/team/100/26/1/0/cluj/">
<td class="gameScore"> 79 : 87 </td>
<table id="match_cetrtine_rezultat">
<strong>Q1</strong><strong>Q2</strong><strong>Q3</strong><strong>Q4</strong>
<td>20:29</td><td>17:14</td><td>22:20</td><td>20:24</td>
</table><!-- END OF POST MATCH -->
<table id="playbyplay-res"><tr><td></td><td></td><td>game finished</td></tr><tr><td></td><td></td><td>end of 4. quarter</td></tr>
<tr><td class="td-rezultat">79:87</td></tr></table>
<table id="playbyplay-res"><tr><td>earlier period</td></tr></table>"""


def test_aba_checks_score_quarters_and_terminal_consistency():
    score, quarters = final(PAIR, BODY)
    assert score == (79, 87)
    assert len(quarters) == 4


@pytest.mark.parametrize(("old", "new"), [
    ("game finished", "game interrupted"), ("20:24", "22:26"),
    (">79:87</td>", ">79:86</td>"), ("/team/100/", "/team/90/"),
    ("17:00 CET", "18:00 CET"), ('id="playbyplay-res"', 'id="other-table"'),
])
def test_aba_quarantines_disagreeing_streams(old, new):
    with pytest.raises(ValueError):
        final(PAIR, BODY.replace(old, new))


def test_epoch_combine_weights_games_not_checkpoints():
    previous = dict(n=3, correct=1, brier=.4, log_loss=.8)
    added = dict(n=1, correct=1, brier=.0625, log_loss=.3)
    out = extend(previous, added)
    assert (out["n"], out["correct"], out["accuracy"]) == (4, 2, .5)
    assert out["brier"] == pytest.approx((3*.4+.0625)/4)
