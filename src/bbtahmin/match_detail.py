"""Read forecast evidence from fixed local ledgers and export verified native pairs."""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import json
import os
import re

from .check_delta import CheckReader
from .football.daily import digest as football_digest
from .football.fixture_confirmation import SETTLEMENT_FILE, settlement_finals
from .forecast_exchange import CLASSES, FINAL_SPEC, LIVE, PREDICTION_SPEC, verify_delivery
from .prospective import verify as verify_basketball
from .quality import timestamp
from .shadow import checked, forecast_path


NATIVE_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError)
SHADOW_DIRS = ("data/ligue1_davidson_shadow", "data/improvement_shadow")
PRODUCTION_DIRS = {
    "football": ("data/football_ledger/forecasts",),
    "basketball": ("data/basketball_ledger/forecasts", "data/argentina_ledger/forecasts", "docs/kanit/prospective"),
}
COVERAGE = "data/ligue1_coverage/latest.json"
IDENTIFIER = re.compile(r"[A-Za-z0-9_.:-]{1,160}")
SHA256 = re.compile(r"[a-f0-9]{64}")


class EvidenceError(ValueError):
    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code, self.status = code, status


def safe_source(value):
    if not isinstance(value, str) or not value or any(char.isspace() or ord(char) < 32 for char in value):
        return None
    try:
        source = urlsplit(value)
        if source.scheme == "https" and source.hostname and not (source.username or source.password):
            return value
    except ValueError:
        pass
    return None


def iso(value):
    return timestamp(value).isoformat() if value else None


def key(sport, fixture):
    return sport, fixture["league"], fixture["event_id"]


def provider(fixture):
    value = fixture.get("provider_event_id") or (fixture.get("independent_fixture") or {}).get("provider_event_id")
    return str(value) if type(value) in (int, str) and value else None


def kickoff(fixture, sport, *, shadow=False):
    return iso(fixture.get("start_utc") if shadow or sport == "basketball" else fixture.get("verified_start_utc"))


def names(fixture):
    return {side: fixture.get(f"{side}_name") or fixture[side] for side in ("home", "away")}


@dataclass(frozen=True)
class Native:
    path: Path
    sport: str
    fixture: dict
    recorded: object
    listed_digest: str | None
    experiment: str | None = None

    @property
    def identity(self):
        return key(self.sport, self.fixture)


@lru_cache(maxsize=8192)
def list_metadata(path, stamp, sport, experiment):
    # A listing cache never certifies evidence. The detail path rereads and hashes the saved bytes.
    raw = json.loads(path.read_text(encoding="utf-8"))
    recorded = timestamp(raw["recorded_at_utc"])
    if experiment:
        labels = raw.get("predictions", {}).get("reference", {}).get("class_labels")
        kind = "basketball" if labels == list(CLASSES["basketball"]) else "football"
        if sport in (None, kind):
            return (Native(path, kind, raw["fixture"], recorded, raw.get("sha256"), experiment),)
        return ()
    fixtures = [raw["fixture"]] if sport == "football" else [item["fixture"] for item in raw["forecasts"]]
    return tuple(Native(path, sport, f, recorded, raw.get("payload_sha256")) for f in fixtures)


