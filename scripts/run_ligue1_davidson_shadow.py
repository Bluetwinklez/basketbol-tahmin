"""Freeze and settle the one-UTC-day Ligue 1 Opponent versus Davidson–Elo experiment."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin.football.challenger import fit
from bbtahmin.football.data import ROOT, load, write_json
from bbtahmin.football.fixture_confirmation import (
    SETTLEMENT_FILE, read_settlement_evidence, retain_settlement_facts, settlement_finals,
)
from bbtahmin.football.health import assess, defer_held_history, held_fixture_reviews
from bbtahmin.forecast_exchange import LIVE, PREDICTION_SPEC, verify_delivery
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, evaluate, forecast_path, freeze, register
from bbtahmin.shadow_models import football
from scripts import evaluate_football_davidson_elo as elo


LEAGUE = "FR1"
SHADOW_ROOT = Path("data/ligue1_davidson_shadow")
FACTS = Path("data/football_fixture_checks/latest.json")
POLICY = dict(
    version="ligue1-davidson-shadow-v1", league=LEAGUE, utc_lead_days=1,
    reference="opponent", candidate="davidson-elo-v1", primary_metric="1x2 log loss",
    training_day_rule="Only finals dated strictly before the freeze UTC calendar day",
    confidence_threshold=.65, minimum_review_games=100, minimum_review_days=20,
    promotion_allowed=False,
    davidson_elo=dict(training_start=elo.START_YEAR, home_advantage=elo.HOME_ADVANTAGE,
                      update_rate=elo.UPDATE_RATE, prior_games=elo.PRIOR_GAMES, prior_draws=elo.PRIOR_DRAWS),
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hashes(paths):
    return {Path(path).as_posix(): hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in paths}


def in_window(fixture, clock):
    start = timestamp(fixture["start_utc"])
    return (fixture["league"] == LEAGUE and fixture["status"] == "scheduled" and clock < start
            and (start.date() - clock.date()).days == POLICY["utc_lead_days"])


def fit_elo(frame, cutoff_day):
    finals = frame.loc[frame.status.eq("final") & frame.date.ge(elo.START_YEAR) & frame.date.lt(cutoff_day)]
    rating = elo.DavidsonElo()
    for _, games in finals.sort_values(["date", "event_id"]).groupby("date", sort=True):
        rating.observe_day(list(games.itertuples()))
    return rating


def verify_saved_pairs(directory, identity):
    """Check the on-disk records, not only the objects passed to freeze."""
    rows = []
    for path in sorted((directory / "forecasts").glob("*.json")):
        record = checked(read(path))
        fixture = record["fixture"]
        recorded = timestamp(record["recorded_at_utc"])
        if (record["spec"] != "paired-forward-forecast-v1" or record["experiment_id"] != identity
                or path != forecast_path(directory, fixture) or not in_window(fixture, recorded)
                or not timedelta_fresh(fixture, recorded)
                or set(record["predictions"]) != {"reference", "candidate"}):
            raise ValueError(f"Saved Ligue 1 fixture or experiment identity mismatch: {path}")
        year = fixture["season_year"]
        for variant, model in (("reference", "football-opponent-v1"), ("candidate", POLICY["candidate"])):
            prediction = record["predictions"][variant]
            if (prediction["model"] != model
                    or timestamp(prediction["information_cutoff_utc"]) != recorded
                    or timestamp(prediction["training_cutoff_utc_exclusive"]) != recorded.normalize()
                    or any(prediction[key] != fixture[key] for key in ("league", "home", "away"))):
                raise ValueError(f"Saved Ligue 1 model or cutoff mismatch: {path}")
            rows.append(dict(
                spec=PREDICTION_SPEC, sport="football", league=LEAGUE, season=f"{year}-{(year + 1) % 100:02}",
                event_id=fixture["event_id"], provider_event_id=str(fixture["provider_event_id"]),
                match_date=timestamp(fixture["start_utc"]).date().isoformat(), kickoff_utc=fixture["start_utc"],
                cutoff_utc=prediction["information_cutoff_utc"], cutoff_kind=LIVE,
                lead_days=POLICY["utc_lead_days"], experiment=identity, period="forward",
                variant=variant, model_id=model, class_labels=prediction["class_labels"],
                probabilities=prediction["probabilities"], selected=prediction["eligible"],
            ))
    return verify_delivery(rows)["paired_fixtures"] if rows else 0


def run(root=SHADOW_ROOT, *, now=None):
    root = Path(root)
    clock = timestamp(now or pd.Timestamp.now(tz="UTC"))
    cutoff_day = clock.date().isoformat()
    archive_paths = [*ROOT.glob("*_20*.json.gz"), *(ROOT / "licensed_overlays").glob("*.json.gz")]
    review_path = ROOT / "fixture_reviews.json"
    evidence_path = FACTS.with_name(SETTLEMENT_FILE)
    code_paths = (Path("scripts/run_ligue1_davidson_shadow.py"),
                  Path("scripts/evaluate_football_davidson_elo.py"), Path("src/bbtahmin/shadow.py"))
    code_hashes = hashes(code_paths)
    snapshot_paths = sorted([*archive_paths, review_path, FACTS, evidence_path])
    source_hashes = hashes(snapshot_paths)
    confirmations = read(FACTS)
    reviews = read(review_path)["reviews"]
    held = held_fixture_reviews(reviews)
    provider_prefix = "https://www.espn.com/soccer/game/_/gameId/"
    held_providers = {f"{review['league']}:{review['source_url'][len(provider_prefix):]}"
                      for review in held.values() if review["source_url"].startswith(provider_prefix)}
    ledger = read_settlement_evidence(evidence_path)
    retain_settlement_facts(ledger, confirmations)
    finals = [fact for fact in settlement_finals(ledger, held, held_providers, now=clock)
              if fact["league"] == LEAGUE]
    directory, identity = register(root, dict(POLICY, research_code_sha256=code_hashes))
    source_errors = [error for error in confirmations.get("errors", []) if error.get("league") in (None, LEAGUE)]
    fixtures = [review["observation"] for review in confirmations["reviews"]
                if review["status"] in ("confirmed", "date_conflict")
                and review["observation"]["league"] == LEAGUE]
    due = [fixture for fixture in fixtures if in_window(fixture, clock)]
    skipped = []
    new = reused = 0
    if due:
        frame = load()
        frame = frame.loc[frame.league.eq(LEAGUE)]
        known_future = {fixture["event_id"] for fixture in fixtures
                        if fixture["status"] == "scheduled" and timestamp(fixture["start_utc"]) > clock
                        and timedelta_fresh(fixture, clock)}
        healthy = defer_held_history(frame.loc[~frame.event_id.isin(known_future - held.keys())], held, clock)
        models = None
        with threadpool_limits(limits=1):
            for fixture in sorted(due, key=lambda item: (item["start_utc"], item["event_id"])):
                event = fixture["event_id"]
                provider = f"{LEAGUE}:{fixture['provider_event_id']}"
                existing = forecast_path(directory, fixture)
                if existing.exists():
                    saved = checked(read(existing))["fixture"]
                    if (all(saved[key] == fixture[key] for key in ("home", "away"))
                            and timestamp(saved["start_utc"]) == timestamp(fixture["start_utc"])):
                        reused += 1
                    else:
                        skipped.append(dict(event_id=event, reason="Previously frozen fixture changed"))
                    continue
                if source_errors or event in reviews or event in held or provider in held_providers:
                    skipped.append(dict(event_id=event, reason="Fixture confirmation incomplete or fixture under review"))
                    continue
                archive = frame.loc[frame.event_id.eq(event)]
                if len(archive) != 1 or not timedelta_fresh(fixture, clock):
                    skipped.append(dict(event_id=event, reason="Unique archived fixture and fresh independent confirmation required"))
                    continue
                archived = archive.iloc[0].to_dict()
                health = assess(healthy, dict(archived, date=timestamp(fixture["start_utc"]).date().isoformat()), clock)
                if not health["diagnostic_gate_passed"]:
                    skipped.append(dict(event_id=event, reason="; ".join(health["blocking_issues"])))
                    continue
                if models is None:
                    models = fit(frame, LEAGUE, cutoff_day, "opponent"), fit_elo(frame, cutoff_day)
                opponent, rating = models
                reference = opponent.predict(fixture["home"], fixture["away"])
                if reference["issues"]:
                    skipped.append(dict(event_id=event, reason="; ".join(reference["issues"])))
                    continue
                recorded = timestamp(now or pd.Timestamp.now(tz="UTC"))
                if recorded.date() != clock.date():
                    raise ValueError("UTC day changed during fitting; rerun with fresh sources")
                if not timedelta_fresh(fixture, recorded):
                    skipped.append(dict(event_id=event, reason="Fixture confirmation expired before freeze"))
                    continue
                training_cutoff = timestamp(cutoff_day + "T00:00:00Z").isoformat()
                reference = football(reference, fixture, recorded, health)
                candidate_p = rating.predict(fixture["home"], fixture["away"]).tolist()
                candidate = dict(
                    league=LEAGUE, home=fixture["home"], away=fixture["away"], model=POLICY["candidate"],
                    probabilities=candidate_p, class_labels=list(reference["class_labels"]), score_forecast=False,
                    information_cutoff_utc=recorded.isoformat(), history_health=health,
                    eligible=max(candidate_p) >= POLICY["confidence_threshold"],
                )
                for prediction in (reference, candidate):
                    prediction["training_cutoff_utc_exclusive"] = training_cutoff
                if hashes(snapshot_paths) != source_hashes or hashes(code_paths) != code_hashes:
                    raise ValueError("Inputs changed during the Ligue 1 freeze")
                freeze(directory, identity, fixture, dict(reference=reference, candidate=candidate),
                       source_hashes, now=recorded)
                new += 1
    checked_at = timestamp(now or pd.Timestamp.now(tz="UTC"))
    experiments = [
        dict(experiment_id=item.name, **evaluate(item, finals, now=checked_at, active=item == directory))
        for item in sorted((root / "experiments").iterdir()) if item.is_dir()
    ]
    report = dict(
        spec="ligue1-davidson-shadow-report-v1", checked_at_utc=checked_at.isoformat(), experiment_id=identity,
        training_cutoff_utc_exclusive=cutoff_day + "T00:00:00+00:00", due_fixtures=len(due),
        new_pairs=new, reused_pairs=reused, skipped=skipped, source_errors=source_errors,
        verified_pairs=verify_saved_pairs(directory, identity),
        experiments=experiments, production_default_changed=False,
    )
    write_json(root / "latest.json", report)
    return report


def timedelta_fresh(fixture, clock):
    return pd.Timedelta(0) <= clock - timestamp(fixture["captured_at"]) <= pd.Timedelta(hours=24)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SHADOW_ROOT)
    report = run(parser.parse_args().output)
    active = next(item for item in report["experiments"] if item["active_experiment"])
    summary = ("### Ligue 1 Davidson–Elo shadow test\n\n"
               f"UTC day-before fixtures: {report['due_fixtures']}. "
               f"New pairs: {report['new_pairs']}. Reused: {report['reused_pairs']}. "
               f"Verified ledger pairs: {report['verified_pairs']}. "
               f"Pending: {active['pending']}. Settled: {active['settled_games']}. "
               f"Skipped: {len(report['skipped'])}. Source errors: {len(report['source_errors'])}. "
               "Production promotion disabled.\n")
    print(summary, end="")
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as output:
            output.write(summary)


if __name__ == "__main__":
    main()
