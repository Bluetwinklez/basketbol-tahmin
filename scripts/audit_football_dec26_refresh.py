"""Compare two pregame research receipts without changing the frozen match cohort."""
import argparse
import hashlib
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path

CLASSES = ("home", "draw", "away")
EXPECTED = {"EN1": 7, "EN2": 12}
IDENTITY = ("event_id", "provider_event_id", "league", "home", "away",
            "start_utc", "reference_recorded_at_utc", "reference_payload_sha256",
            "provider_id", "reference")
FIELDS = ("market", "fixed_blend")


def timestamp(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None or t.utcoffset().total_seconds() != 0:
        raise ValueError("UTC timestamp required")
    return t


def indexed(receipt):
    if receipt["status"] != "pregame_research_only" or receipt["scored"] != 0:
        raise ValueError("Expected unscored research receipt")
    rows = receipt["pairs"]
    if Counter(r["league"] for r in rows) != EXPECTED:
        raise ValueError("Wrong league coverage")
    if len({r["event_id"] for r in rows}) != len(rows) or len({r["provider_event_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate identity")
    for row in rows:
        if not timestamp(row["reference_recorded_at_utc"]) < timestamp(row["observed_at_utc"]) < timestamp(row["start_utc"]):
            raise ValueError("Not pregame")
        source = receipt["source_evidence"][row["league"]]
        if timestamp(source["observed_at_utc"]) != timestamp(row["observed_at_utc"]):
            raise ValueError("Observation time disagreement")
        for field in ("reference", *FIELDS):
            p = row[field]
            if set(p) != set(CLASSES) or any(type(p[k]) not in (int, float) or not 0 < p[k] < 1 for k in CLASSES) or not math.isclose(sum(p.values()), 1, abs_tol=1e-8):
                raise ValueError("Invalid probability vector")
        w = [row["reference"][k] ** .1 * row["market"][k] ** .9 for k in CLASSES]
        if any(not math.isclose(row["fixed_blend"][k], v / sum(w), abs_tol=1e-12) for k, v in zip(CLASSES, w, strict=True)):
            raise ValueError("Blend differs from registered rule")
    return {r["event_id"]: r for r in rows}


def compare(old, new):
    a, b = indexed(old), indexed(new)
    if a.keys() != b.keys():
        raise ValueError("Changed cohort")
    rows = []
    for key in sorted(a):
        prior, later = a[key], b[key]
        if any(prior[k] != later[k] for k in IDENTITY):
            raise ValueError("Original forecast or fixture changed")
        if timestamp(prior["observed_at_utc"]) >= timestamp(later["observed_at_utc"]):
            raise ValueError("Refresh must be later")
        result = {"event_id": key, "league": prior["league"]}
        for field in FIELDS:
            result[field] = {
                "max_absolute_probability_change": max(abs(prior[field][k] - later[field][k]) for k in CLASSES),
                "top_class_changed": max(CLASSES, key=prior[field].__getitem__) != max(CLASSES, key=later[field].__getitem__),
            }
        rows.append(result)
    summary = {}
    for league in ("all", *EXPECTED):
        cohort = [r for r in rows if league == "all" or league == r["league"]]
        summary[league] = {"n": len(cohort), **{
            field: {
                "vectors_changed": sum(r[field]["max_absolute_probability_change"] > 1e-12 for r in cohort),
                "top_classes_changed": sum(r[field]["top_class_changed"] for r in cohort),
                "maximum_change": max(r[field]["max_absolute_probability_change"] for r in cohort),
            } for field in FIELDS}}
    return {"status": "research_only_unscored", "scored": 0, "summary": summary, "rows": rows}


def run(old_path, new_path):
    before, after = old_path.read_bytes(), new_path.read_bytes()
    return dict(compare(json.loads(before), json.loads(after)),
                earlier_receipt_sha256=hashlib.sha256(before).hexdigest(),
                later_receipt_sha256=hashlib.sha256(after).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("earlier", type=Path)
    parser.add_argument("later", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.earlier, args.later), indent=2, sort_keys=True, allow_nan=False))
