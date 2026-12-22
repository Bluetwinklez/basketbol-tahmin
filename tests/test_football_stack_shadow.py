import json
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin.football.daily import digest
from scripts import run_football_stack_shadow as shadow

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-24T07:00:00+00:00"
KICKOFF = "2026-12-26T15:00:00+00:00"


def forecast(event="EN1_x", start=KICKOFF, date="2026-12-26", home="a", away="b", **changes):
    fixture = dict(event_id=event, league="EN1", season="2026-27", date=date, home=home, away=away)
    if start:
        fixture["verified_start_utc"] = start
    prediction = dict(model="football-opponent-v1", league="EN1", home=home, away=away,
                      probabilities=dict(home=.5, draw=.3, away=.2), training_cutoff_exclusive="2026-12-22")
    payload = dict(spec="football-prospective-v1", recorded_at_utc="2026-12-22T07:00:00+00:00", fixture=fixture,
                   prediction=dict(prediction, **changes))
    return dict(payload, payload_sha256=digest(payload))


def history():
    rows = [dict(event_id=f"EN1_{i}", league="EN1", season="2026-27", date=day, home=home, away=away,
                 home_goals=2, away_goals=0, status="final")
            for i, (day, home, away) in enumerate([("2026-12-10", "a", "c"), ("2026-12-15", "c", "b"),
                                                   ("2026-12-23", "b", "a")])]
    return pd.DataFrame(rows)


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(shadow, "load", lambda root: history())
    root, output = tmp_path / "root", tmp_path / "out"

    def write(records, finals=(), review=(), checked="2027-02-01T00:00:00+00:00"):
        folder = root / "data/football_ledger/forecasts"
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        for record in records:
            event = record["fixture"]["event_id"]
            (folder / f"{event}.json").write_text(json.dumps(record), encoding="utf-8")
            score = dict(finals).get(event)
            rows.append(dict(fixture=record["fixture"], prediction=record["prediction"],
                             recorded_at_utc=record["recorded_at_utc"], fixture_review=event in review or None,
                             status="publisher_final" if score else "pending",
                             result=score and dict(actual_home=score[0], actual_away=score[1])))
        (root / "data/football_ledger/latest.json").write_text(json.dumps(
            dict(spec="football-daily-v1", checked_at_utc=checked, forecasts=rows)), encoding="utf-8")
    return write, output, lambda now=NOW, **options: shadow.run(output, root=root, now=now, **options)


def test_pair_copies_the_frozen_base_and_the_first_record_wins(world):
    write, output, run = world
    record = forecast()
    write([record])
    assert run()["new_pairs"] == 1
    path = output / "forecasts/EN1_x.json"
    first, pair = path.read_bytes(), json.loads(path.read_text(encoding="utf-8"))
    assert pair["base"]["probabilities"] == record["prediction"]["probabilities"]
    assert pair["hashes"]["base_payload_sha256"] == record["payload_sha256"]
    assert sum(pair["stack"]["probabilities"].values()) == pytest.approx(1)
    assert pair["stack"]["ratings_cutoff_exclusive"] == "2026-12-22"
    assert pair["stack"]["features"]["rest_home"] == 3  # The game of 23 December counts by date only.
    again = run("2026-12-25T07:00:00+00:00")
    assert (again["new_pairs"], again["reused_pairs"]) == (0, 1) and path.read_bytes() == first


@pytest.mark.parametrize("start,date,now,frozen", [
    (KICKOFF, "2026-12-26", "2026-12-26T14:59:59+00:00", 1),
    (KICKOFF, "2026-12-26", KICKOFF, 0),
    (KICKOFF, "2026-12-26", "2026-12-26T16:00:00+00:00", 0),
    (None, "2026-12-26", "2026-12-25T23:59:00+00:00", 1),
    (None, "2026-12-26", "2026-12-26T00:00:00+00:00", 0),
    (KICKOFF, "2026-12-26", "2026-12-23T23:59:59+00:00", 0),  # before the registered start
])
def test_pairs_are_written_only_after_registration_and_before_kickoff(world, start, date, now, frozen):
    write, output, run = world
    write([forecast(start=start, date=date)])
    assert run(now)["new_pairs"] == frozen
    assert len(list((output / "forecasts").glob("*"))) == frozen


