import gzip
import json
from pathlib import Path
import subprocess
import sys

import pytest

from bbtahmin.shadow import checksum, forecast_path
from scripts.report_ligue1_coverage import run

CLOCK = "2026-12-03T13:00:00Z"
EXPERIMENT = "e" * 64


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def archive(event, **changes):
    return dict({
        "event_id": event, "league": "FR1", "season": "2026-27", "date": "2026-12-04",
        "home": "home", "away": "away", "status": "scheduled",
        "source_url": "https://example.org/archive",
        "captured_at_utc": "2026-12-03T12:00:00Z",
    }, **changes)


def archives(root, *rows):
    path = root / "data/football/FR1_2026-27.json.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps({"rows": rows}).encode()))


def observation(event, provider="1", **changes):
    return dict({
        "event_id": event, "provider_event_id": provider, "season_year": 2026,
        "league": "FR1", "home": "home", "away": "away", "status": "scheduled",
        "start_utc": "2026-12-04T19:45:00Z", "captured_at": "2026-12-03T12:00:00Z",
        "source_url": f"https://www.espn.com/soccer/game/_/gameId/{provider}",
    }, **changes)


def check(fact, status="confirmed"):
    return dict(event_id=fact["event_id"], status=status, observation=fact)


def confirmations(root, reviews=(), errors=(), checked_at="2026-12-03T12:01:00Z"):
    write(root / "data/football_fixture_checks/latest.json", dict(
        spec="football-fixture-confirmation-v1", checked_at_utc=checked_at, reviews=list(reviews), errors=list(errors),
    ))


def published(root, *, day="2026-12-03", pending=0, settled=(), rejected=(), skipped=()):
    write(root / "data/ligue1_davidson_shadow/latest.json", dict(
        spec="ligue1-davidson-shadow-report-v1", checked_at_utc=f"{day}T12:20:00Z",
        training_cutoff_utc_exclusive=f"{day}T00:00:00Z",
        experiment_id=EXPERIMENT, skipped=list(skipped), verified_pairs=pending + len(settled) // 2,
        experiments=[dict(
            active_experiment=True, experiment_id=EXPERIMENT, checked_at_utc=f"{day}T12:20:00Z",
            settled_games=len(settled) // 2, pending=pending, rows=list(settled), rejected=list(rejected),
        )],
    ))


def frozen(root, fact, *, corrupted=False):
    freeze = "2026-12-03T12:10:00Z"
    pair = dict(
        spec="paired-forward-forecast-v1", experiment_id=EXPERIMENT, fixture=fact, recorded_at_utc=freeze,
        predictions={variant: dict(
            league="FR1", home=fact["home"], away=fact["away"], model=model,
            class_labels=["home", "draw", "away"], probabilities=[.5, .25, .25], eligible=False,
            information_cutoff_utc=freeze, training_cutoff_utc_exclusive="2026-12-03T00:00:00Z",
        ) for variant, model in (("reference", "football-opponent-v1"), ("candidate", "davidson-elo-v1"))},
    )
    digest = checksum(pair)
    directory = root / "data/ligue1_davidson_shadow/experiments" / EXPERIMENT
    path = forecast_path(directory, fact)
    write(path, dict(pair, sha256="0" * 64 if corrupted else digest))
    return path, digest


def fixture(report, event):
    return next(row for row in report["fixtures"] if row["fixture_key"] == event)


