import pytest

from scripts.score_kbl_venue_pair import corroborate, score_pair


@pytest.fixture
def inputs():
    row = dict(event_id="KBL_X", home="KBL_35", away="KBL_66", reference_sha256="pinned",
               reference_frozen_at="2026-12-11T01:00Z", scheduled_tip_utc="2026-12-18T10:00Z",
               reference_home=.53, candidate_home=.54, prior_same_league=53)
    game = dict(gmkey="X", gameDate="20261218", gameStart="1900", gameEnd="2057",
                tcodeH="35", tcodeA="66", isStarted=1, isEnded=1)
    board = [dict(game, scoreH=71, scoreA=79)]
    stats = dict(home=dict(scoreq1=19, scoreq2=18, scoreq3=10, scoreq4=24, scoreeq=[]),
                 away=dict(scoreq1=17, scoreq2=16, scoreq3=27, scoreq4=19, scoreeq=[]))
    detail = dict(game=game, teams=dict(home=dict(tcode="35"), away=dict(tcode="66")), teamrecords=stats)
    result = dict(event_id="KBL_X", home="KBL_35", away="KBL_66", reference_sha256="pinned",
                  status="final", actual_home=71, actual_away=79, captured_at="2026-12-18T13:11Z")
    return row, board, detail, result, "2026-12-18T16:51Z"


def test_clock_semantics_and_paired_probability_error(inputs):
    report = corroborate(*inputs)
    assert report["score"] == [71, 79]
    assert report["exact_actual_tip_not_asserted"]
    assert report["reference"]["correct"] == report["candidate"]["correct"] == 0
    assert report["reference"]["brier"] < report["candidate"]["brier"]


@pytest.mark.parametrize("case", ["unfinished", "wrong_score", "wrong_order", "wrong_hash",
                                  "too_early_day", "end_after_capture", "duplicate", "clock_mismatch"])
def test_does_not_accept_weak_or_conflicting_evidence(inputs, case):
    row, board, detail, result, _ = inputs
    if case == "unfinished":
        detail["game"]["isEnded"] = 0
    elif case == "wrong_score":
        result["actual_away"] = 80
    elif case == "wrong_order":
        detail["teams"]["home"]["tcode"] = "66"
    elif case == "wrong_hash":
        result["reference_sha256"] = "different"
    elif case == "too_early_day":
        detail["game"]["gameDate"] = board[0]["gameDate"] = "20261217"
    elif case == "end_after_capture":
        result["captured_at"] = "2026-12-18T11:56Z"
    elif case == "duplicate":
        board.append(dict(board[0]))
    else:
        row["scheduled_tip_utc"] = "2026-12-18T10:30Z"
    with pytest.raises(ValueError):
        corroborate(*inputs)


def test_manifest_is_pinned():
    with pytest.raises(ValueError, match="Preregistration"):
        score_pair(dict(payload_sha256="not-the-hash", rows=[]), "KBL_X", [], {}, {}, "")
