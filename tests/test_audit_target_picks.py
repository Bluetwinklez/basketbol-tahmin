import hashlib
import json
import os
import subprocess

import pytest

from bbtahmin.football.daily import digest
from bbtahmin.prospective import canonical
from scripts import audit_target_picks as audit

REGISTERED = "2026-12-24T00:00:00+00:00"
KICKOFF = "2026-12-25T15:00:00+00:00"
NOW = "2026-12-26T00:00:00+00:00"
LIST = audit.LIST


def _write(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")


def _git(root, *args, date=None):
    env = dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date) if date else None
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.test",
                    "-c", "core.autocrlf=false", *args], check=True, capture_output=True, env=env)


def forecast(event):
    record = dict(spec="football-prospective-v1", recorded_at_utc="2026-12-23T08:00:00+00:00",
                  fixture=dict(event_id=event, league="EN1", home="h", away="a", verified_start_utc=KICKOFF),
                  prediction=dict(model="football-opponent-v1",
                                  probabilities=dict(home=.8, draw=.15, away=.05)))
    return dict(record, payload_sha256=digest(record))


def row(record, status="pending", score=None, review=None):
    return dict(fixture=record["fixture"], prediction=record["prediction"],
                recorded_at_utc=record["recorded_at_utc"], status=status, fixture_review=review,
                result=None if score is None else dict(actual_home=score[0], actual_away=score[1]))


def shown(record, pick="home"):
    return dict(sport="football", league="EN1", event_id=record["fixture"]["event_id"], start_utc=KICKOFF,
                market="1x2", pick=pick, model_probability=.8, threshold=.75,
                forecast_sha256=record["payload_sha256"])


def publish(root, picks, date="2026-12-24T10:00:00+00:00"):
    _write(root, LIST, dict(generated_at_utc=date, picks=picks))
    _git(root, "add", LIST)
    _git(root, "commit", "--allow-empty", "-m", "list", date=date)


def ledger(root, rows):
    _write(root, "data/football_ledger/latest.json",
           dict(spec="football-daily-v1", checked_at_utc=NOW, forecasts=rows))


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    evidence = dict(note="fake")
    record = dict(n=100, hits=80, hit_rate=.8, ci95=[.72, .87], mean_probability=.8)
    _write(root, "docs/kanit/target_picks/evidence.json", evidence)
    _write(root, audit.POLICY, dict(
        spec="target-picks-policy-v1", registered_at_utc=REGISTERED,
        evidence=dict(file="evidence.json", canonical_sha256=hashlib.sha256(canonical(evidence)).hexdigest()),
        rules=[dict(sport="football", league="EN1", market="1x2", threshold=.75,
                    models=["football-opponent-v1"], select=record, confirm=dict(record, season="2025-26"))]))
    records = [forecast("won"), forecast("open"), forecast("held")]
    for item in records:
        _write(root, f"data/football_ledger/forecasts/{item['fixture']['event_id']}.json", item)
    ledger(root, [row(records[0], "publisher_final", (2, 0)), row(records[1]),
                  row(records[2], "fixture_review_required", review=dict(reason="moved"))])
    _git(root, "init", "-q")
    return root, records


def states(report):
    return {item["event_id"]: (item["state"], item["reason"]) for item in report["picks"]}


def test_every_listed_pick_has_one_state(repo):
    root, records = repo
    publish(root, [shown(item) for item in records])
    report = audit.audit(root, NOW)
    assert report["failures"] == []
    assert states(report) == {"won": ("counted", None), "open": ("pending", None),
                              "held": ("excluded", "fixture_review")}
    assert report["totals"] == [dict(group=0, registered_at_utc=REGISTERED, n=1, hits=1)]
    assert report["never_shown"] == []
    assert report["readiness"]["without_finals"] == ["EN1"]
    assert "All checks passed." in audit.text(report)


def test_overdue_names_the_known_reason(repo):
    root, records = repo
    publish(root, [shown(records[1])])
    _write(root, "data/refresh/known_overdue.json", [dict(league="EN1", event_id="open", reason="Postponed")])
    assert states(audit.audit(root, "2026-12-29T00:00:00+00:00")) == {"open": ("overdue", "Postponed")}
    assert states(audit.audit(root, "2026-12-28T15:00:00+00:00")) == {"open": ("pending", None)}


def test_pick_published_after_kickoff_is_not_listed(repo):
    root, records = repo
    publish(root, [shown(records[0])], date="2026-12-25T16:00:00+00:00")
    report = audit.audit(root, NOW)
    assert report["listed"] == 0
    assert [item["event_id"] for item in report["never_shown"]] == ["won"]
    assert report["failures"] == []


def test_listed_pick_without_a_forecast_is_missing(repo):
    root, records = repo
    publish(root, [shown(forecast("gone"))])
    report = audit.audit(root, NOW)
    assert states(report) == {"gone": ("missing", None)}
    assert "no state" in report["failures"][0]


