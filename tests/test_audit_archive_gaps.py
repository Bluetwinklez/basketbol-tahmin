"""Archive gap audit on small synthetic archives: overlay, grace period, future games, postponements."""
import gzip
import json

import pandas as pd

from bbtahmin.football.data import event_id
from scripts.audit_archive_gaps import gap_rows, run

AS_OF = "2026-12-22"


def game(eid, date, status="scheduled", hg=None, ag=None, league="TR1", season="2025-26", home="alpha", away="beta"):
    return dict(event_id=eid, league=league, season=season, date=date, home=home, away=away,
                home_name=home, away_name=away, home_goals=hg, away_goals=ag, status=status,
                date_precision="day", source_url="https://github.com/openfootball/x",
                captured_at_utc="2026-12-22T00:00:00+00:00", source_kind="community_CC0_not_official")


def overlay_row(eid, date, hg, ag):
    return dict(event_id=eid, league="TR1", season="2025-26", date=date, home="alpha", away="beta",
                home_goals=hg, away_goals=ag, status="final", license="CC-BY-SA-4.0",
                source_kind="wikipedia_CC_BY_SA_independently_checked",
                source_url="https://en.wikipedia.org/wiki/Test_season",
                fixture_verification_url="https://www.espn.com/soccer/game/_/gameId/1",
                attribution="Wikipedia contributors", source_sha256="a" * 64,
                actual_start_utc=f"{date}T17:00:00+00:00", captured_at_utc=f"{date}T23:00:00+00:00")


def write_gz(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(payload).encode()))


def policy_file(tmp_path):
    path = tmp_path / "policy.json"
    path.write_text(json.dumps({"rules": [
        {"sport": "football", "league": "TR1"}, {"sport": "basketball", "league": "NBA"}]}), encoding="utf8")
    return path


def frame(rows):
    return pd.DataFrame(rows)


def test_overlay_closes_gap(tmp_path):
    past = "2025-12-20"
    eid = event_id("TR1", "2025-26", past, "alpha", "beta")
    write_gz(tmp_path / "TR1_2025-26.json.gz", dict(rows=[game(eid, past)]))
    before = run(tmp_path, AS_OF, policy_file(tmp_path))["totals"]
    assert before["missing"] == 1

    write_gz(tmp_path / "licensed_overlays" / "TR1_2025-26.json.gz", dict(rows=[overlay_row(eid, past, 2, 1)]))
    after = run(tmp_path, AS_OF, policy_file(tmp_path))
    assert after["totals"]["missing"] == 0
    assert after["rows"][0]["final"] == 1


def test_grace_period_and_future_games_not_counted():
    rows = frame([
        game("a", "2026-12-15"),  # exactly 7 days past: not more than 7 days
        game("b", "2026-12-14"),  # 8 days past: counted
        game("c", "2026-12-25"),  # future: not counted
    ])
    report = gap_rows(rows, AS_OF, picks={"TR1"})
    assert report[0]["past_games"] == 1
    assert report[0]["missing"] == 1
    assert report[0]["first_missing"] == report[0]["last_missing"] == "2026-12-14"


def test_postponed_and_cancelled_counted_apart():
    rows = frame([
        game("held", "2026-01-10", status="unverified"),
        game("postponed", "2026-01-11", status="postponed"),
        game("cancelled", "2026-01-12", status="cancelled"),
        game("missing", "2026-01-13"),
        game("done", "2026-01-14", status="final", hg=1, ag=0),
    ])
    report = gap_rows(rows, AS_OF, picks=set(), held={"held"})[0]
    assert report["missing"] == 1
    assert report["postponed_or_cancelled"] == 3
    assert report["final"] == 1
    assert report["last_missing"] == "2026-01-13"


def test_held_review_from_registry_counts_apart(tmp_path):
    original = "2026-01-10"
    eid = event_id("TR1", "2025-26", original, "alpha", "beta")
    write_gz(tmp_path / "TR1_2025-26.json.gz", dict(rows=[game(eid, original)]))
    reviews = {"spec": "football-fixture-reviews-v1", "reviews": {eid: dict(
        league="TR1", season="2025-26", home="alpha", away="beta", original_date=original,
        status="postponed_pending_review", rescheduled_start_utc="2026-02-01T15:00:00+00:00",
        postponement_source_url="https://example.org/notice", reschedule_source_url="https://example.org/new",
        checked_at_utc="2026-01-11T10:00:00+00:00", source_url="https://example.org/src")}}
    (tmp_path / "fixture_reviews.json").write_text(json.dumps(reviews), encoding="utf8")
    totals = run(tmp_path, AS_OF, policy_file(tmp_path))["totals"]
    assert totals["missing"] == 0
    assert totals["postponed_or_cancelled"] == 1


def test_pick_list_first_and_marked(tmp_path):
    write_gz(tmp_path / "TR1_2025-26.json.gz", dict(rows=[game("t", "2025-12-20")]))
    write_gz(tmp_path / "IT1_2024-25.json.gz", dict(rows=[game("i", "2025-05-20", league="IT1", season="2024-25")]))
    report = run(tmp_path, AS_OF, policy_file(tmp_path))
    assert report["pick_list_leagues"] == ["TR1"]
    assert [r["league"] for r in report["rows"]] == ["TR1", "IT1"]
    assert report["rows"][0]["pick_list"] is True and report["rows"][1]["pick_list"] is False


def test_markdown_leaves_out_seasons_without_a_gap():
    from scripts.audit_archive_gaps import markdown
    row = dict(league="AA1", season="2025-26", pick_list=True, past_games=2, final=2, missing=0,
               first_missing=None, last_missing=None, postponed_or_cancelled=0)
    gap = dict(row, league="BB1", final=1, missing=1, first_missing="2026-01-01", last_missing="2026-01-01")
    text = markdown(dict(as_of="2026-12-22", cutoff_before="2026-12-15", rows=[row, gap], note="",
                         totals=dict(past_games=4, final=3, missing=1, postponed_or_cancelled=0)))
    assert "BB1" in text and "AA1" not in text