class Ledger:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.unreadable = 0
        self.production = defaultdict(list)
        self.pairs = defaultdict(list)
        self.football_rows = defaultdict(list)
        self.basketball_finals = defaultdict(list)
        self.shadow_publications = [self.optional(f"{folder}/latest.json") for folder in SHADOW_DIRS]
        self.coverage = self.coverage_report()

    def read(self, path):
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(self.root):
            raise ValueError("Ledger path is outside the workspace")
        return json.loads(resolved.read_text(encoding="utf-8"))

    def optional(self, relative):
        path = self.root / relative
        if not path.exists():
            return None
        try:
            return self.read(path)
        except NATIVE_ERRORS:
            self.unreadable += 1
            return None

    def scan(self, sport=None):
        for kind, folders in PRODUCTION_DIRS.items():
            if sport and sport != kind:
                continue
            for folder in folders:
                self.index_directory(self.root / folder, kind)
        for folder in SHADOW_DIRS:
            for directory in (self.root / folder).glob("experiments/*/forecasts"):
                experiment = directory.parent.name
                if SHA256.fullmatch(experiment):
                    self.index_directory(directory, sport, experiment)
        if sport in (None, "football"):
            report = self.optional("data/football_ledger/latest.json")
            if isinstance(report, dict) and report.get("spec") == "football-daily-v1":
                for row in report.get("forecasts", []):
                    try:
                        self.football_rows[key("football", row["fixture"])].append(row)
                    except NATIVE_ERRORS:
                        self.unreadable += 1
        if sport in (None, "basketball"):
            reader = CheckReader(self.read)
            for path in sorted((self.root / "data/basketball_ledger").glob("check_*.json")):
                try:
                    report = reader.read(path)
                    if report["spec"] == "daily-research-v1":
                        for batch in report["settlements"]:
                            for result in batch["games"]:
                                if result["status"] == "final":
                                    self.basketball_finals[batch["forecast_sha256"], result["event_id"]].append(
                                        (batch["checked_at_utc"], result))
                except NATIVE_ERRORS:
                    self.unreadable += 1

    def index_directory(self, directory, sport, experiment=None):
        try:
            directory = directory.resolve(strict=True)
            if not directory.is_relative_to(self.root):
                raise ValueError("Ledger directory is outside the workspace")
            target = self.pairs if experiment else self.production
            with os.scandir(directory) as entries:
                for item in entries:
                    if not item.name.endswith(".json") or not item.is_file(follow_symlinks=False):
                        continue
                    try:
                        stat = item.stat(follow_symlinks=False)
                        stamp = stat.st_mtime_ns, stat.st_size, stat.st_ino
                        for record in list_metadata(Path(item.path), stamp, sport, experiment):
                            target[record.identity].append(record)
                    except NATIVE_ERRORS:
                        self.unreadable += 1
        except FileNotFoundError:
            pass
        except NATIVE_ERRORS:
            self.unreadable += 1

    def native(self, entry):
        raw = self.read(entry.path)
        if entry.experiment:
            checked(raw)
            protocol = checked(self.read(entry.path.parent.parent / "protocol.json"))
            if (raw.get("spec") != "paired-forward-forecast-v1"
                    or raw["experiment_id"] != entry.experiment or protocol["sha256"] != entry.experiment
                    or forecast_path(entry.path.parent.parent, raw["fixture"]) != entry.path):
                raise ValueError("Unexpected shadow ledger identity")
            fixture, prediction, digest = raw["fixture"], raw["predictions"], raw["sha256"]
            lead = protocol.get("policy", {}).get("utc_lead_days")
            if lead is not None and (timestamp(fixture["start_utc"]).date() - entry.recorded.date()).days != lead:
                raise EvidenceError("pair_mismatch", "The freeze date is outside the experiment horizon.")
        elif entry.sport == "football":
            payload = dict(raw)
            digest = payload.pop("payload_sha256")
            if raw.get("spec") != "football-prospective-v1" or football_digest(payload) != digest:
                raise ValueError("Invalid football checksum")
            fixture, prediction = raw["fixture"], raw["prediction"]
        else:
            if raw.get("spec") != "prospective-v1":
                raise ValueError("Unexpected basketball ledger")
            verify_basketball(raw)
            item, = [item for item in raw["forecasts"] if key("basketball", item["fixture"]) == entry.identity]
            fixture, prediction, digest = item["fixture"], item["prediction"], raw["payload_sha256"]
        if fixture != entry.fixture or timestamp(raw["recorded_at_utc"]) != entry.recorded:
            raise ValueError("Ledger changed while reading")
        return fixture, prediction, digest

    def coverage_report(self):
        report = self.optional(COVERAGE)
        if not isinstance(report, dict) or report.get("spec") != "ligue1-coverage-v1":
            return None
        try:
            rows = report["fixtures"]
            if not isinstance(rows, list):
                return None
            normalized = [{k: row.get(k) if isinstance(row.get(k), str) else None for k in (
                "fixture_key", "league", "event_id", "provider_event_id", "home", "away",
                "window_membership", "status", "reason_code", "reason_detail", "forecast_sha256",
            )} | {"kickoff_utc": iso(row.get("kickoff_utc")), "source_url": safe_source(row.get("source_url"))}
                          for row in rows]
            unique = {row["fixture_key"] for row in normalized}
            if len(unique) != len(rows) or any(not isinstance(k, str) or not k for k in unique):
                return None
            counts = defaultdict(int)
            for row, source_row in zip(normalized, rows, strict=True):
                reasons = source_row.get("published_skip_reasons")
                if isinstance(reasons, list):
                    row["published_skip_reasons"] = [
                        reason for reason in reasons if isinstance(reason, str) and reason.strip()
                    ]
                counts[row["status"] or "unknown"] += 1
            header = {k: report.get(k) for k in ("spec", "experiment_id", "run_state", "source_state")}
            header.update({k: iso(report.get(k)) for k in (
                "as_of_utc", "source_checked_at_utc", "window_start_utc", "window_end_utc")})
            return dict(header, counts_by_status=dict(counts), fixtures=normalized,
                        inside=sum(row["window_membership"] == "inside" for row in normalized),
                        unknown=sum(row["window_membership"] == "unknown" for row in normalized))
        except NATIVE_ERRORS:
            return None

    def coverage_for(self, identity, fixture):
        if not self.coverage or not provider(fixture):
            return None
        matches = [row for row in self.coverage["fixtures"]
                   if (row["league"], row["event_id"]) == identity[1:]
                   and row["provider_event_id"] == provider(fixture)]
        return matches[0] if len(matches) == 1 else None

    def list_status(self, entry):
        if entry.sport == "football":
            rows = self.football_rows[entry.identity]
            if any(row.get("fixture_review") or row.get("status") == "fixture_review_required" for row in rows):
                return "fixture_review"
            if any(row.get("status") == "publisher_final" for row in rows):
                return "reported_final"
        return "pending"

    def listing(self, sport, league, status, search, offset):
        data, leagues = [], set()
        for identity in self.production.keys() | self.pairs.keys():
            entry = self.first(self.production[identity] or self.pairs[identity])
            fixture = entry.fixture
            leagues.add(identity[1])
            stage = ("reported_final" if entry.sport == "basketball"
                     and (entry.listed_digest, identity[2]) in self.basketball_finals
                     else self.list_status(entry))
            try:
                start = kickoff(fixture, entry.sport, shadow=bool(entry.experiment))
                teams = names(fixture)
            except NATIVE_ERRORS:
                self.unreadable += 1
                continue
            row = dict(sport=entry.sport, league=identity[1], event_id=identity[2], **teams,
                       kickoff_utc=start, match_date=fixture.get("date"), final_status=stage)
            if ((league and identity[1] != league) or (status and status != stage)
                    or (search and search not in " ".join(
                        [identity[2], *map(str, teams.values()), provider(fixture) or ""]).casefold())):
                continue
            data.append(row)
        data.sort(key=lambda row: (row["kickoff_utc"] or row["match_date"] or "", row["league"], row["event_id"]),
                  reverse=True)
        return dict(spec="scorecard-match-list-v1", matches=data[offset:offset + 40], total=len(data),
                    offset=offset, leagues=sorted(leagues), unreadable=self.unreadable,
                    coverage=self.coverage if sport in (None, "football") else None,
                    shadow_published=any(isinstance(report, dict) for report in self.shadow_publications))

    @staticmethod
    def first(entries):
        return min(entries, key=lambda item: (item.recorded, item.path.name))

    def final(self, entry, fixture, digest):
        start = kickoff(fixture, entry.sport, shadow=bool(entry.experiment))
        if entry.sport == "basketball":
            candidates = []
            for cutoff, result in self.basketball_finals[digest, fixture["event_id"]]:
                if (any(result.get(side) != fixture[side] for side in ("home", "away"))
                        or not start or not timestamp(start) < timestamp(result["captured_at"]) <= timestamp(cutoff)):
                    return dict(status="final_conflict")
                candidates.append((timestamp(result["captured_at"]), result))
            if not candidates:
                return dict(status="pending")
            if len({(r["actual_home"], r["actual_away"]) for _, r in candidates}) != 1:
                return dict(status="final_conflict")
            seen, result = min(candidates, key=lambda pair: pair[0])
            score = [result["actual_home"], result["actual_away"]]
            if any(type(value) is not int or value <= 0 for value in score) or score[0] == score[1]:
                return dict(status="final_conflict")
            return result_info(score, seen.isoformat(), result.get("result_source"))
        rows = self.football_rows[entry.identity]
        basic = self.list_status(entry)
        if basic == "fixture_review":
            return dict(status=basic)
        raw = self.optional(f"data/football_fixture_checks/{SETTLEMENT_FILE}")
        if not isinstance(raw, dict) or raw.get("spec") != "football-settlement-evidence-v1" or not provider(fixture):
            return dict(status=basic)
        provider_id = provider(fixture)
        provider_key = f"{fixture['league']}:{provider_id}"
        observations = raw["fixtures"].get(provider_key, [])
        # Another provider key may claim the same archive fixture.
        fact = next((fact for fact in settlement_finals(raw)
                     if (fact["league"], fact["event_id"]) == entry.identity[1:]
                     and str(fact["provider_event_id"]) == provider_id
                     and fact in observations), None)
        if fact is None:
            return dict(status="final_conflict" if any(f.get("status") == "final" for f in observations) else basic)
        score = [fact["home_score"], fact["away_score"]]
        if (not start or iso(fact["start_utc"]) != start
                or any(fact.get(side) != fixture[side] for side in ("home", "away"))
                or not entry.recorded < timestamp(start) < timestamp(fact["captured_at"])
                or any([row["result"]["actual_home"], row["result"]["actual_away"]] != score
                       for row in rows if row.get("status") == "publisher_final")
                or fact.get("source_url") != f"https://www.espn.com/soccer/game/_/gameId/{provider_id}"):
            return dict(status="final_conflict")
        return result_info(score, iso(fact["captured_at"]), fact["source_url"])

    def detail(self, identity, experiment):
        production = self.production.get(identity, [])
        pair_entries = self.pairs.get(identity, [])
        if not production and not pair_entries:
            same_id = [item for item in self.production.keys() | self.pairs.keys() if item[2] == identity[2]]
            if same_id:
                raise EvidenceError("identity_mismatch", "Select the matching sport and league.")
            raise EvidenceError("match_not_found", "No saved forecast matches this fixture.", 404)
        production_entry = self.first(production) if production else None
        primary = production_entry or self.first(pair_entries)
        versions = sorted({entry.experiment for entry in pair_entries})
        if experiment and experiment not in versions:
            raise EvidenceError("pair_not_found", "This experiment has no pair for the selected fixture.", 404)
        selected = experiment or (versions[0] if len(versions) == 1 else None)
        published = (isinstance(self.shadow_publications[0], dict) if identity[1] == "FR1"
                     else isinstance(self.shadow_publications[1], dict))
        pair_state = "choose_experiment" if versions and not selected else (
            "pair_missing" if published else "ledger_not_published")
        production_model, exchange, final_row, native_pair = None, [], None, None
        start = kickoff(primary.fixture, primary.sport, shadow=bool(primary.experiment))
        final = dict(status="pending")
        if production_entry:
            fixture, native, digest = self.native(production_entry)
            production_model = view_model(native, production_entry, digest, "production")
            final = self.final(production_entry, fixture, digest)
        if selected:
            try:
                native_pair, exchange, final, final_row = self.paired_detail(
                    pair_entries, selected, production_entry, start)
                pair_state = "verified"
            except EvidenceError as error:
                if not production_entry:
                    raise
                pair_state = error.code
            except NATIVE_ERRORS:
                if not production_entry:
                    raise
                pair_state = "record_corrupt"
        fixture = primary.fixture
        source = safe_source((fixture.get("independent_fixture") or {}).get("source_url") or fixture.get("source_url"))
        body = dict(spec="scorecard-match-detail-v1", sport=identity[0], league=identity[1], event_id=identity[2],
                    **names(fixture), kickoff_utc=start, match_date=fixture.get("date"), source_url=source,
                    provider_event_id=provider(fixture), production=production_model, final=final,
                    pair=native_pair, pair_state=pair_state, experiments=versions,
                    coverage=self.coverage_for(identity, fixture) or (
                        self.coverage_for(identity, {"provider_event_id": native_pair["provider_event_id"]})
                        if native_pair else None), final_exportable=final_row is not None)
        return body, exchange, final_row

    def paired_detail(self, entries, experiment, production, original_start):
        matches = [entry for entry in entries if entry.experiment == experiment]
        if len(matches) != 1:
            raise EvidenceError("ambiguous_pair", "Multiple records claim this fixture in the selected experiment.")
        entry, = matches
        fixture, predictions, digest = self.native(entry)
        if production and (any(fixture[k] != production.fixture[k] for k in ("home", "away"))
                or (original_start and original_start != kickoff(fixture, entry.sport, shadow=True))
                or (provider(production.fixture) and provider(fixture) != provider(production.fixture))):
            raise EvidenceError("identity_mismatch", "The shadow and production records identify different fixtures.")
        exchange = exchange_pair(entry, fixture, predictions, digest)
        final = self.final(entry, fixture, digest)
        final_row = None
        if final["status"] == "verified_final":
            common = {k: exchange[0][k] for k in ("sport", "league", "season", "event_id", "provider_event_id",
                                                  "match_date", "kickoff_utc", "cutoff_kind")}
            final_row = dict(common, spec=FINAL_SPEC, score=final["score"],
                             first_final_observed_utc=final["observed_at_utc"], source=final["source_url"])
            verify_delivery(exchange, [final_row])
        native = dict(experiment_id=experiment, native_sha256=digest, recorded_at_utc=entry.recorded.isoformat(),
                      kickoff_utc=exchange[0]["kickoff_utc"], provider_event_id=provider(fixture),
                      source_url=safe_source(fixture["source_url"]),
                      models=[view_model(predictions[role], entry, digest, role) for role in ("reference", "candidate")])
        return native, exchange, final, final_row


