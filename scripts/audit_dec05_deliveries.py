"""Independently read and score the two 5 December research deliveries."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.special import expit, logit

from bbtahmin.football.data import load as load_football
from bbtahmin.forecast_exchange import ARCHIVE, CLASSES, FINAL_SPEC, PREDICTION_SPEC
from bbtahmin.independent_evaluation import evaluate
from scripts.evaluate_improvement_basketball import load as load_basketball
from scripts.evaluate_football_draw import adjust_close_draw


AS_OF = "2026-12-06T00:00:00Z"
BASE = "6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7"
BASKET_CODE = "99c916e"
FOOT_CODE = "43cb2960b5a00ed5c65e3ac290885f32952a3349"


def digest(data):
    return sha256(data).hexdigest()


def verified_manifest(package, name):
    manifest = json.loads(package.read(name))
    for member, claimed in manifest.items():
        if digest(package.read(member)) != claimed:
            raise ValueError(f"Delivery checksum mismatch: {member}")
    return digest(package.read(name))


def read_lines(package, name):
    return [json.loads(line) for line in package.read(name).splitlines()]


def midnight(day):
    return f"{day}T00:00:00Z"


def basketball(package):
    manifest = verified_manifest(package, "manifest.json")
    predictions, finals, audits = [], [], {}
    for league in ("E", "KBL", "ARG_LNB"):
        audit = json.loads(package.read(f"agent2/{league}-audit.json"))
        archive, source_hashes = load_basketball(league)
        if source_hashes != audit["inputs"]:
            raise ValueError(f"Repository basketball archives differ from delivered hashes: {league}")
        games = {g.mac_id: g for g in archive.itertuples()}
        days = sorted({g.tarih_utc.date().isoformat() for g in games.values() if min(g.ev_skor, g.dep_skor) > 0})
        research_rows = list(csv.DictReader(StringIO(package.read(f"agent2/{league}.csv").decode("utf8"))))
        audit["input_rows"] = len(research_rows)
        audit["without_kickoff"] = 0
        audit["delivery_exclusions"] = []
        audit["interval_policy_counts"] = dict(Counter(row["interval_policy"] for row in research_rows))
        original_intervals = defaultdict(list)
        audits[league] = audit
        is_interval = league == "ARG_LNB"
        candidate = "arg-lnb-asymmetric-signed-total-v1" if is_interval else "team-margin-residual-logit-v1"
        for row in research_rows:
            event, day, season = row["event_id"], row["day"], row["season"]
            g = games[event]
            score = [int(g.ev_skor), int(g.dep_skor)]
            if (g.ev, g.dep, g.tarih_utc.date().isoformat(), g.sezon,
                score[0] - score[1], sum(score), int(score[0] > score[1])) != (
                    row["home"], row["away"], day, season, int(row["actual_margin"]),
                    int(row["actual_total"]), int(row["y"])):
                raise ValueError(f"Basketball archive differs from the delivery: {league}/{event}")
            p = float(row["p"])
            change = float(row["beta"]) * float(row["signal"])
            candidate_p = expit(logit(np.clip(p, 1e-15, 1 - 1e-15)) + change) if change else p
            if abs(float(row["candidate_p"]) - candidate_p) > 1e-12:
                raise ValueError(f"Delivered basketball probability disagrees with the coefficients: {event}")
            if is_interval:
                actual = sum(score)
                for variant, columns in (("reference", ("lo", "hi")), ("candidate", ("candidate_lo", "candidate_hi"))):
                    low, high = (float(row[column]) for column in columns)
                    width = high - low
                    original_intervals[variant].append((low <= actual <= high, actual < low, actual > high, width,
                                                       width + 10 * max(low - actual, actual - high, 0)))
            kickoff = g.tarih_utc.isoformat() if g.date_precision not in ("day", "date") else None
            audit["without_kickoff"] += kickoff is None
            if kickoff and g.tarih_utc == g.tarih_utc.normalize():
                audit["delivery_exclusions"].append(dict(
                    event_id=event, kickoff_utc=kickoff, reason="cutoff_equals_timestamped_kickoff"))
                continue
            identity = dict(sport="basketball", league=league, season=season, event_id=event,
                            provider_event_id=None, match_date=day, kickoff_utc=kickoff, cutoff_kind=ARCHIVE)
            source = getattr(g, "source_url", None) or getattr(g, "kaynak", None)
            if not isinstance(source, str) or not source.startswith("https://"):
                source = f"https://github.com/Bluetwinklez/basketbol-tahmin/blob/{BASE}/{next(iter(source_hashes))}"
            finals.append(dict(**identity, spec=FINAL_SPEC, score=score, source=source,
                               first_final_observed_utc=None))
            expectation, margin = float(row["total"]), float(row["margin"])
            base = dict(**identity, spec=PREDICTION_SPEC, period=season, lead_days=0,
                        experiment=candidate, cutoff_utc=midnight(day), training_cutoff_utc=midnight(day),
                        latest_training_match_date=days[bisect_left(days, day) - 1],
                        source_version=BASE, input_snapshot_id=digest(json.dumps(source_hashes, sort_keys=True).encode()),
                        code_version=BASKET_CODE, policy_id="58d23f249d628f0e859dddd9aaf218cd2b77c2cf",
                        class_labels=list(CLASSES["basketball"]), expected_home=(expectation + margin) / 2,
                        expected_away=(expectation - margin) / 2, nominal_coverage=.8,
                        margin_interval_80=[float(row["margin_lo"]), float(row["margin_hi"])])
            for variant, probability, bounds, model in (
                ("reference", "p", ("lo", "hi"), row["model"]),
                ("candidate", "candidate_p", ("candidate_lo", "candidate_hi"), candidate),
            ):
                home = float(row[probability])
                predictions.append(dict(**base, variant=variant, model_id=model, probabilities=[home, 1 - home],
                                        selected=max(home, 1 - home) >= .65,
                                        total_interval_80=[float(row[x]) for x in bounds],
                                        interval_policy=row["interval_policy"] if variant == "candidate" else "reference"))
        if original_intervals:
            audit["all_delivered_totals_descriptive"] = {}
            for variant, values in original_intervals.items():
                covered, below, above, width, winkler = zip(*values)
                audit["all_delivered_totals_descriptive"][variant] = dict(
                    n=len(values), coverage=float(np.mean(covered)), below=sum(below), above=sum(above),
                    width=float(np.mean(width)), interval_score=float(np.mean(winkler)))
    return predictions, finals, dict(manifest_sha256=manifest, leagues=audits)


def football(package):
    manifest = verified_manifest(package, "sha256.json")
    inputs = read_lines(package, "archive-inputs.jsonl")
    skips = read_lines(package, "archive-skips.jsonl")
    indexed = {(r["league"], r["event_id"]): r for r in inputs}
    if len(indexed) != len(inputs):
        raise ValueError("Ambiguous football training/replay fixture IDs")
    archive = load_football()
    archive_rows = {(r.league, r.event_id): r for r in archive.itertuples() if r.status == "final"}
    days = {league: sorted(set(group.date)) for league, group in archive.groupby("league")}
    for key, r in indexed.items():
        g = archive_rows[key]
        if (g.date, g.home, g.away, int(g.home_goals), int(g.away_goals), g.source_url) != (
                r["day"], r["home"], r["away"], r["h"], r["a"], r["source"]):
            raise ValueError(f"Football archive differs from delivered training/replay fixture: {key}")
    finals = read_lines(package, "finals.jsonl")
    for final in finals:
        r = indexed[final["league"], final["event_id"]]
        if (final["match_date"], final["season"], final["score"], final["source"]) != (
                r["day"], r["season"], [r["h"], r["a"]], r["source"]):
            raise ValueError(f"Football final disagrees with archive input: {final['event_id']}")
    predictions = read_lines(package, "predictions.jsonl")
    seasons = json.loads(package.read("archive-summary.json"))["periods"]
    source_id = digest(package.read("archive-inputs.jsonl"))
    comparator = []
    for pred in predictions:
        r = indexed[pred["league"], pred["event_id"]]
        if pred["cutoff_utc"] != midnight(r["forecast_day"]) or (
                pred["variant"] == "reference" and pred["probabilities"] != r["p"]):
            raise ValueError(f"Football forecast disagrees with replay input: {r['event_id']}")
        cutoff = r["training_day"]
        league_days = days[pred["league"]]
        pred.update(training_cutoff_utc=midnight(cutoff),
                    latest_training_match_date=league_days[bisect_left(league_days, cutoff) - 1],
                    source_version=BASE, input_snapshot_id=source_id, code_version=FOOT_CODE,
                    policy_id="c651414", expected_home=r["lh"], expected_away=r["la"])
        training = seasons[pred["season"]]
        if pred["variant"] == "candidate":
            base = np.array(r["p"])
            features = [1., r["lh"] + r["la"] - 2.5, abs(r["lh"] - r["la"])]
            base[1] *= np.exp(np.dot(features, training["coefficients"]))
            if not np.allclose(base / base.sum(), pred["probabilities"], atol=1e-12, rtol=0):
                raise ValueError("Delivered football probabilities disagree with the frozen coefficients")
            pred["candidate_fit_cutoff_utc"] = midnight(training["training_cutoff_exclusive"])
            prior = adjust_close_draw(np.array([r["p"]]), training["previous_form_coefficients"],
                                      np.array([r["lh"] + r["la"]]))[0].tolist()
            comparator.append(dict(pred, experiment="previous-goal-context-form-replay",
                                   model_id="previous-goal-context-form-replay", probabilities=prior,
                                   selected=max(prior) >= .65))
        else:
            comparator.append(dict(pred, experiment="previous-goal-context-form-replay"))
    reasons = defaultdict(Counter)
    for row in skips:
        reasons[row["league"], row["season"]][row["reason"]] += 1
    return predictions + comparator, finals, dict(manifest_sha256=manifest, input_sha256=source_id,
                                     archive_input_count=len(inputs), skipped_count=len(skips),
                                     archive_skips=skips,
                                     excluded_by_league=[dict(league=league, season=season, reasons=counts)
                                                         for (league, season), counts in sorted(reasons.items())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--basketball", required=True, type=Path)
    parser.add_argument("--football", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    baseline = Path("docs/kanit/live_scorecard/scorecard.json")
    result = {}
    for sport, read in (("basketball", basketball), ("football", football)):
        path = getattr(args, sport)
        with ZipFile(path) as package:
            predictions, finals, audit = read(package)
        leagues = sorted({p["league"] for p in predictions})
        policy = dict(frozen_at_utc=None, confidence_thresholds={sport: {league: .65 for league in leagues}},
                      evidence="exploratory_retrospective",
                      selection_note=("Independent diagnostic threshold from the existing general policy; "
                                      "the basketball delivery did not record selection flags."
                                      if sport == "basketball" else "The producer's fixed confidence threshold."))
        result[sport] = evaluate(predictions, finals, policy, AS_OF, json.loads(baseline.read_bytes()))
        result[sport]["delivery"] = dict(zip_sha256=digest(path.read_bytes()), **audit)
    result["baseline_sha256"] = digest(baseline.read_bytes())
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
