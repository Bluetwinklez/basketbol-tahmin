import pytest

from scripts.audit_bsl_round13 import (
    federation_matches,
    fixture_key,
    metrics,
    probability_row,
    tbf_key,
)


def test_local_time_and_utc_fixture_identical():
    a = {"home": "TR_BSL_84", "away": "TR_BSL_4", "local_time": "2026-12-26T13:00:00"}
    b = {"home": "TR_BSL_84", "away": "TR_BSL_4", "start_utc": "2026-12-26T10:00:00Z"}
    assert tbf_key(a) == fixture_key(b)
    b["home"], b["away"] = b["away"], b["home"]
    assert tbf_key(a) != fixture_key(b)


def test_comparison_keeps_all_components_and_frozen_probability():
    pred = {
        "ev_kazanir": 0.48,
        "tum_modeller": {
            "score": 0.51,
            "logistic": 0.53,
            "elo": 0.48,
            "ensemble": 0.51,
        },
    }
    m = metrics([probability_row(pred, 1)])
    assert m["reference"]["correct"] == 0 and m["score"]["correct"] == 1
    assert m["logistic"]["brier"] == pytest.approx(0.47**2)
    pred["tum_modeller"].pop("elo")
    with pytest.raises(ValueError, match="component"):
        probability_row(pred, 1)


def test_truncated_or_mismatched_official_round_fails_closed():
    fed = {
        "season": "2026-2027",
        "round": 13,
        "source": "https://www.tbf.org.tr/ligler/bsl-2026-2027",
        "matches": [],
    }
    for i in range(8):
        fed["matches"].append(
            {
                "tbf_id": str(i),
                "home": str(i),
                "away": str(i + 8),
                "local_time": "2026-12-26T13:00:00",
            }
        )
    board = {tbf_key(x): None for x in fed["matches"]}
    assert len(federation_matches(fed, board)) == 8
    with pytest.raises(ValueError, match="coverage"):
        federation_matches({**fed, "matches": fed["matches"][:-1]}, board)
    fed["matches"][0]["home"] = "bad"
    with pytest.raises(ValueError, match="coverage"):
        federation_matches(fed, board)
