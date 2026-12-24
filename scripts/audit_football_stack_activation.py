"""Read-only independent readiness and future-score leakage probe for the first local stack run."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.daily import digest
from bbtahmin.football.data import load
from bbtahmin.football_rating_stack import LABELS, fixture_features, load_coefficients, without_misdated
from bbtahmin.quality import timestamp
from scripts.run_football_stack_shadow import (
    CODE, PRIMARY_PAIRS, START, file_hash, ledger_forecasts, saved_pairs, stack_probabilities,
)

BASE = "85937d4b35d9736c86827cad64cbe86d0ac6117c"
EXPECTED = {"EN1": 13, "EN2": 24, "PT1": 5}
ORIGINAL_EN2 = "af50582d23746bb59f8bc79806ab872023c3ba01"


def require_unsettled_report(initial, repeated, n):
    for report, new, reused in ((initial, n, 0), (repeated, 0, n)):
        if (report["pairs"], report["new_pairs"], report["reused_pairs"], report["unsettled"],
                report["settled"], report["primary_read"], report["primary_pairs"],
                report["production_default_changed"], report["skipped"]) != (
                n, new, reused, n, {"games": 0}, None, PRIMARY_PAIRS, False, []):
            raise ValueError("Readiness report is not the untouched 0-result activation cohort")
        if timestamp(report["checked_at_utc"]) < timestamp(START):
            raise ValueError("Activation precedes registration start")


def verify_score_mask(games, fixtures, cutoff, pairs):
    """Change scores on/after the cutoff; fixed feature vectors must remain identical."""
    original = fixture_features(games, fixtures, cutoff)
    modified = games.copy(deep=True)
    late = (modified.status == "final") & (modified.date >= cutoff)
    # Retain identities and dates so calendar features can still use the known schedule.
    modified.loc[late, "home_goals"] = 97
    modified.loc[late, "away_goals"] = 13
    perturbed = fixture_features(modified, fixtures, cutoff)
    if not original.equals(perturbed):
        raise ValueError("Post-cutoff score perturbation changed candidate features")
    for row, pair in zip(original.to_dict("records"), pairs, strict=True):
        if row.pop("event_id") != pair["event_id"] or set(row) != set(pair["stack"]["features"]):
            raise ValueError("Wrong candidate feature identity")
        if not all(np.isclose(v, pair["stack"]["features"][k], rtol=0, atol=1e-12)
                   for k, v in row.items()):
            raise ValueError("Stored activation features do not reproduce")
    return int(late.sum())


def capture_summary(games, cutoff, records):
    """Last snapshot time is not first availability; quantify this limit rather than claim no lag."""
    known = without_misdated(games)
    old = known[(known.status == "final") & (known.date < cutoff)]
    dates = pd.to_datetime(old.captured_at_utc, utc=True, format="mixed", errors="coerce")
    freezes = [timestamp(r["recorded_at_utc"]) for r in records]
    return dict(prior_final_rows=len(old), missing_capture_time=int(dates.isna().sum()),
                capture_after_earliest_base=int((dates > min(freezes)).sum()),
                capture_after_latest_base=int((dates > max(freezes)).sum()))



def blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def compare_original_en2(root, capture, archive, pairs, forecasts, coefficients):
    """Compare the concerning EN2 group to exact source blobs published with its frozen forecasts."""
    old_tree = json.loads((capture / "old-tree-exact.json").read_text(encoding="utf8"))
    if old_tree["truncated"] or old_tree["sha"] != json.loads((capture / "original-commit-tree.json").read_text(encoding="utf8"))["tree"]["sha"]:
        raise ValueError("Incomplete or mismatched original commit tree")
    tree = {r["path"]: r["sha"] for r in old_tree["tree"] if r["type"] == "blob"}
    old_root = capture / "old-en2"
    paths = {p for p in tree if (p.startswith("data/football/EN2_20") and p.endswith(".json.gz") and p.count("/") == 2)
             or (p.startswith("data/football/licensed_overlays/EN2_") and p.endswith(".json.gz"))
             or p == "data/football/fixture_reviews.json"}
    blobs = []
    for name in sorted(paths):
        raw = (old_root / Path(name).relative_to("data/football")).read_bytes()
        if blob_sha(raw) != tree[name]:
            raise ValueError("Old archive Git blob mismatch")
        blobs.append(dict(path=name, git_blob_sha1=tree[name]))
    if {str(p.relative_to(old_root)) for p in old_root.rglob("*") if p.is_file()} != {
            str(Path(p).relative_to("data/football")) for p in paths}:
        raise ValueError("Unexpected old archive file")
    old, current = load(old_root), archive[archive.league == "EN2"]
    cutoff = "2026-12-19"
    fields = ["event_id", "date", "home", "away", "home_goals", "away_goals"]
    def prior(games):
        frame = without_misdated(games)
        return frame[(frame.status == "final") & (frame.date < cutoff)][fields].set_index("event_id").sort_index()

    older, newer = prior(old), prior(current)
    shared = older.index.intersection(newer.index)
    added = newer.loc[newer.index.difference(older.index)].reset_index()
    reports = []
    for pair in sorted(pairs.values(), key=lambda p: p["event_id"]):
        if pair["league"] != "EN2" or pair["stack"]["ratings_cutoff_exclusive"] != cutoff:
            continue
        name = pair["event_id"] + ".json"
        path = "data/football_ledger/forecasts/" + name
        if blob_sha((root / path).read_bytes()) != tree.get(path):
            raise ValueError("Original commit did not publish this exact frozen record")
        f = forecasts[name]["fixture"]
        features = fixture_features(old, [f], cutoff).to_dict("records")[0]
        if features.pop("event_id") != pair["event_id"]:
            raise ValueError("Wrong original fixture")
        new = pair["stack"]["features"]
        probs = stack_probabilities(coefficients, "EN2", pair["base"]["probabilities"], features)
        reports.append(dict(event_id=pair["event_id"], home=f["home_name"], away=f["away_name"],
                            source_features=features, activation_features=new,
                            source_probabilities=probs, activation_probabilities=pair["stack"]["probabilities"],
                            changed_top_class=max(LABELS, key=probs.__getitem__) !=
                            max(LABELS, key=pair["stack"]["probabilities"].__getitem__)))
    if len(reports) != 2:
        raise ValueError("Wrong original EN2 cutoff cohort")
    return dict(original_commit=ORIGINAL_EN2, source_blobs=blobs,
                prior_original=len(older), prior_current=len(newer),
                removed=int(len(older.index.difference(newer.index))),
                added_finals=added.to_dict("records"),
                changed_common_rows=int((older.loc[shared] != newer.loc[shared]).any(axis=1).sum()),
                pairs=reports, changed_top_classes=sum(r["changed_top_class"] for r in reports))


def run(root, capture):
    local = capture / "local-run"
    initial = json.loads((capture / "first-run.json").read_text(encoding="utf8"))
    repeated = json.loads((local / "latest.json").read_text(encoding="utf8"))
    need = sum(EXPECTED.values())
    require_unsettled_report(initial, repeated, need)
    forecasts = ledger_forecasts(root / "data/football_ledger/forecasts")
    coefficients = load_coefficients()
    pairs = saved_pairs(local / "forecasts", forecasts, coefficients, timestamp(START))
    if Counter(p["league"] for p in pairs.values()) != EXPECTED:
        raise ValueError("Unexpected activation cohort")
    byte_hash = []
    for path in sorted((local / "forecasts").glob("*.json")):
        byte_hash.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name + "\n")
    # sha256sum output was sorted by hash, not path.
    listing = "".join(sorted(byte_hash))
    if any(listing != (capture / name).read_text(encoding="utf8")
           for name in ("first-sha256.txt", "second-sha256.txt")):
        raise ValueError("Create-once pair bytes changed between real-clock runs")
    code_sha = file_hash([root / name for name in CODE], root)
    archive_files = [*(root / "data/football").glob("*_20*.json.gz"),
                     *(root / "data/football/licensed_overlays").glob("*.json.gz"),
                     root / "data/football/fixture_reviews.json"]
    archive_sha = file_hash([p for p in archive_files if p.exists()], root)
    archive = load(root / "data/football")
    normalized_sha = digest(archive.astype(object).where(pd.notna(archive), None).to_json(orient="records"))
    groups = defaultdict(list)
    match_starts = []
    archive_hashes = set()
    for p in pairs.values():
        if p["hashes"]["code_sha256"] != code_sha or p["hashes"]["archive_sha256"] != archive_sha:
            raise ValueError("Local source code or archive changed")
        if p["kickoff_utc"] is None or timestamp(p["recorded_at_utc"]) >= timestamp(p["kickoff_utc"]):
            raise ValueError("Missing strict verified future start")
        if timestamp(p["recorded_at_utc"]) > timestamp(initial["checked_at_utc"]):
            raise ValueError("Record was not written in the initial local run")
        name = p["event_id"] + ".json"
        base = forecasts[name]
        archive_hashes.add(base["archive_sha256"])
        match_starts.append(p["kickoff_utc"])
        groups[p["league"], p["stack"]["ratings_cutoff_exclusive"]].append((p, base))
    receipts = []
    for (league, cutoff), entries in sorted(groups.items()):
        league_games = archive[archive.league == league]
        pair_rows, base_rows = zip(*entries, strict=True)
        count = verify_score_mask(league_games, [r["fixture"] for r in base_rows], cutoff, pair_rows)
        receipts.append(dict(league=league, cutoff=cutoff, pairs=len(entries), post_cutoff_finals_perturbed=count,
                             **capture_summary(league_games, cutoff, base_rows)))
    def pick(p, arm):
        return max(LABELS, key=p[arm]["probabilities"].__getitem__)

    return dict(spec="football-stack-activation-preflight-v1", base=BASE, local_only=True,
                first_run_utc=initial["checked_at_utc"], second_run_utc=repeated["checked_at_utc"],
                pairs=len(pairs), native_published_pairs=0, settled=0, primary_decision=None,
                league_counts=dict(EXPECTED), exact_utc_starts=len(match_starts),
                earliest_start=min(match_starts), latest_start=max(match_starts),
                changed_top_classes=sum(pick(p, "base") != pick(p, "stack") for p in pairs.values()),
                immutable_listing_sha256=hashlib.sha256(listing.encode()).hexdigest(),
                source_code_sha256=code_sha, archive_files_sha256=archive_sha,
                normalized_archive_sha256=normalized_sha,
                distinct_base_archive_hashes=len(archive_hashes),
                base_archive_hashes_equal_current_normalized=sum(
                    forecasts[p["event_id"] + ".json"]["archive_sha256"] == normalized_sha for p in pairs.values()),
                groups=receipts, original_en2=compare_original_en2(root, capture, archive, pairs, forecasts, coefficients),
                future_score_mutation_changed_features=False,
                prior_availability_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.repo, args.capture), sort_keys=True, indent=2, allow_nan=False))
