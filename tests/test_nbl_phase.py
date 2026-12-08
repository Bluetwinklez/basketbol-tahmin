import io
import json

import pandas as pd
import pytest

from bbtahmin.veri import nbl
from bbtahmin.veri.collect import run
from bbtahmin.veri.schema import normalize


def event(event_id, tip, phase=2, name="STATUS_FINAL"):
    final = name == "STATUS_FINAL"
    return dict(
        id=event_id,
        date=tip,
        season=dict(
            year=2027,
            type=phase,
            slug={
                1: "preseason",
                2: "regular-season",
                3: "post-season",
            }.get(phase, "unknown"),
        ),
        competitions=[
            dict(
                status=dict(
                    type=dict(
                        name=name, state="post" if final else "pre", completed=final
                    )
                ),
                neutralSite=False,
                competitors=[
                    dict(
                        homeAway="home",
                        team=dict(displayName="Cairns Taipans"),
                        score="85",
                    ),
                    dict(
                        homeAway="away",
                        team=dict(displayName="Perth Wildcats"),
                        score="82",
                    ),
                ],
            )
        ],
    )


def board(*events):
    return {"leagues": [{"id": "55", "slug": "nbl"}], "events": list(events)}


def source(monkeypatch, replies):
    requested = []

    def open_month(request, timeout):
        month = request.full_url.split("dates=")[-1]
        requested.append(month)
        reply = replies.get(month, board())
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(nbl.urllib.request, "urlopen", open_month)
    return requested


def test_preseason_is_ignored_and_future_months_not_requested(monkeypatch):
    pre = event("401875415", "2026-09-02T07:30Z", 1)
    # A friendly need not have opponents from the NBL team catalog.
    pre["competitions"][0]["competitors"][1]["team"]["displayName"] = (
        "Exhibition Visitor"
    )
    regular = event("401875251", "2026-09-19T09:30Z")
    group = event("401875303", "2026-12-09T08:30Z", name="STATUS_SCHEDULED")
    asked = source(monkeypatch, {"202609": board(pre, regular), "202612": board(group)})
    rows = nbl.espn_topla(2026, 2026, now="2026-12-08T13:47Z")
    assert [(r["mac_id"], r["asama"]) for r in rows] == [("NBL_E401875251", "normal")]
    assert asked == ["202609", "202610", "202611", "202612"]


def test_ladder_counting_cup_and_postseason_keep_distinct_phases(monkeypatch):
    group = event("401875303", "2026-12-09T08:30Z")
    group["competitions"][0]["notes"] = [{"headline": "Ignite Cup"}]
    playoff = event("401800010", "2027-03-12T08:30Z", 3)
    source(monkeypatch, {"202612": board(group), "202703": board(playoff)})
    rows = nbl.espn_topla(2026, 2026, now="2027-04-01T00:00Z")
    assert [(r["mac_id"], r["asama"]) for r in rows] == [
        ("NBL_E401875303", "normal"),
        ("NBL_E401800010", "playoff"),
    ]


@pytest.mark.parametrize(
    "reply",
    [
        OSError("timeout"),
        {"leagues": [{"id": "55", "slug": "nbl"}]},
        {"leagues": [{"id": "46", "slug": "nba"}], "events": []},
        board(event("99", "2026-10-01T08:30Z", 8)),
    ],
)
def test_bad_month_never_returns_partial_result(monkeypatch, reply):
    source(
        monkeypatch,
        {"202609": board(event("401875251", "2026-09-19T09:30Z")), "202610": reply},
    )
    with pytest.raises(nbl.NBLSourceError, match="202610"):
        nbl.espn_topla(2026, 2026, now="2026-10-10T08:30Z")


def test_repeat_event_from_two_months_fails_closed(monkeypatch):
    regular = event("401875251", "2026-09-30T09:30Z")
    source(monkeypatch, {"202609": board(regular), "202610": board(regular)})
    with pytest.raises(nbl.NBLSourceError, match="tekrarlı"):
        nbl.espn_topla(2026, 2026, now="2026-10-10T08:30Z")


def test_collect_preserves_last_known_nbl_when_any_board_fails(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    original = normalize(
        [
            dict(
                mac_id="NBL_E401875251",
                lig="NBL",
                sezon="2026-27",
                tarih_utc="2026-09-19T09:30Z",
                ev="MEL",
                dep="ADL",
                ev_skor=95,
                dep_skor=97,
                asama="normal",
                kaynak="espn",
            )
        ]
    )
    original.to_parquet("data/maclar.parquet", index=False)
    source(
        monkeypatch,
        {
            "202609": board(event("401875261", "2026-09-22T09:30Z")),
            "202610": OSError("timeout"),
        },
    )
    monkeypatch.setattr(
        nbl,
        "topla",
        lambda: (normalize(nbl.espn_topla(2026, 2026, now="2026-10-10T08:30Z")), {}),
    )
    collected = run(leagues=("NBL",))
    pd.testing.assert_frame_equal(collected, original)
    evidence = json.loads(
        (tmp_path / "docs/kanit/toplama.json").read_text(encoding="utf8")
    )
    assert evidence["sources"][0]["status"] == "error"
    assert "202610" in evidence["sources"][0]["error"]


def test_known_cup_championship_does_not_become_league_playoff():
    final = event("401858632", "2026-02-22T05:30Z", 3)
    final["season"]["year"] = 2026
    h, a = final["competitions"][0]["competitors"]
    h.update(team={"displayName": "Adelaide 36ers"}, score="107")
    a.update(team={"displayName": "New Zealand Breakers"}, score="111")
    clock = pd.Timestamp("2026-04-05T00:00Z")
    assert nbl._espn_month(board(final), 2025, "202602", clock, set()) == []
    a["score"] = "110"
    with pytest.raises(ValueError, match="final kimliği"):
        nbl._espn_month(board(final), 2025, "202602", clock, set())


def test_empty_scheduled_month_is_not_valid_but_quiet_month_is():
    snapshot = board()
    snapshot["leagues"][0]["calendar"] = ["2026-12-09T08:00Z"]
    clock = pd.Timestamp("2027-05-01T00:00Z")
    with pytest.raises(ValueError, match="skor tablosu boş"):
        nbl._espn_month(snapshot, 2026, "202612", clock, set())
    assert nbl._espn_month(snapshot, 2026, "202705", clock, set()) == []



def test_espn_month_rolls_over_at_eastern_midnight():
    game = event("401470518", "2023-01-01T03:00Z")
    game["season"]["year"] = 2023
    clock = pd.Timestamp("2026-12-08T13:47Z")
    rows = nbl._espn_month(board(game), 2022, "202212", clock, set())
    assert rows[0]["tarih_utc"] == "2023-01-01T03:00Z"
    with pytest.raises(ValueError, match="maç zamanı"):
        nbl._espn_month(board(game), 2022, "202301", clock, set())
