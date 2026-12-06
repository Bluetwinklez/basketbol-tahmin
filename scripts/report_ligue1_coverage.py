"""Build a read-only Ligue 1 coverage report from a published checkout."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import gzip
import json
from pathlib import Path
import re

import pandas as pd

from bbtahmin.experiment_metrics import validate
from bbtahmin.football.fixture_confirmation import RESULT_FIELDS, read_settlement_evidence, settlement_finals
from bbtahmin.football.health import held_fixture_reviews
from bbtahmin.football.licensed import merge
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, forecast_path

LEAGUE = "FR1"
DAY = pd.Timedelta(days=1)
PROVIDER_URL = "https://www.espn.com/soccer/game/_/gameId/"
HISTORY_REASON = re.compile(
    r"[^:;]+: (?:no prior completed history|latest completed history is \d+ days old"
    r"|\d+ unresolved past fixtures; refresh/review required|fewer than 10 prior matches"
    r"|history older than 90 days|missing venue history; league prior used)",
    re.IGNORECASE,
)
ISSUE_BOUNDARY = re.compile(r"; (?=[^:;]+: )")


@dataclass
class Fixture:
    archive: dict | None = None
    observations: list = field(default_factory=list)
    checks: set = field(default_factory=set)
    records: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)
    identity_hint: dict | None = None


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def visible_snapshot(path, spec, clock):
    if not path.exists():
        return None
    report = read_json(path)
    if report["spec"] != spec:
        raise ValueError(f"Unexpected input schema: {path}")
    return report if timestamp(report["checked_at_utc"]) <= clock else None


def archive_rows(root, clock):
    def read_rows(paths):
        return [row for path in sorted(paths)
                for row in json.loads(gzip.decompress(path.read_bytes()))["rows"]
                if row.get("captured_at_utc") and timestamp(row["captured_at_utc"]) <= clock]

    base = read_rows(root.glob("FR1_20*.json.gz"))
    overlays = read_rows((root / "licensed_overlays").glob("FR1_20*.json.gz"))
    return merge(base, overlays) if overlays else base


def add_archives(rows):
    fixtures = {}
    aliases = {}
    for row in rows:
        event = row["event_id"]
        if event in fixtures:
            raise ValueError(f"Duplicate Ligue 1 archive event: {event}")
        fixtures[event] = Fixture(archive=row)
    for event, fixture in fixtures.items():
        for alias in fixture.archive.get("event_aliases", []):
            previous = alias if alias in fixtures else aliases.setdefault(alias, event)
            if previous != event:
                message = f"Archive alias {alias} maps to multiple fixtures"
                fixtures[previous].conflicts.append(message)
                fixture.conflicts.append(message)
    return fixtures, aliases


def add_observations(fixtures, aliases, source, clock):
    source_time = timestamp(source["checked_at_utc"]) if source else None
    for row in (source or {}).get("reviews", []):
        event = row["event_id"]
        observation = row.get("observation")
        canonical = aliases.get(event, event)
        if observation is not None:
            if observation["league"] != LEAGUE or timestamp(observation["captured_at"]) > clock:
                continue
            fixture = fixtures.setdefault(canonical, Fixture())
            fixture.checks.add(row["status"])
            provider = observation.get("provider_event_id")
            if (observation["event_id"] != event or not provider
                    or observation.get("source_url") != f"{PROVIDER_URL}{provider}"
                    or timestamp(observation["captured_at"]) > source_time):
                fixture.conflicts.append("Confirmation event or provider provenance differs from its observation")
                fixture.identity_hint = observation
            elif row["status"] in ("confirmed", "date_conflict"):
                fixture.observations.append(observation)
        elif canonical in fixtures:
            fixtures[canonical].checks.add(row["status"])


def validate_pair(record, path, fixture):
    recorded = timestamp(record["recorded_at_utc"])
    start = timestamp(fixture["start_utc"])
    captured = timestamp(fixture["captured_at"])
    checked(record)
    if (record["spec"] != "paired-forward-forecast-v1" or path != forecast_path(path.parent.parent, fixture)
            or fixture["league"] != LEAGUE or fixture["status"] != "scheduled"
            or not fixture.get("provider_event_id")
            or fixture.get("source_url") != f"{PROVIDER_URL}{fixture['provider_event_id']}"
            or not captured <= recorded < start or recorded - captured > DAY
            or (start.date() - recorded.date()).days != 1):
        raise ValueError("Frozen record fixture, path or timing does not match the trial")
    if set(record["predictions"]) != {"reference", "candidate"}:
        raise ValueError("Frozen record lacks an exact model pair")
    for variant, model in (("reference", "football-opponent-v1"), ("candidate", "davidson-elo-v1")):
        prediction = record["predictions"][variant]
        if (prediction["model"] != model
                or any(prediction[key] != fixture[key] for key in ("league", "home", "away"))
                or timestamp(prediction["information_cutoff_utc"]) != recorded
                or timestamp(prediction["training_cutoff_utc_exclusive"]) != recorded.normalize()
                or prediction["class_labels"] != ["home", "draw", "away"]
                or len(prediction["probabilities"]) != 3 or type(prediction["eligible"]) is not bool):
            raise ValueError("Frozen model identity, class order or cutoff mismatch")
        validate([0], [prediction["probabilities"]])


def add_pairs(fixtures, aliases, root, report, clock):
    if report is None:
        return
    experiment = report["experiment_id"]
    if (len(experiment) != 64 or any(char not in "0123456789abcdef" for char in experiment)):
        raise ValueError("Invalid Ligue 1 experiment ID")
    cohort = root / "experiments" / experiment
    for path in sorted((cohort / "forecasts").glob("*.json")):
        record = read_json(path)
        if timestamp(record["recorded_at_utc"]) > clock:
            continue
        observed = record["fixture"]
        event = observed["event_id"]
        fixture = fixtures.setdefault(aliases.get(event, event), Fixture())
        try:
            if record["experiment_id"] != experiment:
                raise ValueError("Frozen record belongs to another experiment")
            validate_pair(record, path, observed)
        except (ValueError, KeyError, TypeError) as error:
            fixture.conflicts.append(f"Frozen record rejected: {error}")
            fixture.identity_hint = observed
        else:
            fixture.records.append(record)


def published_run(root, clock):
    report = visible_snapshot(root / "latest.json", "ligue1-davidson-shadow-report-v1", clock)
    if report is None:
        return None, None, "unknown"
    cohorts = [item for item in report["experiments"] if item.get("active_experiment")]
    if len(cohorts) != 1 or cohorts[0]["experiment_id"] != report["experiment_id"]:
        raise ValueError("Ligue 1 report has no unique active experiment")
    cutoff = timestamp(report["training_cutoff_utc_exclusive"])
    if (cutoff != cutoff.normalize() or cutoff > timestamp(report["checked_at_utc"])
            or timestamp(cohorts[0]["checked_at_utc"]) > timestamp(report["checked_at_utc"])):
        raise ValueError("Invalid Ligue 1 report chronology")
    state = "published" if cutoff.normalize() == clock.normalize() else "not_published"
    return report, cohorts[0], state


def provider_conflicts(fixtures):
    mapping = defaultdict(set)
    for event, fixture in fixtures.items():
        observations = [*fixture.observations, *(record["fixture"] for record in fixture.records)]
        for observation in observations:
            if observation.get("provider_event_id"):
                mapping[str(observation["provider_event_id"])].add(event)
    for provider, events in mapping.items():
        if len(events) > 1:
            for event in events:
                fixtures[event].conflicts.append(f"Provider {provider} maps to multiple archive fixtures")


def observation_signature(row):
    return tuple(timestamp(row[key]) if key == "start_utc" else row.get(key) for key in RESULT_FIELDS)


def published_skips(report, clock, event_ids):
    if report is None or timestamp(report["training_cutoff_utc_exclusive"]) != clock.normalize():
        return []
    return sorted({item["reason"] for item in report["skipped"] if item["event_id"] in event_ids})


def can_infer_pending(fixtures, report, cohort):
    if report is None:
        return False
    cutoff = timestamp(cohort["checked_at_utc"])
    events = {record["sha256"]: record["fixture"]["event_id"]
              for fixture in fixtures.values() for record in fixture.records
              if timestamp(record["recorded_at_utc"]) <= cutoff}
    settled = defaultdict(list)
    for row in cohort["rows"]:
        if row["league"] != LEAGUE or events.get(row["record_sha256"]) != row["event_id"]:
            return False
        settled[row["record_sha256"]].append(row["variant"])
    return (len(events) == report["verified_pairs"] == cohort["settled_games"] + cohort["pending"]
            and len(settled) == cohort["settled_games"]
            and all(sorted(variants) == ["candidate", "reference"] for variants in settled.values()))


def describe_fixture(event, fixture, reviews, held_providers, report, cohort,
                     source_errors, source_time, clock, window_start, window_end, pending_inferable):
    archive = fixture.archive or {}
    observations = fixture.observations
    observation = max(observations, key=lambda item: (
        timestamp(item["captured_at"]), str(item["provider_event_id"]),
    ), default=None)
    record = fixture.records[0] if len(fixture.records) == 1 else None
    frozen = record["fixture"] if record else None
    trusted = observation or frozen
    identity = trusted or archive or fixture.identity_hint
    provider = trusted.get("provider_event_id") if trusted else None
    provider = str(provider) if provider else None
    kickoff = timestamp(trusted["start_utc"]) if trusted else None
    membership = ("unknown" if kickoff is None else
                  "inside" if window_start <= kickoff < window_end else "outside")
    conflict = list(fixture.conflicts)
    if "ambiguous" in fixture.checks:
        conflict.append("Confirmation source could not select a unique fixture")
    if len({observation_signature(item) for item in observations}) > 1 or len(fixture.records) > 1:
        conflict.append("Conflicting confirmations or saved pairs for this fixture")
    if (archive and (observation or frozen)
            and (identity["home"], identity["away"], str(identity["season_year"]))
            != (archive["home"], archive["away"], archive["season"][:4])):
        conflict.append("Provider teams or season differ from the archive")
    if frozen and observation and (
            str(frozen["provider_event_id"]) != provider
            or any(frozen[key] != observation[key] for key in ("home", "away"))
            or timestamp(frozen["start_utc"]) != kickoff):
        conflict.append("Confirmed fixture differs from the frozen provider identity, teams or kickoff")
    evidence_ids = {event, *archive.get("event_aliases", []), *(item["event_id"] for item in observations)}
    if frozen:
        evidence_ids.add(frozen["event_id"])
    skips = published_skips(report, clock, evidence_ids)
    review = next((reviews[key] for key in sorted(evidence_ids) if key in reviews), None)
    if review is None:
        review = held_providers.get(provider)

    status, code, detail = decision(
        archive, observation, record, membership, conflict, review, cohort,
        source_errors, source_time, clock, skips, pending_inferable,
    )
    if status == "identity_conflict":
        identity = archive or identity
        kickoff, membership = None, "unknown"
    return dict(fixture_key=event, league=LEAGUE, event_id=event,
                provider_event_id=None if status == "identity_conflict" else provider,
                home=identity["home"], away=identity["away"],
                kickoff_utc=kickoff.isoformat() if kickoff is not None else None,
                window_membership=membership, status=status, reason_code=code, reason_detail=detail,
                forecast_sha256=record["sha256"] if record and status != "identity_conflict" and review is None else None,
                source_url=identity.get("source_url") if status != "identity_conflict" or archive else None,
                published_skip_reasons=skips)


def decision(archive, observation, record, membership, conflicts, review, cohort,
             source_errors, source_time, clock, skips, pending_inferable):
    if conflicts:
        return "identity_conflict", "identity_conflict", "; ".join(sorted(set(conflicts)))
    if review is not None:
        return "fixture_under_review", "review_registry", review.get("note") or review.get("status")
    if record:
        frozen_event = record["fixture"]["event_id"]
        cohort_time = timestamp(cohort["checked_at_utc"])
        rejected = [item["reason"] for item in cohort["rejected"] if item["event_id"] == frozen_event]
        if rejected:
            return "fixture_under_review", "settlement_rejected", "; ".join(rejected)
        settled = [item for item in cohort["rows"] if item["record_sha256"] == record["sha256"]]
        if (timestamp(record["fixture"]["start_utc"]) < cohort_time
                and sorted(item["variant"] for item in settled) == ["candidate", "reference"]
                and all(item["event_id"] == frozen_event and item["league"] == LEAGUE for item in settled)):
            return "pair_settled", None, None
        if (pending_inferable and not settled and cohort["pending"] > 0
                and timestamp(record["recorded_at_utc"]) <= cohort_time):
            return "pair_pending_final", None, None
        return "pair_verified", None, None
    if skips == ["Previously frozen fixture changed"]:
        return "identity_conflict", "published_fixture_changed", skips[0]
    if membership == "outside":
        return "outside_window", "outside_window", "Verified kickoff is outside the next UTC day"

    fixture_day = timestamp(observation["start_utc"]).date().isoformat() if observation else archive.get("date")
    if fixture_day:
        matching = [error.get("reason", "Fixture source reported an error") for error in source_errors
                    if str(error.get("date", "")).replace("-", "") == fixture_day.replace("-", "")]
        if matching:
            return "source_error", "dated_source_error", "; ".join(sorted(set(matching)))
    if observation is None:
        return "confirmation_missing", "confirmation_missing", "No usable independent UTC kickoff in this snapshot"
    if clock - timestamp(observation["captured_at"]) > DAY or clock - source_time > DAY:
        return "confirmation_stale", "confirmation_stale", "Independent fixture evidence is older than 24 hours"
    if observation["status"] != "scheduled":
        return "fixture_under_review", "fixture_not_scheduled", f"Provider status: {observation['status']}"
    if not archive:
        return "unknown", "archive_missing", "Independent fixture has no matching archive row"
    if skips == ["Fixture confirmation expired before freeze"]:
        return "confirmation_stale", "published_confirmation_expired", skips[0]
    if skips:
        issues = [issue for reason in skips for issue in ISSUE_BOUNDARY.split(reason)]
        history = all(HISTORY_REASON.fullmatch(issue) for issue in issues)
        return ("history_blocked" if history else "unknown",
                "published_history_block" if history else "published_skip", "; ".join(skips))
    return "unknown", "no_pair_evidence", "No published pair or fixture-specific skip at this cutoff"


def kickoff_audit(snapshot, reviews, held, held_providers, clock):
    report = visible_snapshot(snapshot / "football_ledger/latest.json", "football-daily-v1", clock)
    path = snapshot / "football_fixture_checks/settlement_finals.json"
    evidence = read_settlement_evidence(path)
    finals = settlement_finals(evidence, set(reviews) | set(held), {
        f"{LEAGUE}:{provider}" for provider in held_providers
    }, now=clock)
    by_event = {(item["league"], item["event_id"]): item for item in finals}
    by_provider = {(item["league"], str(item["provider_event_id"])): item for item in finals}
    counts = defaultdict(Counter)
    for row in (report or {}).get("forecasts", []):
        fixture = row["fixture"]
        league = fixture["league"]
        if row.get("fixture_review") or row["status"] == "fixture_review_required":
            counts[league]["fixture_review"] += 1
        if row["status"] != "publisher_final" or row.get("fixture_review") or fixture.get("verified_start_utc"):
            continue
        counts[league]["missing_verified_kickoff"] += 1
        provider = fixture.get("independent_fixture", {}).get("provider_event_id")
        fact = (by_provider.get((league, str(provider))) if provider
                else by_event.get((league, fixture["event_id"])))
        if not fact:
            counts[league]["no_independent_final"] += 1
            continue
        start = timestamp(fact["start_utc"])
        result = row["result"]
        if (any(fact[key] != fixture[key] for key in ("home", "away"))
                or start.date().isoformat() != fixture.get("date")
                or not timestamp(row["recorded_at_utc"]) < start
                or (fact["home_score"], fact["away_score"]) != (result["actual_home"], result["actual_away"])):
            counts[league]["evidence_needs_review"] += 1
        else:
            counts[league]["matching_independent_final"] += 1
    return dict(cutoff_utc=timestamp(report["checked_at_utc"]).isoformat() if report else None,
                by_league={league: dict(counter) for league, counter in sorted(counts.items())})


def run(root, as_of):
    clock = timestamp(as_of)
    day = clock.normalize()
    start, end = day + DAY, day + 2 * DAY
    data = Path(root) / "data"
    football = data / "football"
    source = visible_snapshot(data / "football_fixture_checks/latest.json", "football-fixture-confirmation-v1", clock)
    source_time = timestamp(source["checked_at_utc"]) if source else None
    errors = [error for error in (source or {}).get("errors", []) if error.get("league") in (None, LEAGUE)]
    source_state = ("unknown" if source is None else "stale" if clock - source_time > DAY
                    else "partial" if errors else "healthy")
    review_path = football / "fixture_reviews.json"
    registry = read_json(review_path)["reviews"] if review_path.exists() else {}
    reviews = {key: item for key, item in registry.items() if timestamp(item["checked_at_utc"]) <= clock}
    held = held_fixture_reviews(reviews)
    held_providers = {item["source_url"][len(PROVIDER_URL):]: item for item in held.values()
                      if item["league"] == LEAGUE and item["source_url"].startswith(PROVIDER_URL)}
    trial = data / "ligue1_davidson_shadow"
    report, cohort, run_state = published_run(trial, clock)
    fixtures, aliases = add_archives(archive_rows(football, clock))
    add_observations(fixtures, aliases, source, clock)
    add_pairs(fixtures, aliases, trial, report, clock)
    provider_conflicts(fixtures)
    pending_inferable = can_infer_pending(fixtures, report, cohort)
    first, last = day.date().isoformat(), (day + 8 * DAY).date().isoformat()
    rows = []
    for event, fixture in sorted(fixtures.items()):
        dates = [timestamp(item["start_utc"]).date().isoformat() for item in fixture.observations]
        if fixture.archive:
            dates.append(fixture.archive["date"])
        if fixture.identity_hint and fixture.identity_hint.get("start_utc"):
            dates.append(timestamp(fixture.identity_hint["start_utc"]).date().isoformat())
        if not fixture.records and not any(first <= date < last for date in dates):
            continue
        rows.append(describe_fixture(event, fixture, {**reviews, **held}, held_providers,
                                     report, cohort, errors, source_time, clock, start, end, pending_inferable))
    rows.sort(key=lambda row: (row["kickoff_utc"] is None, row["kickoff_utc"] or "", row["fixture_key"]))
    return dict(
        spec="ligue1-coverage-v1", as_of_utc=clock.isoformat(),
        source_checked_at_utc=source_time.isoformat() if source_time is not None else None,
        window_start_utc=start.isoformat(), window_end_utc=end.isoformat(),
        experiment_id=(report or {}).get("experiment_id"), run_state=run_state,
        run_checked_at_utc=timestamp(report["checked_at_utc"]).isoformat() if report else None,
        source_state=source_state,
        source_errors=errors, counts_by_status=dict(sorted(Counter(row["status"] for row in rows).items())),
        counts_by_window=dict(sorted(Counter(row["window_membership"] for row in rows).items())),
        fixtures=rows, kickoff_audit=kickoff_audit(data, reviews, held, held_providers, clock),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--as-of", help="Timezone-aware ISO cutoff (defaults to current UTC time)")
    parser.add_argument("--output", type=Path, help="New output file, otherwise stdout")
    args = parser.parse_args()
    try:
        value = run(args.root, args.as_of or pd.Timestamp.now(tz="UTC"))
        encoded = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
        else:
            print(encoded, end="")
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"Ligue 1 coverage failed: {error}\n")


if __name__ == "__main__":
    main()
