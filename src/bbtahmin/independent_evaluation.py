"""Read-only independent evaluation of canonical forecast exchange deliveries."""

from collections import Counter, defaultdict
from datetime import date

import numpy as np

from .experiment_metrics import losses, paired
from .forecast_exchange import (
    CLASSES, LIVE, _fixture, _index_finals, _index_pairs, _match_final, _text, _timestamp,
)


REPLICATES = 2000
SEED = 20261205
COVERAGES = (.25, .50, .75, 1.)
PROVENANCE = ("source_version", "input_snapshot_id", "code_version", "policy_id")
METRICS = ("accuracy", "log_loss", "brier")


def _check_feature_evidence(row, cutoff, team_ids):
    """Validate optional additional past-match evidence at the forecast freeze."""
    if "feature_evidence" not in row:
        return
    supplied = row["feature_evidence"]
    facts = supplied if isinstance(supplied, list) else [supplied]
    if not facts:
        raise ValueError("Empty feature evidence")
    for fact in facts:
        if not isinstance(fact, dict):
            raise ValueError("Invalid feature evidence")
        for field in ("feature", "competition", "team_id", "source_version", "source_event_id"):
            _text(fact.get(field), field)
        event = _timestamp(fact.get("event_utc"), "event_utc")
        observed = _timestamp(fact.get("first_seen_utc"), "first_seen_utc")
        if not event <= observed < cutoff:
            raise ValueError("Historical feature must be observed before forecast cutoff")
        if "provider_team_id" in fact or "provider" in fact:
            alias = (row["sport"], _text(fact.get("provider"), "provider"),
                     _text(fact.get("provider_team_id"), "provider_team_id"))
            if team_ids.setdefault(alias, fact["team_id"]) != fact["team_id"]:
                raise ValueError(f"Provider team identity conflict: {alias}")


def _first_records(predictions):
    """Validate all rounds and retain the first reference freeze in each panel."""
    rounds = defaultdict(list)
    providers = {}
    seasons = {}
    team_ids = {}
    for row in predictions:
        fixture, provider, _, _ = _fixture(row)
        sport, league, season, event_id = fixture
        canonical = sport, league, event_id
        if seasons.setdefault(canonical, season) != season:
            raise ValueError(f"Canonical ID crosses seasons: {canonical}")
        if provider is not None and providers.setdefault((sport, league, provider), canonical) != canonical:
            raise ValueError(f"Provider ID maps to multiple fixtures: {provider}")
        cutoff = _timestamp(row["cutoff_utc"], "cutoff_utc")
        _check_feature_evidence(row, cutoff, team_ids)
        rounds[cutoff].append(row)
        for field in PROVENANCE:
            _text(row.get(field), field)
        training = _timestamp(row.get("training_cutoff_utc"), "training_cutoff_utc")
        if training > cutoff:
            raise ValueError(f"Training cutoff is after the forecast: {canonical}")
        fit_cutoff = row.get("candidate_fit_cutoff_utc")
        if fit_cutoff is not None and _timestamp(fit_cutoff, "candidate_fit_cutoff_utc") > training:
            raise ValueError(f"Candidate fit cutoff follows the shared training cutoff: {canonical}")
        latest = row.get("latest_training_available_utc")
        if latest is None and row["cutoff_kind"] == LIVE:
            raise ValueError(f"Live training availability must be recorded: {canonical}")
        if latest is not None and _timestamp(latest, "latest_training_available_utc") >= training:
            raise ValueError(f"Training data must precede the exclusive training cutoff: {canonical}")
        if row["cutoff_kind"] == LIVE:
            if _timestamp(row.get("recorded_at_utc"), "recorded_at_utc") != cutoff:
                raise ValueError(f"Live recorded_at_utc must match cutoff: {canonical}")
        elif row.get("kickoff_utc") is None:
            latest_day = row.get("latest_training_match_date")
            if not isinstance(latest_day, str) or date.fromisoformat(latest_day) >= training.date():
                raise ValueError(f"Date-only training must stop before the training UTC day: {canonical}")
    retained = {}
    duplicates = Counter()
    for cutoff in sorted(rounds):
        for key, variants in _index_pairs(rounds[cutoff], allow_reference_only=True,
                                           allow_basketball_day_start=True).items():
            reference = variants["reference"][1]
            if "candidate" in variants:
                candidate = variants["candidate"][1]
                for field in ("source_version", "input_snapshot_id", "training_cutoff_utc",
                              "latest_training_available_utc", "latest_training_match_date", "feature_evidence"):
                    if reference.get(field) != candidate.get(field):
                        raise ValueError(f"Pair differs in {field}: {key}")
            else:
                _text(reference.get("candidate_missing_reason"), "candidate_missing_reason")
            if key in retained:
                duplicates[key] += 1
            else:
                retained[key] = variants
    return retained, duplicates


