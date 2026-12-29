"""Replay a published pregame group from its exact original workflow commit.

Separate provenance study only: never replace a frozen pair, settle a match,
or interpret a successful base-probability replay as an equal archive hash.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.daily import digest
from bbtahmin.football_rating_stack import LABELS, fixture_features, load_coefficients
from bbtahmin.quality import timestamp
from bbtahmin.shadow import save_new
from scripts.run_football_stack_shadow import START, ledger_forecasts, saved_pairs, stack_probabilities


def git_blob(path):
    raw = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify_paths(root, tree, paths):
    rows = {r["path"]: r["sha"] for r in tree["tree"] if r["type"] == "blob"}
    result = []
    for name in sorted(paths):
        sha = git_blob(root / name)
        if sha != rows.get(name):
            raise ValueError(f"Original Git blob mismatch: {name}")
        result.append(dict(path=name, git_blob_sha1=sha))
    return result


def source_paths(root, tree):
    """Verify complete inputs for the original loader and original source fingerprint."""
    listed = {r["path"] for r in tree["tree"] if r["type"] == "blob"}
    archived = {p.relative_to(root).as_posix() for p in (root / "data/football").rglob("*") if p.is_file()}
    source = {p.relative_to(root).as_posix() for p in (root / "src").rglob("*.py")}
    expected_archive = {name for name in listed if name.startswith("data/football/")}
    expected_source = {name for name in listed if name.startswith("src/") and name.endswith(".py")}
    if archived != expected_archive or source != expected_source:
        raise ValueError("Incomplete or unexpected original archive/source files")
    return archived | source


def artifact_identity(bundle_repo, tree, commit, artifact_ref):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(bundle_repo), *args], text=True).strip()

    artifact = git("rev-parse", artifact_ref)
    artifact_tree = git("rev-parse", artifact_ref + "^{tree}")
    parent = git("rev-parse", artifact_ref + "^")
    if (tree["truncated"] or tree["sha"] != commit["tree"]["sha"] or artifact_tree != tree["sha"]
            or parent != commit["parents"][0]["sha"]):
        raise ValueError("Workflow artifact and published commit do not have the same complete tree/base")
    return dict(artifact_commit=artifact, artifact_parent=parent, tree_sha=artifact_tree,
                published_commit=commit["sha"])


# Load the original code in a subprocess, never mix it with later modules.
ORIGINAL = r"""
import json, pathlib, pandas as pd
from bbtahmin.football.data import load
from bbtahmin.football.daily import digest
from bbtahmin.football.challenger import fit
from bbtahmin.prospective import fingerprint
root = pathlib.Path(".")
request = json.loads(pathlib.Path(__import__("sys").argv[1]).read_text(encoding="utf8"))
archive = load(root / "data/football")
frame = archive.astype(object).where(pd.notna(archive), None)
normalized = frame.to_json(orient="records")
models, records = {}, []
for name in request["names"]:
    record = json.loads((root / "data/football_ledger/forecasts" / name).read_text(encoding="utf8"))
    fixture, prediction = record["fixture"], record["prediction"]
    key = fixture["league"], prediction["training_cutoff_exclusive"], record["requested_model_variant"]
    if key not in models:
        models[key] = fit(frame, *key)
    replay = models[key].predict(fixture["home"], fixture["away"])
    records.append(dict(event_id=fixture["event_id"], probabilities=replay["probabilities"]))
