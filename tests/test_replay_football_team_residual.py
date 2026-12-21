from dataclasses import replace

import pandas as pd
import pytest

from bbtahmin.live_scorecard import Game
from scripts.replay_football_team_residual import build_history, residual_at

NOW = pd.Timestamp("2026-12-20T12:00:00Z")
HOUR = pd.Timedelta(hours=1)


def test_strict_prior_boundary_and_both_team_minimum():
    game = Game("EN2", "new", NOW, None, 2, (.38, .28, .34), None)
    earlier = [(NOW-HOUR, .4)] * 3
    priors = {("EN2", "A"): earlier, ("EN2", "B"): earlier[:2] + [(NOW, -1), (NOW+HOUR, -1)],
              ("EN1", "B"): earlier}
    assert residual_at(game, ("A", "B"), priors) == (game.probabilities, 0)
    priors["EN2", "B"].insert(0, (NOW-HOUR, -.3))
    p, n = residual_at(game, ("A", "B"), priors)
    assert n == 3
    assert p[0] > game.probabilities[0]
    assert p[1] == game.probabilities[1]
    assert sum(p) == pytest.approx(1)
    assert residual_at(replace(game, outcome=0), ("A", "B"), priors) == (p, n)


def test_home_away_residual_is_signed_and_draw_does_not_enter_training():
    a = Game("EN2", "prior", NOW-3*HOUR, NOW-HOUR, 2, (.4, .2, .4), None)
    f = {"home": "A", "away": "B", "verified_start_utc": (NOW-2*HOUR).isoformat()}
    cases = [a, replace(a, event_id="draw", outcome=1),
             replace(a, event_id="early", known_at=NOW-2*HOUR),
             replace(a, event_id="missing", known_at=None)]
    h = build_history(cases, {(g.league, g.event_id): f for g in cases})
    assert h == {("EN2", "A"): [(NOW-HOUR, -.5)], ("EN2", "B"): [(NOW-HOUR, .5)]}
