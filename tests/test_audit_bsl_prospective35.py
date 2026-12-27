import pytest
from scripts.audit_bsl_prospective35 import reconcile, earliest
from bbtahmin.veri.turkey import BEIN_IDS


def inputs():
    keys = list(BEIN_IDS)
    matches, raw = [], []
    for i in range(8):
        h, a = keys[2 * i : 2 * i + 2]
        matches.append(
            dict(
                tbf_id=str(i),
                match_code=str(i),
                home="TR_BSL_" + str(BEIN_IDS[h]),
                away="TR_BSL_" + str(BEIN_IDS[a]),
                local_time=None,
            )
        )
        raw.append(
            dict(
                id=100 + i,
                round=16,
                league=dict(id=393, sportId=23),
                stage=dict(id=59192, name="Regular Season"),
                homeTeam=dict(id=h, name=str(h)),
                awayTeam=dict(id=a, name=str(a)),
                matchDate="2027-01-16T15:00:00",
                liteMatchStatus="preMatch",
            )
        )
    return dict(round=16, observed_at="2026-12-27T04:00:00Z", matches=matches), raw


def test_placeholder_not_a_confirmed_tip():
    o, r = inputs()
    rows = reconcile(o, r, "2026-12-27T04:00:01Z", {})
    assert len(rows) == 8
    assert all(
        x["start_utc"] is None
        and x["publisher_start_utc"] == "2027-01-16T15:00:00+00:00"
        for x in rows
    )
    assert earliest(rows[0], []) is None


def test_confirmed_tip_and_conflicting_time():
    o, r = inputs()
    o["matches"][0]["local_time"] = "2027-01-16T18:00:00"
    assert (
        reconcile(o, r, "2026-12-27T04:00:01Z", {})[0]["start_utc"]
        == "2027-01-16T15:00:00+00:00"
    )
    o["matches"][0]["local_time"] = "2027-01-16T19:00:00"
    with pytest.raises(ValueError, match="tip mismatch"):
        reconcile(o, r, "2026-12-27T04:00:01Z", {})


def test_duplicate_fixture_refused():
    o, r = inputs()
    o["matches"][1]["tbf_id"] = o["matches"][0]["tbf_id"]
    with pytest.raises(ValueError, match="duplicate"):
        reconcile(o, r, "2026-12-27T04:00:01Z", {})


def test_wrong_round_refused():
    o, r = inputs()
    r[1]["round"] = 17
    with pytest.raises(ValueError, match="wrong publisher"):
        reconcile(o, r, "2026-12-27T04:00:01Z", {})
