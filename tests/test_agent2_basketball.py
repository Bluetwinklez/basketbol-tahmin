import numpy as np
import pandas as pd
from pathlib import Path
from scripts.agent2_archive import interval, strengths

OUT = Path(__file__).resolve().parents[1] / "docs/kanit/improvement/agent2-basketball"
from bbtahmin.ozellik import build_features


def test_identity_sign_and_new_team():
    sample = pd.DataFrame([dict(home="A",away="B",actual_margin=8,margin=4)])
    values = strengths(sample)
    assert values["A"] == 4/21 and values["B"] == -4/21
    assert values.get("C", 0) == 0


def test_same_day():
    data=pd.DataFrame(dict(lig="KBL",sezon="2025-26",mac_id=["a","b"],ev=["A","B"],dep=["B","C"],
        tarih_utc=pd.to_datetime(["2025-11-01T02:00Z","2025-11-01T06:00Z"]),ev_skor=[81,75],
        dep_skor=[70,84],tarafsiz_saha=False))
    original=build_features(data)
    data.loc[0,"ev_skor"]=200
    pd.testing.assert_frame_equal(original, build_features(data))


def test_interval_only_and_paired_outputs():
    frame=pd.read_csv(OUT/"ARG_LNB.csv")
    np.testing.assert_array_equal(frame.p,frame.candidate_p)
    for season, part in frame.groupby("season"):
        earlier=frame[frame.season < season]
        prev=earlier[earlier.season==earlier.season.max()]
        before=part.copy(deep=True)
        lo,hi,_=interval(part,prev)
        pd.testing.assert_frame_equal(part,before)
        np.testing.assert_allclose(lo,part.candidate_lo)
        np.testing.assert_allclose(hi,part.candidate_hi)
        for side in [1,-1]:
            np.testing.assert_array_equal((part.total+side*part.margin)/2,(before.total+side*before.margin)/2)
    for code in ("ARG_LNB","KBL","E"):
        rows=pd.read_csv(OUT/(code+".csv"))
        assert rows.event_id.is_unique and rows[["p","candidate_p","lo","candidate_lo"]].notna().all().all()

