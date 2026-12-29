import pytest

from scripts.replay_kbl_dec21 import exact_settlement, summarize


def ledger(*batches):
    return {"settlements": [
        {"forecast_sha256": checksum, "games": [{"event_id": "game", "status": status}]}
        for checksum, status in batches
    ]}


ROW = {"event_id": "game", "reference_sha256": "original"}


def test_uses_exact_frozen_reference_not_later_forecast():
    data = ledger(("later", "pending"), ("original", "final"))
    assert exact_settlement(data, ROW)["reference_sha256"] == "original"


@pytest.mark.parametrize("batches", [
    (("later", "final"),), (("original", "pending"),),
    (("original", "final"), ("original", "final")),
])
def test_refuses_missing_pending_or_duplicate_evidence(batches):
    with pytest.raises(ValueError, match="exact ledger join"):
        exact_settlement(ledger(*batches), ROW)


def test_pregame_research_weighted_once():
    arms = ("reference", "candidate")
    prior = {a: {"n": 30, "correct": 17, "brier": .3, "log_loss": .6} for a in arms}
    result = {a: {"correct": 1, "brier": .2, "log_loss": .5} for a in arms}
    updated = summarize(prior, result)["reference"]
    assert updated["n"] == 31 and updated["correct"] == 18
    assert updated["brier"] == pytest.approx(9.2 / 31)
    with pytest.raises(ValueError, match="checkpoint"):
        summarize({a: updated for a in arms}, result)
