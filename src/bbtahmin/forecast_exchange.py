"""Validate and compare independent forecast deliveries without writing ledgers."""

from collections import defaultdict
from datetime import date
from math import isfinite
import re
from urllib.parse import urlsplit

from .experiment_metrics import metrics, paired
from .quality import timestamp

PREDICTION_SPEC = "forecast-exchange-prediction-v1"
FINAL_SPEC = "forecast-exchange-final-v1"
CLASSES = {"football": ("home", "draw", "away"), "basketball": ("home", "away")}
ARCHIVE = "hypothetical_archive"
LIVE = "live_frozen"
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})")


def _text(value, field):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field} must be a nonempty string without surrounding whitespace")
    return value


def _timestamp(value, field):
    if not isinstance(value, str) or TIMESTAMP.fullmatch(value) is None:
        raise ValueError(f"{field} must be an ISO timestamp with a UTC offset")
    try:
        return timestamp(value)
    except ValueError:
        raise ValueError(f"{field} must be an ISO timestamp with a UTC offset") from None


def _number(value):
    try:
        return type(value) in (int, float) and isfinite(value)
    except OverflowError:
        return False


def _fixture(row):
    if "provider_event_id" not in row or "kickoff_utc" not in row:
        raise ValueError("provider_event_id and kickoff_utc must be explicit, using null when unavailable")
    sport, league, season, event_id = (_text(row.get(key), key)
                                        for key in ("sport", "league", "season", "event_id"))
    if sport not in CLASSES:
        raise ValueError(f"Unsupported sport: {sport}")
    provider = row.get("provider_event_id")
    if provider is not None:
        _text(provider, "provider_event_id")
    raw_day = _text(row.get("match_date"), "match_date")
    try:
        match_day = date.fromisoformat(raw_day)
    except ValueError:
        raise ValueError("match_date must be YYYY-MM-DD") from None
    if raw_day != match_day.isoformat():
        raise ValueError("match_date must be YYYY-MM-DD")
    raw_kickoff = row.get("kickoff_utc")
    kickoff = _timestamp(raw_kickoff, "kickoff_utc") if raw_kickoff is not None else None
    if kickoff is not None and kickoff.date() != match_day:
        raise ValueError("kickoff_utc and match_date disagree in UTC")
    return (sport, league, season, event_id), provider, match_day, kickoff


def _validate_prediction(row):
    if row.keys() & {"score", "outcome", "actual_home", "actual_away", "first_final_observed_utc"}:
        raise ValueError("Final outcomes belong in a separate file")
    sport = row.get("sport")
    labels = CLASSES[sport]
    if row.get("class_labels") != list(labels):
        raise ValueError(f"class_labels must be {list(labels)}")
    probabilities = row.get("probabilities")
    if (not isinstance(probabilities, list) or len(probabilities) != len(labels)
            or any(not _number(p) or not 0 <= p <= 1 for p in probabilities)
            or abs(sum(probabilities) - 1) > 1e-8):
        raise ValueError("Expected finite normalized probabilities in class order")
    if type(row.get("selected")) is not bool:
        raise ValueError("selected must be boolean")
    _text(row.get("model_id"), "model_id")
    scores = [row.get(name) for name in ("expected_home", "expected_away")]
    if any(score is not None for score in scores) and not all(
            _number(score) and score >= 0 for score in scores):
        raise ValueError("Score expectations require two finite nonnegative team scores")
    for key in ("total_interval_80", "margin_interval_80"):
        value = row.get(key)
        if value is not None and (
                not isinstance(value, list) or len(value) != 2
                or not all(map(_number, value)) or value[0] > value[1]
                or row.get("nominal_coverage") != .8):
            raise ValueError(f"{key} requires ordered finite bounds and nominal_coverage=0.8")
    if row.get("nominal_coverage") not in (None, .8):
        raise ValueError("nominal_coverage must be 0.8 when supplied")


def _evidence_kind(row):
    kind = row.get("cutoff_kind")
    if kind not in (ARCHIVE, LIVE):
        raise ValueError("Unsupported cutoff_kind")
    return kind


def _remember_provider(providers, fixture, provider):
    if provider is not None:
        key = (*fixture[:2], provider)
        if providers.setdefault(key, fixture) != fixture:
            raise ValueError(f"Provider event ID maps to multiple fixtures: {key}")


def _index_pairs(predictions, *, allow_reference_only=False, allow_basketball_day_start=False):
    pairs = defaultdict(dict)
    providers = {}
    for row in predictions:
        if row.get("spec") != PREDICTION_SPEC:
            raise ValueError("Unsupported prediction spec")
        fixture, provider, day, kickoff = _fixture(row)
        kind = _evidence_kind(row)
        cutoff = _timestamp(row.get("cutoff_utc"), "cutoff_utc")
        lead = row.get("lead_days")
        if type(lead) is not int or lead < 0 or (day - cutoff.date()).days != lead:
            raise ValueError("lead_days must match the UTC calendar-day difference")
        if kickoff is None:
            day_start_replay = (allow_basketball_day_start and fixture[0] == "basketball"
                                and kind == ARCHIVE and cutoff == cutoff.normalize())
            if kind == LIVE or (lead == 0 and not day_start_replay):
                raise ValueError("A real kickoff is required for live or same-day predictions")
        elif cutoff >= kickoff:
            raise ValueError("Forecast cutoff must precede kickoff")
        if kind == LIVE and provider is None:
            raise ValueError("Live predictions require a provider event ID")
        _validate_prediction(row)
        experiment = _text(row.get("experiment"), "experiment")
        period = _text(row.get("period"), "period")
        variant = row.get("variant")
        if variant not in ("reference", "candidate"):
            raise ValueError("variant must be reference or candidate")
        _remember_provider(providers, fixture, provider)
        key = (kind, experiment, period, lead, *fixture)
        if variant in pairs[key]:
            raise ValueError(f"Duplicate {variant} forecast for {key}")
        pairs[key][variant] = ((provider, day, kickoff, cutoff), row)
    if not pairs:
        raise ValueError("At least one forecast pair is required")
    for key, variants in pairs.items():
        if allow_reference_only and variants.keys() == {"reference"}:
            continue
        if len(variants) != 2:
            raise ValueError(f"Missing paired variant for {key}")
        if variants["reference"][0] != variants["candidate"][0]:
            raise ValueError(f"Pair differs in provider ID, match date, kickoff or cutoff for {key}")
        if variants["reference"][1]["model_id"] == variants["candidate"][1]["model_id"]:
            raise ValueError(f"Reference and candidate model IDs must differ for {key}")
    return pairs


