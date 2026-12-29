"""Read-only pregame archive concordance audit for the published rating-stack pairs.

This does not alter or filter the registered 500-pair experiment. A missing equal-input
receipt is not evidence of leakage. Run alongside the daily refresh, before the next archive
change, to capture evidence for new pairs. No outcomes are read.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.daily import digest
from bbtahmin.football.data import load
from bbtahmin.football_rating_stack import LABELS, fixture_features, load_coefficients
from bbtahmin.quality import timestamp
from bbtahmin.shadow import save_new
from scripts.run_football_stack_shadow import (
    CODE, START, file_hash, ledger_forecasts, saved_pairs, stack_probabilities,
)


def classify(pair, base, normalized_hash, archive_hash, code_hash, clock):
    """No timestamp inference from file mtimes or a later capture."""
    if not pair["kickoff_utc"]:
        return "no_exact_kickoff"
    if not timestamp(base["recorded_at_utc"]) <= timestamp(pair["recorded_at_utc"]) <= clock:
        raise ValueError("Pair or base is in the future")
    if clock >= timestamp(pair["kickoff_utc"]):
        return "kickoff_passed"
    if pair["hashes"]["code_sha256"] != code_hash:
        return "candidate_code_unverified"
    if pair["hashes"]["archive_sha256"] != archive_hash:
        return "candidate_archive_unverified"
    if base["archive_sha256"] != normalized_hash:
        return "base_archive_unverified"
    return "matched_archive"


def reproduce(archive, group, cutoff, coefficients):
    rows = fixture_features(archive, [base["fixture"] for _, base in group], cutoff).to_dict("records")
    for (pair, _), row in zip(group, rows, strict=True):
        if row.pop("event_id") != pair["event_id"]:
            raise ValueError("Replayed feature identity mismatch")
        expected = pair["stack"]["features"]
        if set(row) != set(expected) or not all(np.isclose(row[k], expected[k], rtol=0, atol=1e-12)
                                                 for k in row):
            raise ValueError("Replayed feature mismatch")
        probs = stack_probabilities(coefficients, pair["league"], pair["base"]["probabilities"], row)
        if not all(np.isclose(probs[k], pair["stack"]["probabilities"][k], rtol=0, atol=1e-12)
                   for k in LABELS):
            raise ValueError("Replayed probability mismatch")


def run(root, clock=None):
    root = Path(root)
    clock = timestamp(clock or pd.Timestamp.now(tz="UTC"))
    archive = load(root / "data/football")
    normalized_hash = digest(archive.astype(object).where(pd.notna(archive), None).to_json(orient="records"))
    files = [*(root / "data/football").glob("*_20*.json.gz"),
             *(root / "data/football/licensed_overlays").glob("*.json.gz"),
             root / "data/football/fixture_reviews.json"]
    archive_hash = file_hash([p for p in files if p.exists()], root)
    code_hash = file_hash([root / name for name in CODE], root)
    forecasts = ledger_forecasts(root / "data/football_ledger/forecasts")
    coefficients = load_coefficients()
    pairs = saved_pairs(root / "data/football_stack_shadow/forecasts", forecasts, coefficients, timestamp(START))
    groups, receipts = defaultdict(list), []
    for (league, event), pair in sorted(pairs.items()):
        base = forecasts[event + ".json"]
        status = classify(pair, base, normalized_hash, archive_hash, code_hash, clock)
        if status in ("matched_archive", "base_archive_unverified"):
            groups[league, pair["stack"]["ratings_cutoff_exclusive"]].append((pair, base))
        receipts.append(dict(league=league, event_id=event, status=status, kickoff_utc=pair["kickoff_utc"],
                             base_recorded_at_utc=base["recorded_at_utc"], pair_recorded_at_utc=pair["recorded_at_utc"],
                             base_archive_sha256=base["archive_sha256"], pair_sha256=pair["sha256"],
                             base_payload_sha256=base["payload_sha256"]))
    for (league, cutoff), group in sorted(groups.items()):
        reproduce(archive[archive.league == league], group, cutoff, coefficients)
    return dict(spec="football-stack-archive-concordance-v1", checked_at_utc=clock.isoformat(),
                normalized_archive_sha256=normalized_hash, candidate_archive_sha256=archive_hash,
                candidate_code_sha256=code_hash, coefficients_sha256=coefficients["sha256"],
                pairs=len(receipts), counts=dict(Counter(r["status"] for r in receipts)),
                candidate_replayed=sum(map(len, groups.values())), receipts=receipts,
                primary_denominator_changed=False, outcomes_read=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True, help="New audit receipt, not the shadow ledger")
    args = parser.parse_args()
    # Refuse overwrite, including attempts to write into the native data directories.
    output = args.output.resolve()
    if (args.repo.resolve() / "data") in output.parents:
        raise ValueError("Use a separate audit receipt outside the canonical data directory")
    result = save_new(output, run(args.repo))
    print(json.dumps({k: v for k, v in result.items() if k != "receipts"}, indent=2))


if __name__ == "__main__":
    main()