def test_daily_boundaries_alias_and_deduplicated_offsets(tmp_path):
    archives(tmp_path, archive("native", event_aliases=["original"]), archive("last"),
             archive("after", date="2026-12-05"), archive("date-only"))
    entries = [
        check(observation("original", "10", start_utc="2026-12-04T00:00:00Z")),
        check(observation("native", "10", start_utc="2026-12-04T03:00:00+03:00")),
        check(observation("last", "20", start_utc="2026-12-04T23:59:59Z")),
        check(observation("after", "30", start_utc="2026-12-05T00:00:00Z")),
    ]
    confirmations(tmp_path, entries)
    result = run(tmp_path, "2026-12-03T16:00:00+03:00")
    assert (result["window_start_utc"], result["window_end_utc"]) == (
        "2026-12-04T00:00:00+00:00", "2026-12-05T00:00:00+00:00")
    assert result["counts_by_window"] == {"inside": 2, "outside": 1, "unknown": 1}
    assert sum(result["counts_by_status"].values()) == len(result["fixtures"]) == 4
    assert fixture(result, "native")["provider_event_id"] == "10"
    assert fixture(result, "after")["status"] == "outside_window"
    assert fixture(result, "date-only")["kickoff_utc"] is None
    confirmations(tmp_path, reversed(entries))
    assert run(tmp_path, CLOCK) == result


def test_conflicting_provider_or_ambiguous_confirmation(tmp_path):
    archives(tmp_path, archive("first"), archive("collision", away="other"), archive("ambiguous"))
    confirmations(tmp_path, [
        check(observation("first")), check(observation("collision", away="other")),
        dict(status="ambiguous", event_id="ambiguous"),
    ])
    result = run(tmp_path, CLOCK)
    assert result["counts_by_status"] == {"identity_conflict": 3}
    for row in result["fixtures"]:
        assert row["window_membership"] == "unknown"
        assert row["kickoff_utc"] is None and row["provider_event_id"] is None


def test_bad_provenance_and_unmatched_observation_stay_visible(tmp_path):
    confirmations(tmp_path, [
        check(observation("unmatched", "1")),
        check(observation("wrong-source", "2", source_url="https://example.org/wrong")),
    ])
    result = run(tmp_path, CLOCK)
    assert fixture(result, "unmatched")["reason_code"] == "archive_missing"
    invalid = fixture(result, "wrong-source")
    assert invalid["status"] == "identity_conflict" and invalid["forecast_sha256"] is None


def test_missing_stale_and_partial_sources_are_distinct(tmp_path):
    archives(tmp_path, archive("a"), archive("b", date="2026-12-05"))
    assert run(tmp_path, CLOCK)["source_state"] == "unknown"
    confirmations(tmp_path, [check(observation("a", captured_at="2026-12-02T12:00:00Z"))],
                  checked_at="2026-12-02T12:01:00Z")
    old = run(tmp_path, CLOCK)
    assert old["source_state"] == "stale"
    assert fixture(old, "a")["status"] == "confirmation_stale"
    confirmations(tmp_path, errors=[
        dict(league="FR1", date="20261204", reason="Fixture page unavailable"),
        dict(league="EN1", date="20261205", reason="Different league"),
    ])
    partial = run(tmp_path, CLOCK)
    assert partial["source_state"] == "partial"
    assert fixture(partial, "a")["status"] == "source_error"
    assert fixture(partial, "b")["status"] == "confirmation_missing"


def test_publication_state_and_history_use_visible_run_only(tmp_path):
    archives(tmp_path, archive("a"))
    confirmations(tmp_path, [check(observation("a"))])
    assert run(tmp_path, CLOCK)["run_state"] == "unknown"
    published(tmp_path, day="2026-12-02", skipped=[dict(event_id="a", reason="home: no prior completed history")])
    old = run(tmp_path, CLOCK)
    assert old["run_state"] == "not_published"
    assert fixture(old, "a")["status"] == "unknown"
    published(tmp_path, skipped=[dict(event_id="a", reason="home: 1 unresolved past fixtures; refresh/review required")])
    today = run(tmp_path, CLOCK)
    assert today["run_state"] == "published"
    assert fixture(today, "a")["status"] == "history_blocked"
    older = run(tmp_path, "2026-12-03T11:00:00Z")
    assert (older["run_state"], older["source_state"], older["fixtures"]) == ("unknown", "unknown", [])