def result_info(score, observed, source):
    url = safe_source(source)
    if not url or any(type(value) is not int or value < 0 for value in score):
        return dict(status="final_conflict")
    return dict(status="verified_final", score=score, observed_at_utc=observed, source_url=url)


def view_model(prediction, entry, digest, role):
    labels = list(CLASSES[entry.sport])
    fields = ("lig", "ev", "dep") if entry.sport == "basketball" and not entry.experiment else ("league", "home", "away")
    if any(field in prediction and prediction[field] != entry.fixture[fixture_field]
           for field, fixture_field in zip(fields, ("league", "home", "away"), strict=True)):
        raise ValueError("Native prediction teams disagree with the saved fixture")
    if entry.experiment:
        probabilities = prediction["probabilities"]
    elif entry.sport == "football":
        probabilities = [prediction["probabilities"][label] for label in labels]
    else:
        p = prediction["ev_kazanir"]
        probabilities = [p, 1 - p]
    if (len(probabilities) != len(labels)
            or any(type(p) not in (int, float) or not isfinite(p) or not 0 <= p <= 1 for p in probabilities)
            or abs(sum(probabilities) - 1) > 1e-8):
        raise ValueError("Invalid native probabilities")
    start = kickoff(entry.fixture, entry.sport, shadow=bool(entry.experiment))
    if start and entry.recorded >= timestamp(start):
        raise ValueError("Native record follows kickoff")
    return dict(role=role, model_id=prediction["model"], class_labels=labels, probabilities=probabilities,
                recorded_at_utc=entry.recorded.isoformat(), native_sha256=digest, hash_verified=True,
                training_cutoff=prediction.get("training_cutoff_utc_exclusive")
                or prediction.get("training_cutoff_exclusive") or prediction.get("training_cutoff"),
                expected_home=prediction.get("expected_home", prediction.get("expected_home_goals", prediction.get("ev_skor"))),
                expected_away=prediction.get("expected_away", prediction.get("expected_away_goals", prediction.get("dep_skor"))),
                margin_interval_80=prediction.get("margin_interval_80", prediction.get("fark_80")),
                total_interval_80=prediction.get("total_interval_80", prediction.get("total_goals_80", prediction.get("toplam_80"))))


