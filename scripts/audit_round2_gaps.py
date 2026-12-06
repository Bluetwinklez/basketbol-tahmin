"""Read-only inventory of settlement exclusions and round-two input evidence."""

import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
import re

import pandas as pd

from scripts.audit_live_baseline import rows
from bbtahmin.quality import timestamp
from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence


def inventory(root, output):
    output.mkdir(parents=True, exist_ok=True)
    book = list(rows(root))
    frozen = {}
    for sport, folder in (("basketball", "data/basketball_ledger/forecasts"),
                          ("basketball", "docs/kanit/prospective"),
                          ("football", "data/football_ledger/forecasts")):
        for path in sorted((root / folder).glob("*.json")):
            record = json.loads(path.read_bytes())
            if not isinstance(record, dict) or record.get("spec") not in {"prospective-v1", "football-prospective-v1"}:
                continue
            for item in record.get("forecasts", [record]):
                f = item["fixture"]
                frozen[sport, record["payload_sha256"], f["event_id"]] = (f, item, path.relative_to(root).as_posix())
    daily = json.loads((root / "data/football_ledger/latest.json").read_bytes())
    daily_rows = {(r["fixture"]["league"], r["fixture"]["event_id"]): r for r in daily["forecasts"]}
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    observations = defaultdict(list)
    for group in evidence["fixtures"].values():
        for fact in group:
            if timestamp(fact["captured_at"]) <= timestamp(daily["checked_at_utc"]):
                observations[fact["league"], fact["event_id"]].append(fact)

    inputs, excluded = [], []
    for row in book:
        status = row["status"]
        target = row["league"] in ("E", "EN1", "EN2")
        if not target and status not in ("no_verified_kickoff", "final_conflict", "fixture_review"):
            continue
        key = row["league"], row["event_id"]
        f, item, path = frozen[row["sport"], row["forecast_sha256"], row["event_id"]]
        facts = sorted(observations[key], key=lambda x: timestamp(x["captured_at"]))
        first = facts[0] if facts else {}
        source_record = daily_rows.get(key, {})
        final = source_record.get("result") or {}
        review = source_record.get("fixture_review") or {}
        season = f.get("season")
        if not season and key[0] == "E":
            match = re.search(r"/seasons/(E\d{4})/", f.get("source_url", ""))
            season = match.group(1) if match else None
        common = dict(sport=row["sport"], league=key[0], event_id=key[1], home_id=f["home"],
                      away_id=f["away"], season=season, frozen_at=row["frozen_at_utc"],
                      forecast_sha256=row["forecast_sha256"], forecast_path=path,
                      fixture_source=f.get("source_url"), fixture_captured=f.get("captured_at_utc", f.get("captured_at")),
                      frozen_provider_id=f.get("independent_fixture", {}).get("provider_event_id"),
                      later_provider_id=first.get("provider_event_id", review.get("provider_event_id")),
                      frozen_kickoff=f.get("verified_start_utc") or f.get("start_utc"),
                      time_precision=f.get("date_precision") or ("timestamp" if f.get("start_utc") else "unknown"),
                      status=status)
        if status in ("no_verified_kickoff", "final_conflict", "fixture_review"):
            excluded.append(dict(**common, published_score=row["final_score"], reason=row["review_reason"] or status,
                                 daily_final_source=final.get("source_url"),
                                 first_independent_fact_utc=first.get("captured_at"),
                                 independent_source=first.get("source_url") or review.get("source_url")))
        if target:
            feature = "cross_competition_rest" if key[0] == "E" else "prior_shots_on_target"
            raw = item.get("feature_evidence", item.get("prediction", {}).get("feature_evidence"))
            candidates = raw if isinstance(raw, list) else [raw] if raw else []
            names = {feature, "dinlenme_farki" if key[0] == "E" else "isabetli_sut_farki"}
            matching = [x for x in candidates if x.get("feature") in names]
            eligible = {x.get("team_id") for x in matching if x.get("first_seen_utc") and x.get("event_utc")
                        and timestamp(x["event_utc"]) <= timestamp(x["first_seen_utc"]) < timestamp(row["frozen_at_utc"])}
            sides = sum(team in eligible for team in (f["home"], f["away"]))
            inputs.append(dict(**common, feature=feature, evidenced_sides=sides,
                               reason=("both_sides" if sides == 2 else "one_side" if sides else
                                       "no_identified_pregame_feature_in_frozen_record")))
    for name, data in (("settlement-review.csv", excluded), ("input-coverage.csv", inputs)):
        with (output / name).open("w", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    # Inspect the actual repository tables, including the licensed overlays.
    football_sources = []
    for league in ("EN1", "EN2"):
        for path in sorted((root / "data/football").rglob(f"{league}_*.json.gz")):
            records = json.loads(gzip.decompress(path.read_bytes()))["rows"]
            fields = sorted({k for r in records for k in r if "shot" in k.lower() or k.lower() in {"hst", "ast"}})
            football_sources.append(dict(path=path.relative_to(root).as_posix(), rows=len(records), shot_fields=fields))
    club = pd.read_parquet(root / "data/context/club_games.parquet")
    summary = dict(settlement_status=dict(Counter(r["status"] for r in excluded)),
                   coverage={league: dict(Counter(r["reason"] for r in inputs if r["league"] == league))
                             for league in ("E", "EN1", "EN2")}, football_sources=football_sources,
                   club_games_competitions=club.competition.value_counts().to_dict())
    (output / "inventory.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inventory(args.root.resolve(), args.output)
