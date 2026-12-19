"""Read-only reconciliation of the two predeclared December 18 TR1 openers."""
import argparse
import json
import math
from datetime import datetime
from pathlib import Path

from bbtahmin.football.daily import digest

START = datetime.fromisoformat("2026-12-18T17:00:00Z")
CLASSES = ("home", "draw", "away")
CASES = (
    ("317920", "TR1_36971df9a52e414b4ae081a7", "401888219", "kasimpasa", "fenerbahce",
     (0, 0), "https://beinsports.com.tr/mac-merkezi/kasimpasa-fenerbahce/1515884"),
    ("317922", "TR1_ac98f0971c2fafc0ba228e81", "401888363", "amed", "goztepe",
     (3, 0), "https://beinsports.com.tr/mac-merkezi/amedspor-goztepe/1515879"),
)


def check(case, frozen, pending, espn):
    tff, event, espn_id, home, away, score, broadcaster = case
    raw = dict(frozen)
    checksum = raw.pop("payload_sha256")
    f = raw["fixture"]
    independently = f["independent_fixture"]
    if (digest(raw) != checksum or (f["league"], f["event_id"], f["home"], f["away"])
            != ("TR1", event, home, away)
            or pending["status"] != "pending" or pending.get("fixture_review")
            or any(pending[k] != raw[k] for k in ("fixture", "prediction", "recorded_at_utc"))
            or datetime.fromisoformat(f["verified_start_utc"]) != START
            or not datetime.fromisoformat(raw["recorded_at_utc"]) < START):
        raise ValueError("Invalid frozen fixture or pending identity")
    competition, = espn["header"]["competitions"]
    status = competition["status"]["type"]
    teams = {t["homeAway"]: t for t in competition["competitors"]}
    if (len(competition["competitors"]) != 2 or set(teams) != {"home", "away"}
            or competition["id"] != espn_id or independently["provider_event_id"] != espn_id
            or datetime.fromisoformat(competition["date"]) != START
            or status["name"] != "STATUS_FULL_TIME" or status["completed"] is not True
            or [teams[s]["id"] for s in ("home", "away")]
            != [independently[f"provider_{s}_id"] for s in ("home", "away")]
            or tuple(int(teams[s]["score"]) for s in ("home", "away")) != score):
        raise ValueError("Exact independent final did not agree")
    p = raw["prediction"]["probabilities"]
    actual = "home" if score[0] > score[1] else "away" if score[0] < score[1] else "draw"
    pred = max(CLASSES, key=p.__getitem__)
    return dict(fixture_id=tff, event_id=event, forecast_sha256=checksum,
                frozen_at=raw["recorded_at_utc"], score=score, actual=actual, pick=pred,
                probabilities=p, correct=actual == pred,
                brier=sum((p[c] - (c == actual))**2 for c in CLASSES),
                log_loss=-math.log(max(p[actual], 1e-15)),
                tff_url=f"https://www.tff.org/Default.aspx?macID={tff}&pageID=29",
                espn_url=f"https://www.espn.com/soccer/game/_/gameId/{espn_id}",
                broadcaster_url=broadcaster)


def run(root, captures):
    ledger = root / "data/football_ledger"
    report = json.loads((ledger / "latest.json").read_bytes())
    rows = []
    for case in CASES:
        event = case[1]
        pending, = (r for r in report["forecasts"] if r["fixture"]["event_id"] == event)
        rows.append(check(case, json.loads((ledger / "forecasts" / f"{event}.json").read_bytes()),
                          pending, json.loads((captures / f"espn-{case[2]}.json").read_bytes())))
    return dict(research_only=True, rows=rows, n=len(rows), correct=sum(x["correct"] for x in rows),
                **{k: sum(x[k] for x in rows) / len(rows) for k in ("brier", "log_loss")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("captures", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.captures), indent=2, allow_nan=False))
