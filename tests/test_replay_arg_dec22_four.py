import pytest

from scripts.replay_arg_dec22_four import exact_reference, extend


def test_exact_frozen_reference_supports_pending_and_final():
    row = {"event_id": "game", "home": "A", "away": "B", "reference_sha256": "hash"}
    for status in ("pending", "final"):
        game = {"event_id": "game", "home": "A", "away": "B", "status": status}
        ledger = {"forecast_sha256": "hash", "games": [game]}
        assert exact_reference([ledger], row)["status"] == status
        with pytest.raises(ValueError, match="exact reference"):
            exact_reference([ledger, ledger], row)
        with pytest.raises(ValueError, match="exact reference"):
            exact_reference([ledger], row | {"away": "C"})


def test_complete_slate_added_once():
    prior = dict(n=40, correct=23, brier=.23, log_loss=.65)
    rows = [{"reference": dict(correct=1, brier=.2, log_loss=.6)}] * 4
    assert extend(prior, rows, "reference")["correct"] == 27
    with pytest.raises(ValueError, match="checkpoint"):
        extend(prior, rows[:-1], "reference")


def test_terminal_duplicate_pairs_require_adjacency_and_same_period():
    from scripts.replay_arg_dec22_four import terminal_period

    close = [("FINAL-PARTIDO", 4), ("FINAL-PERIODO", 4)]
    earlier = [("FINAL-PERIODO", n) for n in (3, 2, 1)]
    assert terminal_period(close + earlier) == (4, 1)
    assert terminal_period(close * 2 + earlier) == (4, 2)
    for broken in (close + [("other", 0)] + close + earlier, close * 3 + earlier,
                   close + [("FINAL-PARTIDO", 5), ("FINAL-PERIODO", 5)] + earlier,
                   close + earlier[:-1]):
        with pytest.raises(ValueError, match="sequence"):
            terminal_period(broken)
