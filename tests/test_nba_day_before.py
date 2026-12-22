import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bbtahmin.prospective import freeze
from scripts import run_nba_day_before as day_before

ROOT = Path(__file__).resolve().parents[1]
TIP = pd.Timestamp("2026-12-31T00:30:00Z")
HOUR = pd.Timedelta(hours=1)
SOURCE = "https://site.api.espn.com/x"


def fixture(event="g1", start=TIP, captured=None, **changes):
    return dict(dict(event_id=event, league="NBA", home="BOS", away="NYK", home_name="B", away_name="N",
                     start_utc=start.isoformat(), captured_at=(captured or start - 30 * HOUR).isoformat(),
                     source_url=SOURCE, status="scheduled"), **changes)


def prediction(start=TIP, p=.6, eligible=True, model="skor"):
    return dict(lig="NBA", ev="BOS", dep="NYK", tarih_utc=start.isoformat(), model=model, ev_kazanir=p, ev_skor=112.,
                dep_skor=108., toplam=220., fark=4., toplam_80=[200., 240.], fark_80=[-10., 18.],
                selection_eligible=eligible,
                data_quality=dict(blocking_issues=[] if eligible else ["BOS: missing or stale recent results"]))


class World:
    def __init__(self, monkeypatch):
        self.output, self.fixtures, self.results, self.calls = Path("out"), [], [], []
        self.later, self.warnings = dict(p=.7), []
        monkeypatch.setattr(day_before, "source_facts", lambda league: (self.fixtures, self.results))
        monkeypatch.setattr(day_before, "stored_nba_results", lambda: [])
        monkeypatch.setattr(day_before, "nba_history_warnings", lambda results, source: self.warnings)
        monkeypatch.setattr(day_before.tahmin, "tahmin_et", self.predict)

    def predict(self, league, teams, start):
        self.calls.append(start)
        return [prediction(pd.Timestamp(start), **self.later)]

    def first(self, event="g1", start=TIP, before=144, **options):
        """Freeze the first forecast some hours before the start, as the daily run does."""
        recorded = start - before * HOUR
        game = fixture(event, start, recorded - HOUR)
        path = day_before.record_path(day_before.LEDGER, game)
        return freeze([prediction(start, **options)], [game], path, now=recorded)

    def check(self, now, status="refreshed"):
        for old in day_before.LEDGER.glob("check_*.json"):
            old.unlink()
        day_before.LEDGER.mkdir(parents=True, exist_ok=True)
        (day_before.LEDGER / f"check_{now:%Y%m%dT%H%M%S}.json").write_text(json.dumps(dict(
            checked_at_utc=(now - HOUR / 10).isoformat(), sources=dict(NBA=dict(status=status)))), encoding="utf-8")

    def run(self, now, events=(("g1", TIP),), status="refreshed", **options):
        if not callable(now):
            self.check(now, status)
            self.fixtures = [fixture(event, start, now - HOUR / 6) for event, start in events if start > now]
        return day_before.run(self.output, now=now, **options)

    def final(self, event="g1", start=TIP, home=110, away=100, **changes):
        self.results.append(dict(fixture(event, start, start + 3 * HOUR), status="final",
                                 home_score=home, away_score=away, **changes))

    def paths(self):
        return sorted((self.output / "forecasts").glob("*.json"))


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return World(monkeypatch)


@pytest.mark.parametrize("hours,new", [(24.1, 0), (24, 1), (18, 1), (9, 1), (2, 1), (.05, 0), (0, 0), (-1, 0)])
def test_the_window_follows_the_actual_clock_of_a_late_run(world, hours, new):
    world.first()
    report = world.run(TIP - hours * HOUR)
    assert report["new_records"] == new == len(world.paths())


def test_record_keeps_both_forecasts_and_is_never_replaced(world):
    first = world.first()
    assert world.run(TIP - 20 * HOUR)["new_event_ids"] == ["g1"]
    path, = world.paths()
    before, saved = path.read_bytes(), json.loads(path.read_text(encoding="utf-8"))
    assert saved["first"] == dict(payload_sha256=first["payload_sha256"], recorded_at_utc=first["recorded_at_utc"],
                                  ev_kazanir=.6)
    assert saved["later"]["forecasts"][0]["prediction"]["ev_kazanir"] == .7
    world.later = dict(p=.2)
    report = world.run(TIP - 3 * HOUR)
    assert (report["new_records"], report["records"], len(world.calls)) == (0, 1, 1)
    assert path.read_bytes() == before