def exchange_pair(entry, fixture, predictions, digest):
    if set(predictions) != {"reference", "candidate"} or not provider(fixture) or not safe_source(fixture.get("source_url")):
        raise EvidenceError("pair_mismatch", "The shadow record lacks both roles, a provider ID, or a valid fixture source.")
    start = timestamp(fixture["start_utc"])
    frozen = entry.recorded
    year = fixture.get("season_year")
    season = fixture.get("season") or (f"{year}-{(year + 1) % 100:02d}" if type(year) is int else None)
    rows, training = [], set()
    for role in ("reference", "candidate"):
        own = predictions[role]
        if (any(own[k] != fixture[k] for k in ("league", "home", "away"))
                or (own.get("event_id") and own["event_id"] != fixture["event_id"])
                or (own.get("provider_event_id") and str(own["provider_event_id"]) != provider(fixture))
                or timestamp(own["information_cutoff_utc"]) != frozen):
            raise EvidenceError("pair_mismatch", "The shadow roles disagree on fixture identity or UTC cutoff.")
        if own.get("training_cutoff_utc_exclusive"):
            training.add(iso(own["training_cutoff_utc_exclusive"]))
        else:
            training.add(None)
        shown = view_model(own, entry, digest, role)
        row = dict(spec=PREDICTION_SPEC, sport=entry.sport, league=fixture["league"], season=season,
                   event_id=fixture["event_id"], provider_event_id=provider(fixture), match_date=start.date().isoformat(),
                   kickoff_utc=start.isoformat(), cutoff_kind=LIVE, cutoff_utc=frozen.isoformat(),
                   experiment=entry.experiment, period="forward", lead_days=(start.date() - frozen.date()).days,
                   variant=role, model_id=shown["model_id"], class_labels=own["class_labels"],
                   probabilities=own["probabilities"], selected=own["eligible"])
        for field in ("expected_home", "expected_away", "margin_interval_80", "total_interval_80"):
            if shown[field] is not None:
                row[field] = shown[field]
        if "margin_interval_80" in row or "total_interval_80" in row:
            row["nominal_coverage"] = .8
        rows.append(row)
    if len(training) != 1 or any(value is not None and timestamp(value) > frozen for value in training):
        raise EvidenceError("pair_mismatch", "The shadow roles disagree on the training cutoff.")
    if rows[0]["model_id"] == rows[1]["model_id"]:
        raise EvidenceError("pair_model_same", "The shared exchange requires two distinct recorded model IDs.")
    verify_delivery(rows)
    return rows