def _index_finals(finals):
    indexed = {}
    providers = {}
    for row in finals:
        if row.get("spec") != FINAL_SPEC:
            raise ValueError("Unsupported final spec")
        fixture, provider, day, kickoff = _fixture(row)
        kind = _evidence_kind(row)
        source = urlsplit(_text(row.get("source"), "source"))
        if source.scheme != "https" or not source.hostname:
            raise ValueError("Final source must be an HTTPS URL")
        if "first_final_observed_utc" not in row:
            raise ValueError("first_final_observed_utc must be explicit, using null for undated archive evidence")
        raw_seen = row["first_final_observed_utc"]
        seen = _timestamp(raw_seen, "first_final_observed_utc") if raw_seen is not None else None
        if kind == LIVE and (provider is None or seen is None or kickoff is None):
            raise ValueError("Live finals require provider identity, kickoff and a final observation time")
        if seen is not None and (seen.date() < day or (kickoff is not None and seen <= kickoff)):
            raise ValueError("A final observation must follow kickoff")
        score = row.get("score")
        if not isinstance(score, list) or len(score) != 2 or any(type(n) is not int or n < 0 for n in score):
            raise ValueError("Final score requires two nonnegative integers")
        home, away = score
        if fixture[0] == "basketball" and (min(score) == 0 or home == away):
            raise ValueError("Basketball finals require positive scores and a winner")
        key = (kind, *fixture)
        if key in indexed:
            raise ValueError(f"Duplicate final for {key}")
        _remember_provider(providers, fixture, provider)
        indexed[key] = (provider, day, kickoff, seen, "home" if home > away else "away" if home < away else "draw")
    return indexed


def _match_final(key, reference, indexed_finals):
    kind, _, _, _, sport, league, season, event_id = key
    final = indexed_finals.get((kind, sport, league, season, event_id))
    if final is None:
        return None
    provider, day, kickoff, cutoff = reference[0]
    final_provider, final_day, final_kickoff, seen, outcome = final
    if (day != final_day or (provider is not None and final_provider is not None and provider != final_provider)
            or (kickoff is not None and final_kickoff is not None and kickoff != final_kickoff)
            or (kind == LIVE and (provider != final_provider or kickoff != final_kickoff or seen <= cutoff))):
        raise ValueError(f"Final differs in provider ID, match date, kickoff or timing for {key}")
    return seen, outcome


def verify_delivery(predictions, finals=(), *, require_finals=False):
    """Pair one candidate and reference per fixture, and score exact matched finals."""
    pairs = _index_pairs(predictions)
    indexed_finals = _index_finals(finals)
    groups = defaultdict(list)
    counts = defaultdict(int)
    used_finals = set()
    for key, variants in sorted(pairs.items()):
        kind, experiment, period, lead, sport, league, season, event_id = key
        group = (kind, experiment, period, lead, sport, league, season)
        counts[group] += 1
        day = variants["reference"][0][1]
        final_key = (kind, sport, league, season, event_id)
        final = _match_final(key, variants["reference"], indexed_finals)
        if final is None:
            if require_finals:
                raise ValueError(f"No matching {kind} final for {key}")
            continue
        _, outcome = final
        used_finals.add(final_key)
        for variant, (_, row) in variants.items():
            groups[group].append(dict(
                event_id=event_id, day=day.isoformat(), variant=variant,
                y=CLASSES[sport].index(outcome), p=row["probabilities"], selected=row["selected"],
            ))

    panels = []
    for group, count in sorted(counts.items()):
        kind, experiment, period, lead, sport, league, season = group
        scored = groups.get(group, [])
        panel = dict(cutoff_kind=kind, experiment=experiment, period=period, lead_days=lead,
                     sport=sport, league=league, season=season, paired_fixtures=count,
                     scored_fixtures=len(scored) // 2, pending_finals=count - len(scored) // 2)
        if scored:
            comparison = paired(scored, "reference", "candidate")
            # Whole-panel confidence rankings are an archive diagnostic. This
            # verifier measures recorded selected flags rather than reselecting.
            panel["changes"] = comparison["changes"]
            panel["days"] = comparison["day_blocks"]
            for variant in ("reference", "candidate"):
                subset = [row for row in scored if row["variant"] == variant]
                result = metrics([row["y"] for row in subset], [row["p"] for row in subset],
                                 [row["selected"] for row in subset])
                panel[variant] = {key: result[key] for key in ("all", "selected", "coverage")}
        panels.append(panel)
    return dict(spec="forecast-exchange-audit-v1", paired_fixtures=len(pairs),
                distinct_fixtures=len({key[4:] for key in pairs}), matched_finals=len(used_finals),
                unused_finals=len(indexed_finals) - len(used_finals),
                brier_convention="Sum over classes; divide basketball Brier by two for the live scorecard convention.",
                panels=panels)
