import pytest

from scripts.replay_kbl_dec22 import exact_settlement, summarize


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
    prior = {a: {"n": 34, "correct": 17, "brier": .3, "log_loss": .6} for a in arms}
    result = {a: {"correct": 1, "brier": .2, "log_loss": .5} for a in arms}
    updated = summarize(prior, result)["reference"]
    assert updated["n"] == 35 and updated["correct"] == 18
    assert updated["brier"] == pytest.approx(10.4 / 35)
    with pytest.raises(ValueError, match="checkpoint"):
        summarize({a: updated for a in arms}, result)


def test_regulation_tie_and_overtime_are_distinct():
    from scripts.replay_kbl_dec22 import validate_periods

    detail = {"teamrecords": {
        "home": dict(scoreq1=19, scoreq2=18, scoreq3=21, scoreq4=24, scoreeq=[17]),
        "away": dict(scoreq1=22, scoreq2=23, scoreq3=20, scoreq4=17, scoreeq=[14]),
    }}
    assert validate_periods(detail) == 1
    detail["teamrecords"]["home"]["scoreq4"] += 1
    with pytest.raises(ValueError, match="overtime"):
        validate_periods(detail)
