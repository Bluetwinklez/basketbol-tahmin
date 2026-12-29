import pytest

from scripts.replay_euro_dec22 import extend, require_settlement


def test_only_exact_registered_reference_is_used():
    row = dict(reference_sha256="frozen", event_id="e", score=[71, 90], home="A", away="B")
    game = dict(event_id="e", status="final", actual_home=71, actual_away=90,
                home="A", away="B", captured_at="2026-12-22T20:00:00+00:00")
    good = dict(forecast_sha256="frozen", games=[game])
    newer = dict(forecast_sha256="new", games=[game | {"actual_away": 99}])
    assert require_settlement(dict(settlements=[newer, good]), row) == game["captured_at"]
    for batches in ([newer], [good, good], [good | {"games": [game | {"status": "pending"}]}]):
        with pytest.raises(ValueError, match="frozen"):
            require_settlement(dict(settlements=batches), row)


def test_complete_slate_added_once():
    a = dict(n=35, correct=19, brier=.25, log_loss=.67)
    b = dict(n=5, correct=4, brier=.16, log_loss=.49)
    x = extend(a, b)
    assert x == dict(n=40, correct=23, brier=pytest.approx(.23875), log_loss=pytest.approx(.6475))
    with pytest.raises(ValueError, match="coverage"):
        extend(x, b)
