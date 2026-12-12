import hashlib
from copy import deepcopy

import pytest

from scripts import audit_football_lineup_cutoff as pilot


def setup(root):
    raw = b"test-only official lineup capture"
    digest = hashlib.sha256(raw).hexdigest()
    path = root / (digest+".evidence")
    path.write_bytes(raw)
    fixture = dict(league="EN1", fixture_id="match-1", home="Synthetic Home", away="Synthetic Away",
                   source_url="https://www.premierleague.com/en/match/match-1/lineups",
                   enrolled_at_utc="2026-12-12T12:00:00Z", kickoff_utc="2026-12-12T17:00:00Z")
    row = dict(fixture, state="confirmed_pregame", capture_utc="2026-12-12T16:30:00Z",
               snapshot_sha256=digest, home_starters=[f"h{n}" for n in range(11)],
               away_starters=[f"a{n}" for n in range(11)])
    return fixture, row, path


def run(f, r, tmp_path, as_of="2026-12-12T16:31:00Z"):
    return pilot.audit(f, r, tmp_path, pilot.utc(as_of))


def test_inclusive_cutoff_and_no_missing_fixture_removed(tmp_path):
    f, row, _ = setup(tmp_path)
    other = dict(f, fixture_id="match-2")
    got = run([f, other], [row], tmp_path)
    assert got["by_league"]["EN1"] == dict(fixtures=2, available=1, missing=1, pending=0)
    assert got["rows"][0]["capture_utc"] == row["capture_utc"]
    assert run([f], [], tmp_path, "2026-12-12T16:29:59Z")["rows"][0]["status"] == "pending"


@pytest.mark.parametrize(("field","value","reason"), [
    ("capture_utc","2026-12-12T16:30:01Z","late"),
    ("capture_utc","2026-12-12T16:20:00","invalid_clock"),
    ("capture_utc","2026-12-12T16:41:00Z","outside_observation_window"),
    ("state","predicted","not_confirmed"),
    ("home","Synthetic Away","wrong_team_order_or_source"),
    ("kickoff_utc","2026-12-12T17:05:00Z","kickoff_conflict"),
    ("away_starters",["x"]*11,"incomplete_or_duplicate_starters"),
    ("home_starters",[f"a{n}" for n in range(11)],"incomplete_or_duplicate_starters"),
    ("snapshot_sha256","../a","invalid_snapshot_sha256"),
])
def test_bad_evidence_is_not_coverage(tmp_path, field, value, reason):
    f, row, _ = setup(tmp_path)
    row[field] = value
    got = run([f], [row], tmp_path)["rows"][0]
    assert got["status"] == "missing"
    assert got["observation_statuses"] == {reason: 1}


def test_capture_is_append_only_in_analysis_and_conflicting_clock_is_held(tmp_path):
    f, row, _ = setup(tmp_path)
    before = dict(row, capture_utc="2026-12-12T16:26:00Z")
    different = deepcopy(row)
    different["home_starters"][-1] = "h12"
    got = run([f], [before, different], tmp_path)["rows"][0]
    assert got["capture_utc"] == before["capture_utc"] and got["changed_later"]
    different["capture_utc"] = before["capture_utc"]
    got = run([f], [before, different], tmp_path)["rows"][0]
    assert got["status"] == "missing" and got["observation_statuses"]["ambiguous_first_capture"] == 1


def test_changed_bytes_and_out_of_cohort_fixtures_are_distinct(tmp_path):
    f, row, path = setup(tmp_path)
    path.write_bytes(b"different")
    assert run([f], [row], tmp_path)["rows"][0]["observation_statuses"] == {"snapshot_missing_or_changed": 1}
    with pytest.raises(ValueError, match="Duplicate"):
        run([f, f], [row], tmp_path)
    with pytest.raises(ValueError, match="not in"):
        run([f], [dict(row, fixture_id="match-2")], tmp_path)
    with pytest.raises(ValueError, match="official fixture"):
        run([dict(f, source_url="https://www.premierleague.com.example.org/foo")], [row], tmp_path)