def test_native_pair_review_damage_and_settlement(tmp_path):
    fact = observation("a")
    archives(tmp_path, archive("a"))
    confirmations(tmp_path, [check(fact)])
    path, digest = frozen(tmp_path, fact)
    original = path.read_bytes()
    published(tmp_path, pending=1)
    row = fixture(run(tmp_path, CLOCK), "a")
    assert row["status"] == "pair_pending_final" and row["forecast_sha256"] == digest
    published(tmp_path, day="2026-12-05", settled=[
        dict(league="FR1", event_id="a", record_sha256=digest, variant=variant)
        for variant in ("reference", "candidate")
    ])
    assert fixture(run(tmp_path, "2026-12-05T13:00:00Z"), "a")["status"] == "pair_settled"
    published(tmp_path, pending=1, rejected=[dict(event_id="a", reason="Kickoff moved")])
    assert fixture(run(tmp_path, CLOCK), "a")["status"] == "fixture_under_review"
    assert path.read_bytes() == original
    frozen(tmp_path, fact, corrupted=True)
    invalid = fixture(run(tmp_path, CLOCK), "a")
    assert invalid["status"] == "identity_conflict" and invalid["forecast_sha256"] is None


@pytest.mark.parametrize(("reason", "status", "code"), [
    ("home: fewer than 10 prior matches; away: missing venue history; league prior used",
     "history_blocked", "published_history_block"),
    ("home: 1 unresolved past fixtures; refresh/review required; away: no prior completed history",
     "history_blocked", "published_history_block"),
    ("home: fewer than 10 prior matches; source: incomplete fixture data", "unknown", "published_skip"),
    ("Unique archived fixture and fresh independent confirmation required", "unknown", "published_skip"),
    ("Fixture confirmation expired before freeze", "confirmation_stale", "published_confirmation_expired"),
    ("Previously frozen fixture changed", "identity_conflict", "published_fixture_changed"),
])
def test_published_skip_reason_uses_known_messages_without_guessing(tmp_path, reason, status, code):
    archives(tmp_path, archive("current", event_aliases=["old"]))
    confirmations(tmp_path, [check(observation("current"))])
    published(tmp_path, skipped=[dict(event_id="old", reason=reason)])
    result = fixture(run(tmp_path, CLOCK), "current")
    assert (result["status"], result["reason_code"], result["published_skip_reasons"]) == (status, code, [reason])
    if status == "identity_conflict":
        assert result["provider_event_id"] is result["kickoff_utc"] is None


def test_skip_reason_remains_visible_with_newer_stale_confirmation(tmp_path):
    archives(tmp_path, archive("a"))
    confirmations(tmp_path, [check(observation("a", captured_at="2026-12-02T12:00:00Z"))])
    reason = "Fixture confirmation incomplete or fixture under review"
    published(tmp_path, skipped=[dict(event_id="a", reason=reason)])
    result = fixture(run(tmp_path, CLOCK), "a")
    assert result["status"] == "confirmation_stale"
    assert result["published_skip_reasons"] == [reason]


def test_aggregate_pending_does_not_label_a_pair_when_snapshot_is_incomplete(tmp_path):
    fact = observation("a")
    archives(tmp_path, archive("a"))
    confirmations(tmp_path, [check(fact)])
    _, digest = frozen(tmp_path, fact)
    published(tmp_path, pending=2)
    assert fixture(run(tmp_path, CLOCK), "a")["status"] == "pair_verified"
    published(tmp_path, pending=0, settled=[
        dict(league="FR1", event_id="a", record_sha256=digest, variant=variant)
        for variant in ("reference", "candidate")
    ])
    assert fixture(run(tmp_path, CLOCK), "a")["status"] == "pair_verified"


def test_rescheduled_frozen_match_is_not_shown_as_verified(tmp_path):
    archives(tmp_path, archive("match"))
    frozen(tmp_path, observation("match"))
    confirmations(tmp_path, [check(observation("match", start_utc="2026-12-05T02:00:00Z"), "date_conflict")])
    published(tmp_path, pending=1)
    assert fixture(run(tmp_path, CLOCK), "match")["status"] == "identity_conflict"