def test_kickoff_during_the_run_blocks_the_write(tmp_path):
    record = forecast()
    clocks = iter(map(shadow.timestamp, ("2026-12-26T14:59:00Z", "2026-12-26T15:00:01Z")))
    report = dict(forecasts=[dict(fixture=record["fixture"], status="pending")])
    counts, skipped = shadow.freeze_pairs(tmp_path, {"EN1_x.json": record}, report, history(),
                                          shadow.load_coefficients(), {}, lambda: next(clocks))
    assert counts["new"] == 0 and "Kickoff passed" in skipped[0]["reason"] and not list(tmp_path.iterdir())


def test_reviewed_fixtures_and_other_base_models_are_skipped_with_a_reason(world):
    write, _, run = world
    write([forecast(), forecast("EN1_y", home="c", away="d", model="football-poisson-v1")], review=("EN1_x",))
    report = run()
    assert report["pairs"] == 0 and len(report["skipped"]) == 2


@pytest.mark.parametrize("change", [
    lambda pair: pair["stack"]["probabilities"].update(home=.9),
    lambda pair: pair["base"]["probabilities"].update(home=.9),
    lambda pair: pair.update(recorded_at_utc=KICKOFF),
])
def test_a_changed_pair_is_refused_even_with_a_new_checksum(world, change):
    write, output, run = world
    write([forecast()])
    run()
    path = output / "forecasts/EN1_x.json"
    pair = json.loads(path.read_text(encoding="utf-8"))
    del pair["sha256"]
    change(pair)
    path.unlink()
    shadow.save_new(path, pair)
    with pytest.raises(ValueError, match="Saved"):
        run()


def test_settlement_and_the_single_primary_read(world, monkeypatch):
    monkeypatch.setattr(shadow, "PRIMARY_PAIRS", 3)
    write, output, run = world
    records = [forecast(f"EN1_g{i}", f"2026-12-2{5 + i}T15:00:00+00:00", f"2026-12-2{5 + i}", f"h{i}", f"v{i}")
               for i in range(4)]
    write(records)
    run()
    later = "2027-02-01T00:00:00+00:00"
    write(records, {"EN1_g0": (1, 0), "EN1_g3": (0, 2)})
    report = run(later)
    assert (report["settled"]["games"], report["unsettled"], report["primary_read"]) == (2, 2, None)
    assert report["settled"]["arms"]["base"]["correct"] == 1
    assert set(report["settled"]["stack_minus_base"]) == {"correct_1x2", "double_chance", "brier", "log_loss"}
    write(records, {"EN1_g0": (1, 0), "EN1_g3": (0, 2), "EN1_g1": (1, 1), "EN1_g2": (2, 0)})
    primary = run(later)["primary_read"]
    assert [game["event_id"] for game in primary["games"]] == ["EN1_g0", "EN1_g1", "EN1_g2"]
    saved = (output / "primary_read.json").read_bytes()
    write(records, {"EN1_g0": (0, 5)})
    assert run(later)["primary_read"] == primary and (output / "primary_read.json").read_bytes() == saved
    text = (output / "latest.md").read_text(encoding="utf-8")
    assert "Primary read (3 pairs" in text and "Picks of at least 75%" in text


def test_registration_matches_the_document():
    text = (ROOT / "docs/football-rating-stack.md").read_text(encoding="utf-8")
    assert shadow.timestamp(shadow.START) == shadow.timestamp("2026-12-24T00:00:00Z") and shadow.PRIMARY_PAIRS == 500
    assert "2026-12-24T00:00:00Z" in text and "500 settled pairs" in text
    assert shadow.load_coefficients()["sha256"] in text


def test_workflow_isolates_the_step_from_the_main_refresh():
    text = (ROOT / ".github/workflows/sports-data.yml").read_text(encoding="utf-8")
    steps = text.split("      - name: ")
    names = [step.splitlines()[0] for step in steps]
    index = next(i for i, step in enumerate(steps) if "id: stack_shadow" in step)
    assert names[index - 1].startswith("Freeze football forecasts")
    assert "continue-on-error: true" in steps[index] and '--output "$shadow_dir"' in steps[index]
    persist = next(step for step in steps if "id: persist" in step)
    condition = next(line for line in persist.splitlines() if line.strip().startswith("if:"))
    assert "stack_shadow" not in condition
    assert 'if [ "$STACK_SHADOW_OUTCOME" = success ]' in persist