pathlib.Path(request["output"]).write_text(normalized, encoding="utf8")
print(json.dumps(dict(archive_sha256=digest(normalized), rows=len(frame), code_sha256=fingerprint(), replay=records)))
"""


def original_replay(root, names):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        request = path / "request.json"
        output = path / "normalized.json"
        request.write_text(json.dumps(dict(names=names, output=str(output))), encoding="utf8")
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(root / "src"), *[
            str(Path(p).resolve()) for p in os.environ.get("PYTHONPATH", "").split(os.pathsep)
            if p and p not in (".", "src")
        ]]))
        receipt = json.loads(subprocess.check_output([sys.executable, "-c", ORIGINAL, str(request)], cwd=root,
                                                   env=env, text=True))
        normalized = output.read_text(encoding="utf8")
        if digest(normalized) != receipt["archive_sha256"]:
            raise ValueError("Original normalized replay digest mismatch")
        return receipt, pd.DataFrame(json.loads(normalized))


def run(root, original, tree, commit, bundle_repo, group_hash, clock):
    root, original = Path(root).resolve(), Path(original).resolve()
    identity = artifact_identity(bundle_repo, tree, commit, "refs/heads/artifact")
    forecast_root = root / "data/football_ledger/forecasts"
    forecasts = ledger_forecasts(forecast_root)
    coefficients = load_coefficients()
    pairs = saved_pairs(root / "data/football_stack_shadow/forecasts", forecasts, coefficients, timestamp(START))
    group = [(p, forecasts[p["event_id"] + ".json"]) for p in pairs.values()
             if forecasts[p["event_id"] + ".json"]["archive_sha256"] == group_hash]
    if not group:
        raise ValueError("No frozen pairs in original archive group")
    clock = timestamp(clock)
    paths = source_paths(original, tree)
    names = []
    for pair, record in group:
        name = pair["event_id"] + ".json"
        path = "data/football_ledger/forecasts/" + name
        if (original / path).read_bytes() != (root / path).read_bytes():
            raise ValueError("Original published frozen record differs")
        if not timestamp(record["recorded_at_utc"]) <= timestamp(pair["recorded_at_utc"]) <= clock < timestamp(pair["kickoff_utc"]):
            raise ValueError("Original archive audit is not pregame")
        names.append(name)
        paths.add(path)
    blobs = verify_paths(original, tree, paths)
    replay, old_frame = original_replay(original, names)
    base = {r["event_id"]: r["probabilities"] for r in replay["replay"]}
    if len(base) != len(group):
        raise ValueError("Original base replay lost pairs")
    rows, groups = [], defaultdict(list)
    for pair, record in group:
        if record["source_code_sha256"] != replay["code_sha256"]:
            raise ValueError("Original code fingerprint does not match frozen base")
        original_probs = base[pair["event_id"]]
        if original_probs != pair["base"]["probabilities"]:
            raise ValueError("Original base probabilities did not exactly reproduce")
        groups[pair["league"], pair["stack"]["ratings_cutoff_exclusive"]].append((pair, record))
    for (league, cutoff), items in sorted(groups.items()):
        features = fixture_features(old_frame[old_frame.league == league],
                                    [record["fixture"] for _, record in items], cutoff)
        for (pair, _), row in zip(items, features.to_dict("records"), strict=True):
            if row.pop("event_id") != pair["event_id"]:
                raise ValueError("Candidate replay fixture identity mismatch")
            probs = stack_probabilities(coefficients, league, pair["base"]["probabilities"], row)
            previous = pair["stack"]["probabilities"]
            changes = [k for k, v in row.items() if not np.isclose(v, pair["stack"]["features"][k], rtol=0, atol=1e-12)]
            rows.append(dict(event_id=pair["event_id"], league=league, kickoff_utc=pair["kickoff_utc"],
                             base_payload_sha256=pair["hashes"]["base_payload_sha256"], pair_sha256=pair["sha256"],
                             source_features=row, activation_features=pair["stack"]["features"],
                             source_probabilities=probs, activation_probabilities=previous, changed_features=changes,
                             changed_top_class=max(LABELS, key=probs.__getitem__) != max(LABELS, key=previous.__getitem__)))
    return dict(spec="football-stack-original-artifact-replay-v1", checked_at_utc=clock.isoformat(),
                **identity, original_blob_count=len(blobs), original_blob_manifest_sha256=digest(blobs),
                expected_base_archive_sha256=group_hash, replayed_base_archive_sha256=replay["archive_sha256"],
                full_archive_hash_equal=replay["archive_sha256"] == group_hash,
                original_rows=replay["rows"], original_code_sha256=replay["code_sha256"],
                exact_base_probability_replays=len(rows), pairs=len(rows),
                changed_feature_pairs=sum(bool(row["changed_features"]) for row in rows),
                changed_top_classes=sum(row["changed_top_class"] for row in rows),
                primary_denominator_changed=False, target_outcomes_evaluated=False, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--commit", type=Path, required=True)
    parser.add_argument("--bundle-repo", type=Path, required=True)
    parser.add_argument("--group-hash", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.repo, args.original, json.loads(args.tree.read_text(encoding="utf8")),
                 json.loads(args.commit.read_text(encoding="utf8")), args.bundle_repo, args.group_hash,
                 pd.Timestamp.now(tz="UTC"))
    print(json.dumps(save_new(args.output, result), indent=2))


if __name__ == "__main__":
    main()
