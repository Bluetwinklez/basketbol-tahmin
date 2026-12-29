from datetime import datetime

import pytest

from scripts.audit_pt1_lineup_availability import FIXTURES, LEAGUE_PATH, LeagueMarkup, inspect

ID = "401885358"


def payload(state="pre", counts=(11, 11)):
    _, start, teams = FIXTURES[ID]
    match = dict(id=ID, date=start, competitors=[
        dict(homeAway=side, team=dict(id=team)) for side, team in teams.items()
    ], status=dict(type=dict(state=state, completed=state == "post")))
    rosters = [dict(homeAway=side, team=dict(id=team), roster=[
        dict(starter=True, athlete=dict(id=str(idx * 100 + j + 1))) for j in range(n)
    ]) for idx, ((side, team), n) in enumerate(zip(teams.items(), counts, strict=True))]
    return dict(header=dict(id=ID, league=dict(slug="por.1"), competitions=[match]), rosters=rosters)


@pytest.mark.parametrize(("at", "state", "counts", "eligible"), [
    ("20:14:59", "pre", (11, 11), True),
    ("20:15:00", "pre", (11, 11), True),
    ("20:15:01", "pre", (11, 11), False),
    ("20:13:00", "pre", (11, 10), False),
    ("20:13:00", "in", (11, 11), False),
    ("21:10:00", "post", (11, 11), False),
])
def test_only_both_actual_pregame_xis_count(at, state, counts, eligible):
    observation = datetime.fromisoformat(f"2026-12-22T{at}+00:00")
    assert inspect(payload(state, counts), ID, observation)["eligible_t_minus_30"] is eligible


def test_tab_and_css_are_not_actual_roster_elements():
    page = LeagueMarkup()
    page.feed(f'<a href="{LEAGUE_PATH}?tab=match_formations">Ver Formações</a>'
              '<style>.team_squad_item_name {{}}</style>')
    assert page.formation_tab and page.roster_elements == 0
    page.feed('<div class="team_squad_item_name">Example</div>')
    assert page.roster_elements == 1
