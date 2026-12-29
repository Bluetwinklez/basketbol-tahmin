"""Reconcile the ten fixed Dec 23 FEC pairs with reported finals and newer fixture clocks.

Research-only: no actual tip/terminal play-by-play proof, no native settlement writes.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.prospective import verify
from bbtahmin.quality import timestamp
from scripts.live_scorecard import load_inputs

BASE = "f6e72e589f2eee9d56af7ab884e4994d96d594f5"
MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
ANCHOR = "2026-12-17T04:55:24Z"
DAY = "2026-12-23"
SOURCE = "https://www.fiba.basketball/en/events/fiba-europe-cup-26-27/games"
RECAP = "https://www.fiba.basketball/en/news/chalon-mykonos-win-deciders-trepca-stun-trier-as-final-five-advance"
OBSERVED = "2026-12-23T22:52:39+00:00"  # Review cutoff for the captured public reporting.
# Ordered score facts read from publisher/club or separate named news reports.
# Two secondary-only records must never be silently called federation finals.
OBSERVATIONS = {
    "FEC_F135692": (73, 68, "federation", RECAP),
    "FEC_F135693": (55, 64, "federation", RECAP),
    "FEC_F135781": (127, 117, "federation_double_ot", RECAP),
    "FEC_F135812": (74, 71, "federation", RECAP),
    "FEC_F135842": (72, 94, "federation", RECAP),
    "FEC_F135872": (101, 80, "secondary_aa",
                    "https://ajansspor.com/haber/basketbol-fiba-erkekler-avrupa-kupasi-741834"),
    "FEC_F135873": (60, 82, "federation", RECAP),
    "FEC_F135901": (117, 87, "secondary_bta",
                    "https://www.bta.bg/bg/news/sport/1273306-lokomotiv-plovdiv-dopusna-sedmo-porazhenie-i-priklyuchi-uchastieto-si-v-turnira-"),
    "FEC_F135902": (64, 72, "federation", RECAP),
    "FEC_F135903": (79, 77, "club",
                    "https://www.vefriga.com/jaunumi/vef-riga-izcina-uzvaru-par-fribourg-olympic-un-nodrosina-pirmo-vietu-h-grupa/"),
}


def subset(manifest):
    payload = dict(manifest)
    checksum = payload.pop("payload_sha256")
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if checksum != MANIFEST or hashlib.sha256(encoded.encode()).hexdigest() != MANIFEST:
        raise ValueError("Changed fixed census")
    rows = [r for r in payload["rows"] if r["league"] == "FEC" and r["scheduled_tip_utc"].startswith(DAY)]
    if len(rows) != len(OBSERVATIONS) or {r["event_id"] for r in rows} != set(OBSERVATIONS):
        raise ValueError("Missing or duplicate fixed slate")
    return sorted(rows, key=lambda r: r["event_id"])


def exact_pair(pair, record, item, latest, observation):
    verify(record)
    f = item["fixture"]
    start = timestamp(pair["scheduled_tip_utc"])
    freeze = timestamp(pair["reference_frozen_at"])
    anchor = timestamp(ANCHOR)
    updated = timestamp(latest["tarih_utc"])
    captured = timestamp(latest["captured_at_utc"])
    cutoff = timestamp(OBSERVED)
    if (f["event_id"], f["league"], f["home"], f["away"], timestamp(f["start_utc"]),
            record["payload_sha256"], timestamp(record["recorded_at_utc"]), item["prediction"]["ev_kazanir"]) != (
            pair["event_id"], "FEC", pair["home"], pair["away"], start, pair["reference_sha256"], freeze, pair["reference_home"]):
        raise ValueError("Incorrect frozen prediction identity or hash")
    if (latest["mac_id"], latest["lig"], latest["sezon"], latest["ev"], latest["dep"], latest["source_url"]) != (
            pair["event_id"], "FEC", "2026-27", pair["home"], pair["away"], SOURCE):
        raise ValueError("Latest fixture does not match exact identity")
    if not freeze <= anchor < min(start, updated) < cutoff or not anchor < captured <= cutoff:
        raise ValueError("Earlier freeze or latest fixture chronology not proven")
    if updated >= cutoff or latest["status"] not in ("scheduled", "unverified"):
        raise ValueError("Unexpected latest fixture for this pinned audit")
    h, a, kind, url = observation
    if any(type(x) is not int or x <= 0 for x in (h, a)) or h == a or not url.startswith("https://"):
        raise ValueError("Invalid reported final observation")
    if kind not in ("federation", "federation_double_ot", "club", "secondary_aa", "secondary_bta"):
        raise ValueError("Unknown evidence class")
    return dict(pair, reported_score=[h, a], report_url=url, evidence_kind=kind,
                latest_scheduled_utc=updated.isoformat(), fixture_captured_utc=captured.isoformat(),
                schedule_change_minutes=int((updated-start).total_seconds()/60), latest_status=latest["status"],
                source_actual_start_verified=False, terminal_verified=False, native_settled=False)


def metrics(rows, key):
    values = [(r[key], int(r["reported_score"][0] > r["reported_score"][1])) for r in rows]
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p, _ in values):
        raise ValueError("Invalid probability")
    n = len(values)
    correct = sum((p >= .5) == y for p, y in values)
    return dict(n=n, correct=correct, accuracy=correct/n, brier=sum((p-y)**2 for p, y in values)/n,
                log_loss=-sum(math.log(max(p if y else 1-p, 1e-15)) for p, y in values)/n)


def run(root, manifest):
    records, checks, *_ = load_inputs(root)
    games, cutoff, _ = _basketball_games(records, checks)
    frozen = {}
    for record in records:
        for item in record["forecasts"]:
            f = item["fixture"]
            if f["league"] == "FEC" and f["event_id"] in OBSERVATIONS:
                key = timestamp(record["recorded_at_utc"]), record["payload_sha256"]
                if f["event_id"] not in frozen or key < frozen[f["event_id"]][0]:
                    frozen[f["event_id"]] = (key, record, item)
    fixtures_path = root / "data/competitions/FEC_fixtures.parquet"
    archive_path = root / "data/competitions/FEC.parquet"
    fixtures = pd.read_parquet(fixtures_path)
    archive = pd.read_parquet(archive_path)
    rows = []
    for p in subset(manifest):
        event = p["event_id"]
        current = fixtures.loc[fixtures.mac_id == event].to_dict("records")
        if len(current) != 1 or event not in frozen or event in set(archive.mac_id) or any(g.event_id == event and g.league == "FEC" for g in games):
            raise ValueError("Unexpected missing/duplicate fixture or already scored native final")
        _, record, item = frozen[event]
        rows.append(exact_pair(p, record, item, current[0], OBSERVATIONS[event]))
    secondary = sum(r["evidence_kind"].startswith("secondary") for r in rows)
    return dict(spec="fec-reported-final-reconciliation-v1", base=BASE, research_only=True,
                report_observation_cutoff=OBSERVED, scorecard_cutoff=cutoff.isoformat(),
                manifest_sha256=MANIFEST, fixture_sha256=hashlib.sha256(fixtures_path.read_bytes()).hexdigest(),
                archive_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),
                native_settled=0, terminal_verified=0, reported=len(rows), secondary_only=secondary,
                clocks_changed=sum(r["schedule_change_minutes"] != 0 for r in rows),
                reference=metrics(rows, "reference_home"), candidate=metrics(rows, "candidate_home"), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.repo, json.loads(args.manifest.read_text(encoding="utf8"))), sort_keys=True,
                     indent=2, allow_nan=False))