def test_postponed_confirmation_and_registry_review_are_not_ready(tmp_path):
    archives(tmp_path, archive("postponed"), archive("under-review"))
    confirmations(tmp_path, [
        check(observation("postponed", "1", status="postponed")),
        check(observation("under-review", "2")),
    ])
    write(tmp_path / "data/football/fixture_reviews.json", dict(reviews={
        "under-review": dict(checked_at_utc="2026-12-03T12:00:00Z",
                             status="quarantined_date_conflict", note="Kickoff date requires review"),
    }))
    result = run(tmp_path, CLOCK)
    assert fixture(result, "postponed")["reason_code"] == "fixture_not_scheduled"
    assert fixture(result, "under-review")["reason_code"] == "review_registry"


def test_kickoff_audit_counts_available_missing_and_mismatched_evidence(tmp_path):
    rows = []
    facts = {}
    for event, provider, home_goals in (("confirmed", "1", 2), ("mismatch", "2", 3), ("missing", "3", None)):
        match = archive(event, date="2026-12-02")
        rows.append(dict(fixture=match, status="publisher_final", recorded_at_utc="2026-12-01T14:00:00Z",
                         result=dict(actual_home=2, actual_away=1)))
        if home_goals is not None:
            facts[f"FR1:{provider}"] = [observation(
                event, provider, status="final", start_utc="2026-12-02T20:00:00Z",
                captured_at="2026-12-02T22:00:00Z", home_score=home_goals, away_score=1)]
    write(tmp_path / "data/football_ledger/latest.json",
          dict(spec="football-daily-v1", checked_at_utc=CLOCK, forecasts=rows))
    write(tmp_path / "data/football_fixture_checks/settlement_finals.json",
          dict(spec="football-settlement-evidence-v1", fixtures=facts))
    assert run(tmp_path, CLOCK)["kickoff_audit"]["by_league"]["FR1"] == {
        "missing_verified_kickoff": 3, "matching_independent_final": 1,
        "no_independent_final": 1, "evidence_needs_review": 1,
    }


def test_cli_is_read_only_and_refuses_overwrite(tmp_path):
    archives(tmp_path, archive("a"))
    confirmations(tmp_path, [check(observation("a"))])
    originals = {p: p.read_bytes() for p in (tmp_path / "data").rglob("*") if p.is_file()}
    output = tmp_path / "out.json"
    command = [sys.executable, "-m", "scripts.report_ligue1_coverage", "--root", str(tmp_path),
               "--as-of", CLOCK, "--output", str(output)]
    assert subprocess.run(command, capture_output=True).returncode == 0
    assert json.loads(output.read_bytes()) == run(tmp_path, CLOCK)
    assert subprocess.run(command, capture_output=True).returncode == 1
    assert all(p.read_bytes() == content for p, content in originals.items())


def test_ui_example_has_three_distinct_fixture_states():
    example = Path(__file__).parent / "fixtures" / "ligue1-coverage-v1.json"
    report = json.loads(example.read_bytes())
    schema = json.loads((Path(__file__).parents[1] / "docs/ligue1-coverage.schema.json").read_bytes())
    assert set(schema["required"]) <= report.keys()
    fixture_schema = schema["$defs"]["fixture"]
    assert report["synthetic"] and report["spec"] == "ligue1-coverage-v1"
    assert report["counts_by_status"] == dict.fromkeys(
        ("pair_pending_final", "confirmation_missing", "identity_conflict"), 1)
    assert len({row["fixture_key"] for row in report["fixtures"]}) == 3
    assert sum(report["counts_by_window"].values()) == len(report["fixtures"])
    for row in report["fixtures"]:
        assert set(fixture_schema["required"]) <= row.keys()
        assert row["status"] in fixture_schema["properties"]["status"]["enum"]
        assert isinstance(row["published_skip_reasons"], list)