def api(root, query, mode):
    try:
        params = parse_qs(query, keep_blank_values=True, max_num_fields=8)
    except ValueError:
        raise EvidenceError("invalid_query", "Too many match filters.", 400) from None
    allowed = {"sport", "league", "status", "q", "offset"} if mode == "list" else {
        "sport", "league", "event_id", "experiment"}
    if params.keys() - allowed or any(len(value) != 1 or len(value[0]) > 160 for value in params.values()):
        raise EvidenceError("invalid_query", "Use a single value for each supported match filter.", 400)
    values = {k: v[0] for k, v in params.items()}
    sport, league = values.get("sport"), values.get("league")
    if ((sport and sport not in CLASSES) or (league and not IDENTIFIER.fullmatch(league))):
        raise EvidenceError("invalid_query", "Choose a supported sport and league.", 400)
    if mode != "list" and (not sport or not league or not IDENTIFIER.fullmatch(values.get("event_id", ""))
                           or (values.get("experiment") and not SHA256.fullmatch(values["experiment"]))):
        raise EvidenceError("invalid_query", "A complete fixture identity is required.", 400)
    ledger = Ledger(root)
    ledger.scan(sport)
    if mode == "list":
        offset = values.get("offset", "0")
        if not re.fullmatch(r"[0-9]{1,7}", offset):
            raise EvidenceError("invalid_query", "Invalid result offset.", 400)
        return ledger.listing(sport, league, values.get("status"), values.get("q", "").strip().casefold(), int(offset))
    body, exchange, final = ledger.detail((sport, league, values["event_id"]), values.get("experiment"))
    if mode == "detail":
        return body
    if not exchange:
        raise EvidenceError(body["pair_state"], "Select an available verified shadow pair before exporting.")
    if mode == "final" and final is None:
        raise EvidenceError("verified_final_missing", "A matching independently verified final is not available.", 404)
    rows = exchange if mode == "predictions" else [final]
    return "".join(json.dumps(row, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n"
                   for row in rows).encode("utf-8")