def test_a_missed_run_leaves_a_gap_that_is_counted_and_never_filled(world):
    later = TIP + 24 * HOUR
    world.first()
    world.first("g2", later)
    report = world.run(TIP + HOUR, [("g1", TIP), ("g2", later)])
    assert report["new_event_ids"] == ["g2"] and report["started_without_record"] == 1
    world.final()
    assert world.run(TIP + 5 * HOUR, [("g2", later)])["settled_pairs"] == 0


def test_a_slow_model_cannot_write_after_the_start(world):
    world.first()
    now = TIP - HOUR
    world.check(now)
    world.fixtures = [fixture(captured=now - HOUR / 6)]
    clock = dict(now=now)
    plain = day_before.tahmin.tahmin_et

    def slow(*args):
        clock["now"] = TIP - pd.Timedelta(minutes=4)
        return plain(*args)
    day_before.tahmin.tahmin_et = slow
    report = world.run(lambda: clock["now"])
    assert not world.paths() and report["refused"][0]["reason"] == "Too close to the start"


@pytest.mark.parametrize("before,later_run,reason", [
    (23, 20, "not more than 24 hours older"), (30, 20, "not more than 24 hours older"), (44, 20, "not more than")])
def test_a_recent_first_forecast_is_refused(world, before, later_run, reason):
    world.first(before=before)
    report = world.run(TIP - later_run * HOUR)
    assert reason in report["refused"][0]["reason"] and not world.paths() and not world.calls


def test_a_later_run_may_record_a_game_refused_for_its_recent_first_forecast(world):
    world.first(before=30)
    assert world.run(TIP - 20 * HOUR)["new_records"] == 0
    assert world.run(TIP - 5 * HOUR)["new_records"] == 1


def test_refusals_name_the_reason(world):
    now = TIP - 10 * HOUR

    def reason(**options):
        report = world.run(now, **options)
        assert not world.paths() and report["records"] == 0 and len(report["refused"]) == 1
        return report["refused"][0]["reason"]
    assert reason() == "No first forecast"
    world.first()
    assert reason(status="failed") == "The NBA refresh failed or did not run"
    world.warnings = ["NBA model history is stale"]
    assert reason() == "NBA model history is stale"
    world.warnings, world.later = [], dict(eligible=False)
    assert "missing or stale recent results" in reason()
    world.later = dict(model="mov_elo")
    assert "production model changed" in reason()
    world.later = {}
    moved = world.run(now, [("g1", TIP + HOUR)])
    assert "start time differ" in moved["refused"][0]["reason"] and not world.paths()
    assert world.run(now)["new_records"] == 1


def test_a_first_forecast_that_failed_the_gate_is_no_partner(world):
    world.first(eligible=False)
    report = world.run(TIP - 10 * HOUR)
    assert report["refused"][0]["reason"] == "First forecast did not pass the data gate"


def test_stale_capture_neutral_site_and_old_check_are_refused(world):
    world.first()
    now = TIP - 10 * HOUR
    for changes in (dict(captured=now - 25 * HOUR), dict(captured=now + HOUR), dict(neutral_site=True)):
        world.check(now)
        world.fixtures = [fixture(**{"captured": now - HOUR, **changes})]
        assert len(day_before.run(world.output, now=now)["refused"]) == 1
    world.check(now - 25 * HOUR)
    world.fixtures = [fixture(captured=now - HOUR)]
    assert "not from the last 24 hours" in day_before.run(world.output, now=now)["refused"][0]["reason"]
    assert not world.paths()


def test_one_failing_game_does_not_stop_the_others(world):
    for event in ("g1", "g2"):
        world.first(event)
    plain = day_before.tahmin.tahmin_et

    def fail_once(*args):
        day_before.tahmin.tahmin_et = plain
        raise RuntimeError("boom")
    day_before.tahmin.tahmin_et = fail_once
    report = world.run(TIP - 10 * HOUR, [("g1", TIP), ("g2", TIP)])
    assert report["new_event_ids"] == ["g2"] and report["refused"][0]["reason"] == "RuntimeError: boom"


def test_no_game_before_the_registration_or_after_the_end(world):
    early, late = pd.Timestamp("2026-12-23T23:59:00Z"), pd.Timestamp("2027-07-01T00:00:00Z")
    for event, start in (("g1", early), ("g2", late)):
        world.first(event, start)
        report = world.run(start - 10 * HOUR, [(event, start)])
        assert not world.paths() and not report["refused"]