def test_duplicate_listing_fails(repo):
    root, records = repo
    publish(root, [shown(records[1]), shown(records[1])])
    assert "listed twice" in audit.audit(root, NOW)["failures"][0]


def test_pick_in_two_states_fails(repo, monkeypatch):
    root, records = repo
    publish(root, [shown(records[0])])
    # The scorecard counts the game while the stored ledgers show no final for it.
    monkeypatch.setattr(audit, "_stored_finals", lambda *args: {})
    report = audit.audit(root, NOW)
    assert states(report) == {"won": ("counted, pending", None)}
    assert "EN1 won has states counted, pending" in report["failures"]


def test_changed_pick_is_reported_and_the_counted_one_checked(repo):
    root, records = repo
    publish(root, [shown(records[0], "away"), shown(records[1])])
    publish(root, [shown(records[0]), shown(records[1], "draw")], date="2026-12-24T11:00:00+00:00")
    report = audit.audit(root, NOW)
    assert [(item["event_id"], [v["pick"] for v in item["variants"]]) for item in report["changed"]] == [
        ("open", ["home", "draw"]), ("won", ["away", "home"])]
    assert report["failures"] == ["EN1 won was shown as 1x2 away but counted as 1x2 home"]


def test_band_mismatch_fails_and_sets_exit_code(repo, tmp_path, capsys):
    root, records = repo
    publish(root, [shown(records[0])])
    total = dict(n=1, hits=1)
    _write(root, audit.SCORECARD, dict(target_picks=dict(
        total=total, rules=[total], probability_bands=[dict(n=0, hits=0)])))
    output = tmp_path / "report.json"
    assert audit.main(["--root", str(root), "--now", NOW, "--json", str(output)]) == 1
    assert "probability_bands n add up to 0, total is 1" in capsys.readouterr().out
    assert len(json.loads(output.read_text(encoding="utf-8"))["failures"]) == 2


def test_no_settled_games_passes_and_says_so(repo):
    root, records = repo
    ledger(root, [row(item) for item in records])
    publish(root, [shown(item) for item in records])
    report = audit.audit(root, NOW)
    assert report["failures"] == [] and report["states"]["pending"] == 3
    assert "No settled listed or counted picks yet" in audit.text(report)


def test_shallow_clone_and_json_inside_the_repository_are_errors(repo, tmp_path, capsys):
    root, records = repo
    publish(root, [shown(records[0])])
    publish(root, [], date="2026-12-24T11:00:00+00:00")
    clone = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", root.as_uri(), str(clone)], check=True)
    assert audit.main(["--root", str(clone)]) == 2
    assert "shallow clone" in capsys.readouterr().err
    assert audit.main(["--root", str(root), "--json", str(root / "out.json")]) == 2
    assert not (root / "out.json").exists()


def test_page_results_must_match_the_counting(repo):
    root, records = repo
    page = dict(days=7, totals=[dict(n=1, hits=1)], picks=[dict(
        sport="football", league="EN1", event_id="won", market="1x2", pick="home", state="hit", home_score=2, away_score=0)])

    def published(**change):
        page["picks"][0].update(change)
        _write(root, LIST, dict(generated_at_utc="2026-12-24T10:00:00+00:00", picks=[shown(records[0])], results=page))
        _git(root, "add", LIST)
        _git(root, "commit", "-m", "list", date="2026-12-24T10:00:00+00:00")
        return audit.audit(root, NOW)["failures"]
    assert published() == []
    assert any("shown differently" in item for item in published(state="miss"))
    assert any("not counted" in item for item in published(event_id="open"))


def test_core_tier_is_audited_as_a_view_of_the_main_list(repo, monkeypatch):
    root, records = repo
    core = dict(registered_at_utc="2026-12-25T00:00:00+00:00", minimum_probability=.8, marked_probability=.85,
                stop_rule=dict(look_every=200, upper_bound_below=.8), record={})
    load = audit.load_policy
    monkeypatch.setattr(audit, "load_policy", lambda path: dict(load(path), core=core))

    def failures(picks):
        _write(root, LIST, dict(generated_at_utc="2026-12-24T10:00:00+00:00", picks=[shown(records[0])],
                                core=dict(picks=picks)))
        _git(root, "add", LIST)
        _git(root, "commit", "-m", "list", date="2026-12-24T10:00:00+00:00")
        report = audit.audit(root, NOW)
        assert report["core"] == dict(registered_at_utc=core["registered_at_utc"], n=1, hits=1, withdrawn=False)
        assert "Core tier from 2026-12-25" in audit.text(report)
        return report["failures"]
    assert failures([dict(shown(records[0]), marked=False)]) == []
    assert failures([dict(shown(records[1]), marked=False)]) == ["EN1 open is on the core list but not on the main list"]
