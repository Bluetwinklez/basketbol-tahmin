"""July 2020 games of 2019-20 reached the archive as July 2019 (docs/football.md)."""
import gzip
import json

import pytest

from bbtahmin.football.data import correct_dates, load, parse_turkey, row
from bbtahmin.football.storage import save

CAPTURED = "2026-12-22T00:00:00+00:00"
# Leagues where one home and away pairing is played once a season, with no playoff repeat in the archive.
ONCE_A_SEASON = ("DE1", "DE2", "ES1", "ES2", "FR1", "FR2", "IT1", "NL1", "PT1", "TR1", "TR2", "EN1")


def stored(day, goals=(1, 0), code="EN1"):
    """A row as an earlier import stored it, without the correction."""
    item = row(code, "2019-20", "2020-07-04", "A", "B", list(goals), "u", CAPTURED)
    return dict(item, date=day, event_id=f"{code}_stored_{day}")


def test_new_imports_and_the_turkish_year_rule_give_2020():
    for code in ("AT1", "EN1", "EN2", "TR1"):
        assert row(code, "2019-20", "2019-07-04", "A", "B", [1, 0], "u", CAPTURED)["date"] == "2020-07-04"
    text = "= Süper Lig 2019/20\n  Fri Aug 16 2019\n    A  v B  1-0\n  Fri Jul 3\n    C  v D  2-0\n"
    assert [r["date"] for r in parse_turkey(text, "2019-20", "u", CAPTURED)] == ["2019-08-16", "2020-07-03"]


def test_real_season_openings_keep_their_dates():
    for code, season, day in (("AT1", "2019-20", "2019-07-26"), ("EN2", "2019-20", "2019-08-02"),
                              ("EN2", "2018-19", "2018-07-28"), ("MX2", "2022-23", "2022-06-24")):
        assert row(code, season, day, "A", "B", [1, 0], "u", CAPTURED)["date"] == day


def test_stored_copy_of_a_correctly_dated_game_is_dropped():
    good = row("EN1", "2019-20", "2020-07-04", "A", "B", [1, 0], "u", CAPTURED)
    assert correct_dates([stored("2019-07-04"), good]) == [good]
    assert correct_dates([stored("2019-07-04")])[0]["event_id"] == good["event_id"]
    with pytest.raises(ValueError, match="Conflicting scores"):
        correct_dates([stored("2019-07-04", goals=(0, 3)), good])


def test_refresh_over_a_misdated_snapshot_keeps_one_corrected_game(tmp_path):
    target = tmp_path / "EN1_2019-20.json.gz"
    target.write_bytes(gzip.compress(json.dumps(dict(rows=[stored("2019-07-04")])).encode()))
    fresh = row("EN1", "2019-20", "2019-07-04", "A", "B", [1, 0], "u", CAPTURED)
    save([fresh], "EN1", "2019-20", tmp_path)
    saved = json.loads(gzip.decompress(target.read_bytes()))["rows"]
    assert [(r["date"], r["event_id"]) for r in saved] == [("2020-07-04", fresh["event_id"])]


def test_archive_dates_lie_in_their_season_and_pairings_are_not_repeated():
    frame = load()
    two_year = frame[frame.season.str.len() > 4]
    year = two_year.season.str[:4].astype(int)
    opens = two_year.league.map({"MX2": "-06-15"}).fillna("-07-15")
    outside = two_year[(two_year.date < year.astype(str) + opens)
                       | (two_year.date > (year + 1).astype(str) + "-08-31")]
    assert outside.empty, outside[["league", "season", "date"]].to_string()
    calendar = frame[frame.season.str.len() == 4]
    pandemic = (calendar.league == "BR2") & (calendar.season == "2020") & calendar.date.between("2021-01-01", "2021-01-29")
    assert calendar[(calendar.date.str[:4] != calendar.season) & ~pandemic].empty
    once = frame[frame.league.isin(ONCE_A_SEASON)]
    assert not once.duplicated(["league", "season", "home", "away"]).any()
    counts = frame[frame.season == "2019-20"].groupby("league").size()
    assert counts[["AT1", "EN1", "EN2", "TR1"]].tolist() == [195, 380, 552, 306]
