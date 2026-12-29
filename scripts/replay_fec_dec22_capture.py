"""Compare all eight Dec 22 FEC frozen venue pairs on already scored final captures.

This is a capture-bound preview, not the terminal play-by-play experiment.
No archive, ledger, model, or scorecard writes.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.quality import timestamp
from scripts.live_scorecard import load_inputs

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
BASE = "e11bc0719fa103cef6ff3890d5c648fb6a1af1fa"
ANCHOR = "2026-12-17T04:55:24Z"
DAY = "2026-12-22"
IDS = {f"FEC_F{i}" for i in (135721, 135722, 135723, 135751, 135753, 135782, 135811, 135813)}
SOURCE = "https://www.fiba.basketball/en/events/fiba-europe-cup-26-27/games"


def subset(manifest):
    payload = dict(manifest)
    digest = payload.pop("payload_sha256")
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if digest != MANIFEST or hashlib.sha256(encoded.encode()).hexdigest() != MANIFEST:
        raise ValueError("Changed preregistered census")
    rows = [r for r in payload["rows"] if r["league"] == "FEC" and r["scheduled_tip_utc"].startswith(DAY)]
    if len(rows) != len(IDS) or {r["event_id"] for r in rows} != IDS:
        raise ValueError("Incomplete fixed matchday slice")
    return sorted(rows, key=lambda r: r["event_id"])


def match(pair, game, checksum, archived, cutoff):
    """Require three agreeing records and known chronology, not a guessed actual ending time."""
    start = timestamp(pair["scheduled_tip_utc"])
    freeze = timestamp(pair["reference_frozen_at"])
    capture = timestamp(archived["captured_at_utc"])
    if not freeze <= timestamp(ANCHOR) < start < game.known_at <= cutoff:
        raise ValueError("Invalid pregame or final-capture chronology")
    if not start < capture <= cutoff:
        raise ValueError("Invalid normalized archive capture")
    if (game.league != "FEC" or game.event_id != pair["event_id"] or game.start != start
            or game.frozen_at != freeze or checksum != pair["reference_sha256"]
            or game.probabilities[0] != pair["reference_home"]
            or (game.fixture["home"], game.fixture["away"]) != (pair["home"], pair["away"])):
        raise ValueError("Not the exact earliest frozen production forecast")
    scores = archived["ev_skor"], archived["dep_skor"]
    if (archived["lig"] != "FEC" or archived["sezon"] != "2026-27"
            or archived["source"] != "fiba-public-page" or archived["source_url"] != SOURCE
            or archived["mac_id"] != pair["event_id"] or timestamp(archived["tarih_utc"]) != start
            or (archived["ev"], archived["dep"]) != (pair["home"], pair["away"])
            or any(type(x) is not int or x <= 0 for x in scores)
            or scores[0] == scores[1] or scores != game.final_score):
        raise ValueError("Source final and frozen settlement disagree")
    if ((scores[0] > scores[1]) != (game.outcome == 0)):
        raise ValueError("Outcome not consistent with final score")
    return dict(pair, score=list(scores), final_capture_utc=game.known_at.isoformat(),
                archive_capture_utc=capture.isoformat())


def metrics(rows, key):
    values = [(r[key], int(r["score"][0] > r["score"][1])) for r in rows]
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p, _ in values):
        raise ValueError("Invalid probability")
    n = len(values)
    correct = sum((p >= .5) == y for p, y in values)
    return dict(n=n, correct=correct, accuracy=correct / n,
                brier=sum((p-y)**2 for p, y in values)/n,
                log_loss=-sum(math.log(max(p if y else 1-p, 1e-15)) for p, y in values)/n)


def replay(root, manifest):
    records, checks, *_ = load_inputs(root)
    games, cutoff, _ = _basketball_games(records, checks)
    frozen = {}
    for record in records:
        for item in record["forecasts"]:
            fixture = item["fixture"]
            key = fixture["league"], fixture["event_id"]
            candidate = timestamp(record["recorded_at_utc"]), record["payload_sha256"]
            if key not in frozen or candidate < frozen[key]:
                frozen[key] = candidate
    archive_path = root / "data/competitions/FEC.parquet"
    archive = pd.read_parquet(archive_path)
    rows = []
    for pair in subset(manifest):
        scored = [g for g in games if g.league == "FEC" and g.event_id == pair["event_id"]]
        matched = archive.loc[archive.mac_id == pair["event_id"]].to_dict("records")
        if len(scored) != 1 or len(matched) != 1:
            raise ValueError("Missing or ambiguous predeclared final")
        row = match(pair, scored[0], frozen["FEC", pair["event_id"]][1], matched[0], cutoff)
        rows.append(row)
    return dict(spec="fec-venue-capture-preview-v1", research_only=True, terminal_play_by_play_verified=False,
                main=BASE, manifest_sha256=MANIFEST, cutoff=cutoff.isoformat(), day=DAY,
                archive_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),
                reference=metrics(rows, "reference_home"), candidate=metrics(rows, "candidate_home"), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    result = replay(args.repo, json.loads(args.manifest.read_text(encoding="utf-8")))
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
