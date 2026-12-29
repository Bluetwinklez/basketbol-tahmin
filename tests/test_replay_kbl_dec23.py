import copy

import pytest

from scripts.replay_kbl_dec23 import EVENT, MANIFEST, corroborate, extend, settlement_for, validated_slate


def case():
    row = dict(event_id=EVENT, league="KBL", home="KBL_66", away="KBL_64",
               reference_frozen_at="2026-12-16T17:33:50+00:00", reference_sha256="hash",
               scheduled_tip_utc="2026-12-23T10:00:00+00:00", reference_home=.58,
               candidate_home=.60, prior_same_league=62)
    game = dict(gmkey="S49G01N112", seasonGrade=1, gameCode="01", gameDate="20261223",
                gameStart="1900", gameEnd="2058", tcodeH="66", tcodeA="64",
                isStarted=1, isEnded=1, playingQuarter="X", scoreH=105, scoreA=99)
    detail = dict(game=copy.deepcopy(game), teamrecords={
        "home":dict(scoreq1=26,scoreq2=38,scoreq3=22,scoreq4=19,scoreeq=[]),
        "away":dict(scoreq1=32,scoreq2=26,scoreq3=26,scoreq4=15,scoreeq=[])},
        teams={"home":{"tcode":"66"},"away":{"tcode":"64"}})
    settlement = dict(event_id=EVENT,reference_sha256="hash",status="final",home="KBL_66",
                      away="KBL_64",actual_home=105,actual_away=99,captured_at="2026-12-23T14:12:00Z")
    return row,[game],detail,settlement,"2026-12-23T16:47:00Z"


def test_verified_final_and_recorded_end():
    args=case()
    assert validated_slate(args[1],args[2]) == 0
    result=corroborate(*args)
    assert result["score"] == [105,99]
    assert result["official_reported_end_minute_utc"] == "2026-12-23T11:58:00+00:00"
    assert result["reference"]["correct"] == result["candidate"]["correct"] == 1


@pytest.mark.parametrize("change", ["end","score","team","late_freeze","early_capture","hash","nonfinal"])
def test_wrong_evidence_refused(change):
    row,board,detail,settlement,capture=case()
    if change=="end":
        detail["game"]["gameEnd"]="2100"
    elif change=="score":
        settlement["actual_home"]=103
    elif change=="team":
        detail["teams"]["home"]["tcode"]="64"
    elif change=="late_freeze":
        row["reference_frozen_at"]="2026-12-23T10:00:00+00:00"
    elif change=="early_capture":
        settlement["captured_at"]="2026-12-23T11:57:00+00:00"
    elif change=="hash":
        settlement["reference_sha256"]="other"
    elif change=="nonfinal":
        board[0]["isEnded"]=0
    with pytest.raises(ValueError):
        corroborate(row,board,detail,settlement,capture)


def test_duplicate_or_unfinished_refused():
    row,board,detail,settlement,_=case()
    board[0]["playingQuarter"]="4"
    with pytest.raises(ValueError):
        validated_slate(board,detail)
    batch=dict(forecast_sha256="hash",record="x",games=[settlement,settlement])
    with pytest.raises(ValueError):
        settlement_for({"settlements":[batch]},row)


def test_overtime_cannot_be_added_to_non_tied_regulation():
    _,board,detail,_,_=case()
    detail["teamrecords"]["home"]["scoreeq"]=[6]
    detail["teamrecords"]["away"]["scoreeq"]=[3]
    with pytest.raises(ValueError):
        validated_slate(board,detail)


def test_fixed_denominator_not_double_counted():
    row,board,detail,settlement,capture=case()
    res=corroborate(row,board,detail,settlement,capture)
    before={"manifest_sha256":MANIFEST,"n_registered":114,
            "epoch":{a:dict(n=44,correct=25,brier=.23,log_loss=.65) for a in ("reference","candidate")}}
    assert extend(before,res)["reference"]["n"] == 45
    before["epoch"]["reference"]["n"]=45
    with pytest.raises(ValueError):
        extend(before,res)
