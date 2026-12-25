from datetime import datetime as DT

import pytest

from scripts.replay_arg_venue_dec21 import ZONE, compare, extend, pending

EVENT = "ARG_LNB_46aee6842953745efac61f84"
ROW = dict(event_id=EVENT, home="ARG_LNB_BOCA", away="ARG_LNB_FERRO",
           reference_sha256="frozen", reference_home=.76, candidate_home=.72,
           fixture_source="https://www.laliganacional.com.ar/laliga/partido/key/boca-vs-ferro",
           reference_frozen_at="2026-12-15T02:31:11+00:00", scheduled_tip_utc="2026-12-21T23:05:00+00:00")
CLUBS = (ROW["home"], ROW["away"])
TIP = DT(2026, 12, 21, 20, 5, tzinfo=ZONE)
DETAIL = (CLUBS, (71, 82), TIP, 4)
BOARD = [(CLUBS, (71, 82), TIP, "boca-vs-ferro")]
OBS = "2026-12-22T04:47:00+00:00"


def test_verified_final_and_validation_of_board_and_time():
    result = compare(ROW, DETAIL, BOARD, OBS)
    assert result["scores"] == (71, 82)
    assert result["candidate"]["correct"] == result["reference"]["correct"] == 0
    assert result["candidate"]["brier"] < result["reference"]["brier"]
    with pytest.raises(ValueError, match="listing"):
        compare(ROW, DETAIL, BOARD + BOARD, OBS)
    with pytest.raises(ValueError, match="chronology"):
        compare(ROW, DETAIL, BOARD, ROW["scheduled_tip_utc"])


def test_pending_evidence_join_and_resume_guard():
    exact = {k: ROW[k] for k in ("event_id", "home", "away")} | {"status": "pending"}
    b = {"forecast_sha256": "frozen", "games": [exact]}
    pending([b], ROW)
    with pytest.raises(ValueError, match="pending"):
        pending([b | {"forecast_sha256": "late"}], ROW)
    with pytest.raises(ValueError, match="pending"):
        pending([b, b], ROW)
    with pytest.raises(ValueError, match="checkpoint"):
        extend({"n": 34}, [{}, {}], "reference")
