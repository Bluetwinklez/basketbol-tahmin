"""Contracts for the prior-team scoreless replay."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.evaluate_football_team_scoreless import (
    EN2_PLAYOFFS, REVIEWED, adjust_zero, apply_reviewed, profile, regular_stage, transform,
)


def test_zero_mass_change_preserves_positive_shape_and_total():
    got = adjust_zero(np.array([.3, .4, .3]), .5)
    np.testing.assert_allclose(got, [.4, .4 * .6 / .7, .3 * .6 / .7])
    assert abs(got.sum() - 1) < 1e-14


def test_incomplete_prior_is_not_used():
    assert profile([], 'EN1') is None
    game = SimpleNamespace(league='EN1', probabilities=(.4, .3, .3))
    got, why = transform(game, {'fixture': {'season': '2026-27'}, 'prediction': {}}, {})
    assert why == 'incomplete_or_wrong_season'
    np.testing.assert_array_equal(got, game.probabilities)


def test_equal_or_later_last_day_cannot_influence_frozen_pick():
    game = SimpleNamespace(league='EN1', probabilities=(.4, .3, .3),
                           frozen_at=datetime(2026, 5, 24, tzinfo=timezone.utc))
    row = {'fixture': {'season': '2026-27'}, 'prediction': {}}
    for last in [date(2026, 5, 24), date(2026, 5, 25)]:
        got, why = transform(game, row, {'EN1': (last, {})})
        assert why == 'unavailable_at_cutoff'
        np.testing.assert_array_equal(got, game.probabilities)


def test_unseen_club_remains_in_comparison_unmodified():
    game = SimpleNamespace(league='EN1', probabilities=(.4, .3, .3),
                           frozen_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    row = {'fixture': {'season': '2026-27', 'home': 'a', 'away': 'b'}, 'prediction': {}}
    got, why = transform(game, row, {'EN1': (date(2026, 5, 24), {'a': (0, 0)})})
    assert why == 'missing_prior_team'
    np.testing.assert_array_equal(got, game.probabilities)


def test_en2_only_all_exact_playoff_identities_are_removed():
    playoffs = [dict(date=day, home=home, away=away) for day, home, away in EN2_PLAYOFFS]
    regular = dict(date='2026-05-08', home='another club', away='a third club')
    assert regular_stage([regular, *playoffs], 'EN2') == [regular]
    assert regular_stage([regular, *playoffs[:-1]], 'EN2') == []
    assert regular_stage([regular], 'EN2') == [regular]


@pytest.mark.parametrize('league, expected', [('NL1', (2, 0)), ('FR1', None)])
def test_reviewed_regulation_evidence(league, expected):
    digest, mid, day, home, away, decided, _ = REVIEWED[league]
    r = dict(event_id=mid, date=day, home=home, away=away, status='unverified',
             home_goals=None, away_goals=None, season='2025-26', league=league)
    data, absent, day_known = apply_reviewed([r], league, digest)
    assert r['status'] == 'unverified' and r['home_goals'] is None
    assert day_known.isoformat() == decided
    if expected is None:
        assert not data and absent == (home, away)
    else:
        assert absent is None and len(data) == 1 and data[0]['status'] == 'final'
        assert (data[0]['home_goals'], data[0]['away_goals']) == expected
        assert data[0]['date'] == day
    with pytest.raises(ValueError, match='hash changed'):
        apply_reviewed([r], league, 'wrong')
    with pytest.raises(ValueError, match='no longer matches'):
        apply_reviewed([dict(r, home=away, away=home)], league, digest)
    with pytest.raises(ValueError, match='one unverified'):
        apply_reviewed([r, r], league, digest)