def _summary(rows, variant, sport):
    n = len(rows)
    if not n:
        return dict(games=0, correct=0, accuracy=None, log_loss=None, brier=None, accuracy_wilson_95=None)
    y = [r["outcome_index"] for r in rows]
    probabilities = np.array([r[variant]["probabilities"] for r in rows])
    scores = losses(y, probabilities)
    values = scores.mean(axis=0)
    if sport == "basketball":
        values[2] /= 2
    accuracy = values[0]
    z = 1.959963984540054
    denominator = 1 + z**2 / n
    center = (accuracy + z**2 / (2 * n)) / denominator
    radius = z * np.sqrt(accuracy * (1 - accuracy) / n + z**2 / (4 * n**2)) / denominator
    ancillary = {}
    if sport == "football":
        top_two = np.argsort(-probabilities, axis=1, kind="stable")[:, :2]
        ancillary["double_chance_correct"] = int(np.any(top_two == np.array(y)[:, None], axis=1).sum())
    return dict(games=n, correct=int(scores[:, 0].sum()), **ancillary,
                accuracy_wilson_95=[max(0., center - radius), min(1., center + radius)],
                **dict(zip(METRICS, values.tolist())))


def _compare(rows, sport):
    result = {"event_ids": [r["event_id"] for r in rows],
              "reference": _summary(rows, "reference", sport),
              "candidate": _summary(rows, "candidate", sport)}
    cells = Counter(r["cell"] for r in rows)
    result["cells"] = {name: cells[name] for name in ("both_correct", "both_wrong", "fixed", "broken")}
    result["net_additional_correct"] = cells["fixed"] - cells["broken"]
    if rows:
        evidence = [{"event_id": r["event_id"], "day": r["match_date"], "y": r["outcome_index"],
                     "variant": variant, "p": r[variant]["probabilities"]}
                    for r in rows for variant in ("reference", "candidate")]
        comparison = paired(evidence, "reference", "candidate", replicates=REPLICATES, seed=SEED)
        result["days"] = comparison["day_blocks"]
        result["changes"] = comparison["changes"]
        if sport == "basketball":
            brier = result["changes"]["brier"]
            brier["delta"] /= 2
            brier["day_block_95_interval"] = [value / 2 for value in brier["day_block_95_interval"]]
    return result


def _score_intervals(rows):
    output = {}
    for name, combine in (("total", sum), ("margin", lambda scores: scores[0] - scores[1])):
        field = f"{name}_interval_80"
        common = [r for r in rows if all(r[v].get(field) is not None for v in ("reference", "candidate"))]
        if not common:
            continue
        details = {"games": [], "summary": {}}
        for row in common:
            actual = combine(row["final"]["score"])
            item = dict(event_id=row["event_id"], actual=actual)
            for variant in ("reference", "candidate"):
                low, high = row[variant][field]
                width = high - low
                item[variant] = dict(covered=low <= actual <= high, width=width,
                                     below=actual < low, above=actual > high,
                                     interval_score=width + 10 * max(low - actual, actual - high, 0))
            details["games"].append(item)
        for variant in ("reference", "candidate"):
            details["summary"][variant] = {
                metric: sum(item[variant][metric] for item in details["games"]) / len(common)
                for metric in ("covered", "width", "interval_score")
            }
            details["summary"][variant].update(
                {tail: sum(item[variant][tail] for item in details["games"]) for tail in ("below", "above")})
        output[name] = details
    return output


def _cell(row):
    def correct(variant):
        probabilities = row[variant]["probabilities"]
        return probabilities.index(max(probabilities)) == row["outcome_index"]

    reference, candidate = correct("reference"), correct("candidate")
    return {(True, True): "both_correct", (False, False): "both_wrong",
             (False, True): "fixed", (True, False): "broken" }[reference, candidate]


def _slices(rows, sport, threshold):
    matched = [r for r in rows if r["status"] == "scored" and r["candidate"] is not None]
    threshold_rows = [r for r in matched if max(r["candidate"]["probabilities"]) >= threshold]
    selected = [r for r in matched if r["candidate"]["selected"]]
    fallback = []
    for row in rows:
        if row["status"] == "scored":
            effective = {**row, "candidate": row["candidate"] or row["reference"]}
            fallback.append({**effective, "cell": _cell(effective)})
    ranked = {variant: sorted(matched, key=lambda r: (-max(r[variant]["probabilities"]), r["event_id"]))
              for variant in ("reference", "candidate")}
    equal = []
    for fraction in COVERAGES:
        n = int(np.ceil(len(matched) * fraction))
        a, b = (ranked[variant][:n] for variant in ("reference", "candidate"))
        common = {r["event_id"] for r in a} & {r["event_id"] for r in b}
        equal.append(dict(fraction=fraction, reference_event_ids=[r["event_id"] for r in a],
                          candidate_event_ids=[r["event_id"] for r in b],
                          reference=_summary(a, "reference", sport), candidate=_summary(b, "candidate", sport),
                          paired_overlap=_compare([r for r in matched if r["event_id"] in common], sport)))
    return dict(all_matched=_compare(matched, sport), candidate_threshold=_compare(threshold_rows, sport),
                candidate_selected=_compare(selected, sport), reference_fallback=_compare(fallback, sport),
                equal_coverage=equal, score_intervals_80=_score_intervals(matched),
                confidence_filtered_ids=[r["event_id"] for r in matched
                                         if max(r["candidate"]["probabilities"]) < threshold],
                reference_selected_ids=[r["event_id"] for r in matched if r["reference"]["selected"]])


