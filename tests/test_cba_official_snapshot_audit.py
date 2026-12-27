from copy import deepcopy
from datetime import datetime

import pytest

from scripts.audit_cba_official_snapshot import audit, duplicate_free


def sample():
    clubs = [{"official_team_id": str(i), "proposed_repository_team_id": f"CBA_{i}"} for i in range(1, 21)]
    game = {
        "schedule_id": "1001",
        "phase": "regular_season",
        "tip_utc": "2026-12-08T16:15:00Z",  # December 9 locally
        "home_team_id": "1",
        "away_team_id": "2",
        "observed_status": "final",
        "home_score": 81,
        "away_score": 80,
    }
    snapshot = {"recorded_at_utc": "2026-12-09T10:00:00Z", "clubs": clubs, "games": [game]}
    catalog = {club["proposed_repository_team_id"] for club in clubs}
    return snapshot, catalog


def archive_row():
    return {
        "tarih_utc": datetime.fromisoformat("2026-12-09T00:00:00Z"),
        "sezon": "2026-27",
        "date_precision": "day",
        "ev": "CBA_1",
        "dep": "CBA_2",
        "ev_skor": 81,
        "dep_skor": 80,
    }


def test_gap_and_existing_are_distinct_and_read_only():
    snapshot, catalog = sample()
    original = deepcopy(snapshot)
    [gap] = audit(snapshot, [], catalog)["missing_finals"]
    assert gap == {"schedule_id": "1001", "date_china": "2026-12-09"}
    record = archive_row()
    assert audit(snapshot, [record], catalog)["confirmed_existing"] == [gap]
    assert snapshot == original and record == archive_row()


def test_archive_precise_time_uses_shanghai_day():
    snapshot, catalog = sample()
    row = dict(archive_row(), tarih_utc=datetime.fromisoformat("2026-12-08T16:15:00Z"), date_precision="minute")
    assert audit(snapshot, [row], catalog)["confirmed_existing"]


@pytest.mark.parametrize("kind", ["score", "sides", "duplicate"])
def test_conflicting_archive_never_becomes_gap(kind):
    snapshot, catalog = sample()
    row = archive_row()
    rows = [row]
    if kind == "score":
        row["ev_skor"] = 83
    elif kind == "sides":
        row["ev"], row["dep"] = row["dep"], row["ev"]
        row["ev_skor"], row["dep_skor"] = row["dep_skor"], row["ev_skor"]
    else:
        rows.append(dict(row))
    result = audit(snapshot, rows, catalog)
    assert result["archive_conflicts"] and not result["missing_finals"]


def test_future_control_cannot_become_final():
    snapshot, catalog = sample()
    snapshot["recorded_at_utc"] = "2026-12-08T16:00:00Z"
    game = snapshot["games"][0]
    with pytest.raises(ValueError, match="after-tip"):
        audit(snapshot, [], catalog)
    game.update(observed_status="scheduled", home_score=None, away_score=None)
    assert audit(snapshot, [], catalog)["scheduled_controls"]
    assert audit(snapshot, [archive_row()], catalog)["archive_conflicts"]


@pytest.mark.parametrize("update", [
    {"phase": "club_cup"},
    {"tip_utc": "2026-12-08T16:15:00"},
    {"tip_utc": "2026-10-10T16:15:00Z"},
    {"home_score": True},
    {"home_score": -1},
    {"home_score": 80},
    {"away_score": None},
    {"away_team_id": "1"},
    {"away_team_id": "999"},
    {"schedule_id": 1001},
])
def test_invalid_game_refused(update):
    snapshot, catalog = sample()
    snapshot["games"][0].update(update)
    with pytest.raises(ValueError):
        audit(snapshot, [], catalog)


def test_duplicate_official_id_and_same_day_pair_refused():
    snapshot, catalog = sample()
    game = snapshot["games"][0]
    snapshot["games"].append(dict(game))
    with pytest.raises(ValueError, match="duplicate official schedule ID"):
        audit(snapshot, [], catalog)
    snapshot["games"][1]["schedule_id"] = "1002"
    with pytest.raises(ValueError, match="ambiguous repeated team pair"):
        audit(snapshot, [], catalog)


@pytest.mark.parametrize("problem", ["incomplete", "same_local_id", "same_official_id"])
def test_invalid_club_mapping_refused(problem):
    snapshot, catalog = sample()
    if problem == "incomplete":
        snapshot["clubs"].pop()
    if problem == "same_local_id":
        snapshot["clubs"][0]["proposed_repository_team_id"] = "CBA_2"
    if problem == "same_official_id":
        snapshot["clubs"][0]["official_team_id"] = "2"
    with pytest.raises(ValueError, match="club"):
        audit(snapshot, [], catalog)


def test_duplicate_json_refused():
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        duplicate_free([("home_score", 80), ("home_score", 81)])


def test_main_reads_parquet_and_never_writes(tmp_path, capsys):
    import json

    import pyarrow as pa
    import pyarrow.parquet as pq

    from scripts.audit_cba_official_snapshot import main

    snapshot, catalog = sample()
    paths = [tmp_path / f for f in ("input.json", "archive.parquet", "catalog.json")]
    paths[0].write_text(json.dumps(snapshot), encoding="utf-8")
    pq.write_table(pa.Table.from_pylist([archive_row()]), paths[1])
    paths[2].write_text(json.dumps(dict.fromkeys(catalog)), encoding="utf-8")
    before = {p: p.read_bytes() for p in paths}
    args = [value for key, path in zip(("--snapshot", "--archive", "--catalog"), paths) for value in (key, str(path))]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["confirmed_existing"][0]["schedule_id"] == "1001"
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == before
