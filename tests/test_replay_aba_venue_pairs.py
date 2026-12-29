import pytest

from scripts.replay_aba_venue_pairs import final, run

URL = "https://www.aba-liga.com/match/114/26/1/Overview/q1/1/home/borac-mozzart-cibona/"
PAIR = dict(event_id="ABA_2026_114", fixture_source=URL, home="ABA_BOR", away="ABA_CIB",
            scheduled_tip_utc="2026-12-18T17:00:00Z", reference_frozen_at="2026-12-11T23:54:37Z")
BODY = f'''
<link rel="canonical" href="{URL}" />
<!-- POST MATCH -->
<span class="roundNumber">Season 2026/27</span>
<div class="col-sm-6 dateAndVenue_container">Friday, 18.12.2026 18:00 CET</div>
<span class="club"><a href="/team/43/26/1/0/home/">Home</a></span>
<td class="gameScore">72 : 88</td>
<span class="club"><a href="/team/2/26/1/0/away/">Away</a></span>
<table id="match_cetrtine_rezultat"><tr><td><strong>Q1</strong></td><td><strong>Q2</strong></td>
<td><strong>Q3</strong></td><td><strong>Q4</strong></td></tr>
<tr><td>18:20</td><td>26:10</td><td>10:27</td><td>18:31</td></tr></table>
<!-- END OF POST MATCH -->
game finished</td><tr><td colspan="3">end of 4. quarter</td><tr><td class="td-rezultat">72 : 88</td>
'''


def test_independent_fields_reconcile():
    score, quarters = final(PAIR, BODY)
    assert score == (72, 88)
    assert quarters[3] == (18, 31)


@pytest.mark.parametrize("old,new", [
    ("match/114/", "match/119/"), ("Season 2026/27", "Season 2025/26"),
    ("team/43/", "team/2/"), ("18:00 CET", "19:00 CET"), ("18:31", "19:31"),
    ("game finished", "live"), ("td-rezultat\">72 : 88", "td-rezultat\">72 : 89"),
    ("<strong>Q4</strong>", "<strong>OT</strong>"),
])
def test_wrong_game_or_incomplete_final_fails_closed(old, new):
    with pytest.raises(ValueError):
        final(PAIR, BODY.replace(old, new))


def test_no_posthoc_freeze_or_modified_manifest():
    with pytest.raises(ValueError, match="Chronology"):
        final(dict(PAIR, reference_frozen_at="2026-12-18T18:00:00Z"), BODY)
    with pytest.raises(ValueError, match="preregistered"):
        run(dict(payload_sha256="changed"), lambda _: b"")