def _weighted_intervals(league_rows, comparisons, weights, scope, sport):
    """Draw the same UTC-day blocks for every league, holding league weights fixed."""
    by_day = defaultdict(lambda: defaultdict(lambda: np.zeros(4)))
    for league in weights:
        ids = set(comparisons[league][scope]["event_ids"])
        rows = [row for row in league_rows[league] if row["event_id"] in ids]
        outcome = [r["outcome_index"] for r in rows]
        reference = [r["reference"]["probabilities"] for r in rows]
        candidate = [(r["candidate"] or r["reference"])["probabilities"] for r in rows]
        differences = losses(outcome, candidate) - losses(outcome, reference)
        if sport == "basketball":
            differences[:, 2] /= 2
        for row, delta in zip(rows, differences, strict=True):
            block = by_day[row["match_date"]][league]
            block[0] += 1
            block[1:] += delta
    blocks = np.array([[by_day[day][league] for league in weights] for day in sorted(by_day)])
    rng = np.random.default_rng(SEED)
    samples = []
    for _ in range(REPLICATES):
        totals = blocks[rng.integers(len(blocks), size=len(blocks))].sum(axis=0)
        if (totals[:, 0] > 0).all():
            samples.append(np.average(totals[:, 1:] / totals[:, :1], axis=0, weights=list(weights.values())))
    intervals = None if len(samples) < .95 * REPLICATES else dict(zip(
        METRICS, np.quantile(samples, [.025, .975], axis=0).T.tolist()))
    return dict(usable_replicates=len(samples), day_block_95_intervals=intervals)


