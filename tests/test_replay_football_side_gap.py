from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from scripts.replay_football_side_gap import adjust, build_history, group

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


def game(event, p=(.40, .30, .30), freeze=NOW, known=None):
    return SimpleNamespace(league="TR1", event_id=event, probabilities=p, outcome=1,
                           frozen_at=freeze, known_at=known)


def test_bands_keep_home_and_away_orientation():
    assert group((.40, .30, .30)) == ("home", "close")
    assert group((.30, .30, .40)) == ("away", "close")
    assert group((.45, .32, .23)) == ("home", "clear")


def test_strict_freeze_and_sparse_fallback():
    target = game("target")
    observed = game("prior", freeze=NOW-3*HOUR, known=NOW-HOUR)
    at_freeze = game("now", freeze=NOW-3*HOUR, known=NOW)
    other = game("away", p=(.30, .30, .40), freeze=NOW-3*HOUR, known=NOW-HOUR)
    key = group(target.probabilities)
    assert adjust(target, {key: [observed]*23 + [at_freeze],
                           group(other.probabilities): [other]*24}) == (target.probabilities, 23)
    changed, count = adjust(target, {key: [observed]*24})
    assert count == 24
    assert sum(changed) == pytest.approx(1)
    assert changed[1] > target.probabilities[1]


def test_no_outcome_publication_before_kickoff():
    valid = game("valid", freeze=NOW-3*HOUR, known=NOW-HOUR)
    bad = game("bad", freeze=NOW-3*HOUR, known=NOW-2*HOUR)
    result = build_history([valid, bad], {("TR1", r.event_id): NOW-2*HOUR for r in (valid, bad)})
    assert result[group(valid.probabilities)] == [valid]
