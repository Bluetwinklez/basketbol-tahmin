"""Reconcile the published active shadow reports with their frozen forecast files."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path

from bbtahmin.independent_evaluation import _compare, _cell
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, checksum, forecast_path, _snapshot_code_sha256


def read(path):
    return json.loads(path.read_bytes())


def audit(root):
    path = root / "latest.json"
    published = read(path)
    identity = published["experiment_id"]
    if (root / "active.json").exists() and read(root / "active.json")["experiment_id"] != identity:
        raise ValueError("Published report disagrees with active experiment pointer")
    report, = [r for r in published["experiments"] if r["experiment_id"] == identity]
    directory = root / "experiments" / identity
    protocol = checked(read(directory / "protocol.json"))
    snapshot = json.loads(gzip.decompress((directory / "source_snapshot.json.gz").read_bytes()))
    expected_hash = protocol.get("prediction_code_sha256") or protocol["source_code_sha256"]
    if protocol["sha256"] != identity or _snapshot_code_sha256(snapshot["files"]) != expected_hash:
        raise ValueError("Frozen protocol or source snapshot mismatch")
    records = {}
    for file in sorted((directory / "forecasts").glob("*.json")):
        record = checked(read(file))
        fixture = record["fixture"]
        if record["experiment_id"] != identity or file != forecast_path(directory, fixture):
            raise ValueError(f"Frozen pair identity mismatch: {file}")
        if timestamp(record["recorded_at_utc"]) <= timestamp(report["checked_at_utc"]):
            records[record["sha256"]] = record
    published_pairs = defaultdict(dict)
    for row in report["rows"]:
        resolved = published_pairs[row["record_sha256"]]
        if row["variant"] in resolved:
            raise ValueError("Duplicate result variant")
        resolved[row["variant"]] = row

    groups = defaultdict(list)
    fixtures = []
    datasets = {}
    rejected = {r["event_id"]: r["reason"] for r in report["rejected"]}
    counters = defaultdict(Counter)
    for digest, record in records.items():
        fixture = record["fixture"]
        league, event = fixture["league"], fixture["event_id"]
        predictions = record["predictions"]
        sport = "basketball" if len(predictions["reference"]["class_labels"]) == 2 else "football"
        result = published_pairs.get(digest)
        status = "scored" if result else "rejected" if event in rejected else "pending"
        counters[sport, league][status] += 1
        dataset_id = checksum(record["datasets"])
        datasets.setdefault(dataset_id, record["datasets"])
        entry = dict(sport=sport, league=league, event_id=event, status=status,
                     kickoff_utc=fixture["start_utc"], recorded_at_utc=record["recorded_at_utc"],
                     forecast_sha256=digest, input_snapshot_id=dataset_id,
                     predictions=predictions)
        if status == "rejected":
            entry["rejection"] = rejected[event]
        if result:
            a, b = result["reference"], result["candidate"]
            for variant, saved in result.items():
                prediction = predictions[variant]
                if (saved["league"], saved["event_id"], saved["p"], saved["selected"]) != (
                        league, event, prediction["probabilities"], prediction["eligible"]):
                    raise ValueError(f"Published result differs from frozen pair: {event}")
            if (a["y"], a["day"], a["source_url"]) != (b["y"], b["day"], b["source_url"]):
                raise ValueError(f"Published final differs across roles: {event}")
            row = dict(event_id=event, match_date=a["day"], outcome_index=a["y"], **predictions)
            row["cell"] = _cell(row)
            groups[sport, league].append(row)
            entry["published_outcome"] = dict(class_index=a["y"], match_date=a["day"], source=a["source_url"])
        fixtures.append(entry)
    if (set(published_pairs) - records.keys() or len(published_pairs) != report["settled_games"]
            or len(records) - len(published_pairs) != report["pending"]):
        raise ValueError("Published cohort totals do not reconcile")
    by_league = []
    published_leagues = {x["league"]: x for x in report["leagues"]}
    for (sport, league), counts in sorted(counters.items()):
        league_rows = groups[sport, league]
        published_group = published_leagues.get(league, {})
        by_league.append(dict(sport=sport, league=league, counts=counts,
                              comparison=_compare(league_rows, sport),
                              selected=_compare([row for row in league_rows if row["candidate"]["eligible"]], sport),
                              reference_selected=sum(row["reference"]["eligible"] for row in league_rows),
                              published_stability=published_group.get("temporal_stability", []),
                              promotion_review_eligible=published_group.get("promotion_review_eligible", False)))
    return dict(experiment_id=identity, code_sha256=expected_hash, report_sha256=sha256(path.read_bytes()).hexdigest(),
                checked_at_utc=report["checked_at_utc"], policy=protocol["policy"],
                scored=report["settled_games"], pending_without_rejection=report["pending"] - len(rejected),
                rejected=report["rejected"], by_league=by_league, fixtures=fixtures, input_snapshots=datasets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {name: audit(args.root / name) for name in ("improvement_shadow", "ligue1_davidson_shadow")}
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