def evaluate(predictions, finals, policy, as_of, baseline):
    """Evaluate candidate and reference on the same fixtures, with explicit missing evidence."""
    clock = _timestamp(as_of, "as_of")
    raw_freeze = policy.get("frozen_at_utc")
    policy_frozen = _timestamp(raw_freeze, "frozen_at_utc") if raw_freeze is not None else None
    if policy_frozen is not None and policy_frozen > clock:
        raise ValueError("Policy freeze follows the evaluation cutoff")
    pairs, duplicates = _first_records(predictions)
    if not pairs:
        raise ValueError("At least one reference forecast is required")
    indexed = _index_finals(finals)
    source_finals = {(r["cutoff_kind"], r["sport"], r["league"], r["season"], r["event_id"]): r
                     for r in finals}
    panels = defaultdict(list)
    for key, variants in sorted(pairs.items()):
        kind, experiment, period, lead, sport, league, season, event_id = key
        reference = variants["reference"]
        candidate = variants.get("candidate")
        provider, day, kickoff, cutoff = reference[0]
        if (kind == LIVE and (policy_frozen is None or policy_frozen > cutoff)) or clock < cutoff:
            raise ValueError(f"Forecast/policy falls outside the evaluation chronology: {key}")
        final = _match_final(key, reference, indexed)
        status = "missing_final"
        row = dict(event_id=event_id, match_date=day.isoformat(), provider_event_id=provider,
                   kickoff_utc=kickoff.isoformat() if kickoff is not None else None,
                   cutoff_utc=cutoff.isoformat(), repeat_forecasts=duplicates[key],
                   reference=reference[1], candidate=candidate[1] if candidate else None)
        if final is not None:
            seen, outcome = final
            if day > clock.date() or (seen is not None and seen > clock):
                status = "late_final"
            else:
                status = "scored"
                row["final"] = source_finals[(kind, sport, league, season, event_id)]
                row["outcome_index"] = CLASSES[sport].index(outcome)
                if row["candidate"] is not None:
                    row["cell"] = _cell(row)
        row["status"] = status
        panels[(kind, experiment, period, lead, sport, season, league)].append(row)
    results = []
    weighted_groups = defaultdict(dict)
    for (*group, league), rows in panels.items():
        kind, experiment, period, lead, sport, season = group
        threshold = policy["confidence_thresholds"][sport][league]
        if type(threshold) not in (int, float) or not 0 <= threshold <= 1:
            raise ValueError(f"Invalid confidence threshold: {sport}/{league}")
        days = sorted({r["match_date"] for r in rows})
        split = days[len(days) // 2]
        details = _slices(rows, sport, threshold)
        weighted_groups[tuple(group)][league] = details
        results.append(dict(cutoff_kind=kind, experiment=experiment, period=period, lead_days=lead,
                            sport=sport, season=season, league=league, confidence_threshold=threshold,
                            counts={status: sum(r["status"] == status for r in rows)
                                    for status in ("scored", "missing_final", "late_final")},
                            missing_candidate_ids=[r["event_id"] for r in rows if r["candidate"] is None],
                            **details, split_utc_date=split,
                            halves={label: _slices([r for r in rows if (r["match_date"] >= split) == later],
                                                  sport, threshold)
                                    for label, later in (("earlier", False), ("later", True))},
                            fixtures=rows))
    weighted = []
    for group, leagues in weighted_groups.items():
        sport = group[4]
        weights = {league: data["model"]["n"]
                   for league, data in baseline["sports"][sport]["leagues"].items() if data["model"]["n"]}
        summaries = {}
        for scope in ("all_matched", "candidate_threshold", "candidate_selected", "reference_fallback"):
            eligible = {league: n for league, n in weights.items()
                        if league in leagues and leagues[league][scope]["reference"]["games"]}
            if eligible:
                total_weight = sum(eligible.values())
                means = {variant: {
                    metric: sum(weight * leagues[league][scope][variant][metric]
                                for league, weight in eligible.items()) / total_weight
                    for metric in METRICS} for variant in ("reference", "candidate")}
                summaries[scope] = dict(baseline_games_covered=total_weight,
                    baseline_games_total=sum(weights.values()), baseline_counts=eligible,
                    normalized_weights={league: weight / total_weight for league, weight in eligible.items()},
                    missing_baseline_leagues=sorted(weights.keys() - eligible.keys()),
                    changes={metric: means["candidate"][metric] - means["reference"][metric]
                             for metric in METRICS},
                    **_weighted_intervals({league: panels[(*group, league)] for league in eligible},
                                          leagues, eligible, scope, sport), **means)
        weighted.append(dict(group=list(group), scopes=summaries))
    pooled = defaultdict(list)
    sport_periods = defaultdict(list)
    for (kind, experiment, _, lead, sport, _, league), rows in panels.items():
        pooled[kind, experiment, lead, sport, league].extend(rows)
    for (kind, experiment, period, lead, sport, season, league), rows in panels.items():
        sport_periods[kind, experiment, period, lead, sport, season].extend(
            {**row, "event_id": f"{league}/{row['event_id']}"} for row in rows)
    pooled_results = []
    for (kind, experiment, lead, sport, league), rows in sorted(pooled.items()):
        if len({row["event_id"] for row in rows}) != len(rows):
            # A second named period may intentionally repeat the same cohort.
            continue
        threshold = policy["confidence_thresholds"][sport][league]
        days = sorted({r["match_date"] for r in rows})
        split = days[len(days) // 2]
        pooled_results.append(dict(
            cutoff_kind=kind, experiment=experiment, lead_days=lead, sport=sport, league=league,
            **_slices(rows, sport, threshold),
            halves={label: _slices([r for r in rows if (r["match_date"] >= split) == later], sport, threshold)
                    for label, later in (("earlier", False), ("later", True))}))
    sport_period_results = []
    for (kind, experiment, period, lead, sport, season), rows in sorted(sport_periods.items()):
        matched = [row for row in rows if row["status"] == "scored" and row["candidate"]]
        selected = [row for row in matched if row["candidate"]["selected"]]
        days = sorted({row["match_date"] for row in rows})
        split = days[len(days) // 2]
        sport_period_results.append(dict(
            cutoff_kind=kind, experiment=experiment, period=period, lead_days=lead,
            sport=sport, season=season, all_matched=_compare(matched, sport),
            candidate_selected=_compare(selected, sport), split_utc_date=split,
            halves={label: {
                "all_matched": _compare([r for r in matched if (r["match_date"] >= split) == later], sport),
                "candidate_selected": _compare([r for r in selected if (r["match_date"] >= split) == later], sport),
            } for label, later in (("earlier", False), ("later", True))}))
    return dict(spec="independent-paired-evaluation-v1", as_of_utc=clock.isoformat(), policy=policy,
                bootstrap=dict(unit="UTC match day", seed=SEED, replicates=REPLICATES),
                baseline_cutoff_utc=baseline["data_cutoff_utc"], panels=results, fixed_weights=weighted,
                pooled_leagues=pooled_results, sport_periods=sport_period_results)