def test_changed_records_stop_the_run_before_anything_is_written(world):
    world.first()
    world.first("g2")
    world.run(TIP - 20 * HOUR)
    path, = world.paths()
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("0.7", "0.9"), encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        world.run(TIP - 10 * HOUR, [("g1", TIP), ("g2", TIP)])
    assert world.paths() == [path]
    # A new outer hash alone does not help: the inner record has its own.
    saved = json.loads(text)
    saved.pop("sha256")
    saved["later"]["forecasts"][0]["prediction"]["ev_kazanir"] = .9
    path.unlink()
    day_before.save_new(path, saved)
    with pytest.raises(ValueError, match="checksum mismatch"):
        world.run(TIP - 10 * HOUR)
    # Nor may the copy of the first forecast differ from the ledger.
    saved = json.loads(text)
    saved.pop("sha256")
    saved["first"]["ev_kazanir"] = .1
    path.unlink()
    day_before.save_new(path, saved)
    with pytest.raises(ValueError, match="breaks the registered rules"):
        world.run(TIP - 10 * HOUR)


def play(world, n):
    """n games on consecutive evenings: recorded the day before, then settled."""
    rng = np.random.default_rng(0)
    for i in range(n):
        start = TIP + i * 24 * HOUR
        world.first(f"g{i}", start, p=.55)
        world.later = dict(p=.8)
        assert world.run(start - 10 * HOUR, [(f"g{i}", start)])["new_records"] == 1
        world.final(f"g{i}", start, *((110, 100) if rng.random() < .8 else (100, 110)))
    return TIP + n * 24 * HOUR


def test_counts_only_before_the_read_then_one_read_that_never_changes(world, monkeypatch):
    monkeypatch.setattr(day_before, "PRIMARY_PAIRS", 6)
    now = play(world, 5)
    report = world.run(now, [])
    assert report["settled_pairs"] == 5 and report["primary_read"] is None
    text = json.dumps(report) + (world.output / "latest.md").read_text(encoding="utf-8")
    for word in ("log_loss", "log loss", "correct", "hit", "ev_kazanir", "Brier", "0.8", "0.55"):
        assert word not in text
    start = now
    world.first("g9", start)
    world.run(start - 10 * HOUR, [("g9", start)])
    world.final("g9", start)
    report = world.run(start + 6 * HOUR, [])
    path = world.output / "primary_read.json"
    before = path.read_bytes()
    result = report["primary_read"]["result"]
    assert result["games"] == 6 and result["dates"] == 6 and "later_minus_first" in result
    assert result["arms"]["first"]["picks_at_least_75"]["n"] == 0
    assert result["arms"]["later"]["picks_at_least_75"]["n"] == 6
    assert "The one read" in (world.output / "latest.md").read_text(encoding="utf-8")
    # Recording stops after the read, and more results do not move it.
    later = start + 48 * HOUR
    world.first("g10", later)
    again = world.run(later - 10 * HOUR, [("g10", later)])
    assert again["new_records"] == 0 and path.read_bytes() == before
    path.write_bytes(before.replace(b'"games": 6', b'"games": 7'))
    with pytest.raises(ValueError, match="hash mismatch"):
        world.run(later - 9 * HOUR, [])


def test_bad_results_keep_new_records_and_postpone_the_read(world, monkeypatch):
    world.first()
    monkeypatch.setattr(day_before, "stored_nba_results", lambda: 1 / 0)
    report = world.run(TIP - 10 * HOUR)
    assert report["new_records"] == 1 and "ZeroDivisionError" in report["settlement_problems"][0]["reason"]


def test_a_moved_or_mismatched_result_does_not_settle(world):
    world.first()
    world.run(TIP - 10 * HOUR)
    world.final(home=100, away=90)
    world.results[0]["start_utc"] = (TIP + 7 * HOUR).isoformat()
    world.results[0]["captured_at"] = (TIP + 10 * HOUR).isoformat()
    report = world.run(TIP + 20 * HOUR, [])
    assert report["settled_pairs"] == 0 and "Rescheduled" in report["settlement_problems"][0]["reason"]


def test_workflow_isolates_the_step():
    steps = (ROOT / ".github/workflows/sports-data.yml").read_text(encoding="utf-8").split("      - name: ")
    step = next(step for step in steps if "id: nba_day_before" in step)
    assert "continue-on-error: true" in step and "timeout-minutes:" in step and '--output "$day_before_dir"' in step
    persist = next(step for step in steps if "id: persist" in step)
    condition = next(line for line in persist.splitlines() if line.strip().startswith("if:"))
    assert "nba_day_before" not in condition
    assert 'if [ "$NBA_DAY_BEFORE_OUTCOME" = success ]' in persist
