"""Audit a strict, exact-UTC same-day refresh against a date-only refresh offline."""

import argparse
from functools import lru_cache
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.challenger import fit
from bbtahmin.football.data import load
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, settlement_finals
from bbtahmin.live_scorecard import _football_games

CLASSES = ("home", "draw", "away")


def eligible(row, fact, target_id, cutoff):
    """Only an exact matching, already-observed final may extend history."""
    if fact is None or row.status != "final" or row.event_id == target_id:
        return False
    started, seen = (pd.Timestamp(fact[label]) for label in ("start_utc", "captured_at"))
    return bool(
        started.tzinfo is not None and seen.tzinfo is not None
        and started < seen < cutoff and started.date().isoformat() == row.date
        and (row.league, row.event_id, row.home, row.away, row.home_goals, row.away_goals)
        == (fact["league"], fact["event_id"], fact["home"], fact["away"],
            fact["home_score"], fact["away_score"])
    )


def probabilities(prediction):
    return tuple(prediction["probabilities"][label] for label in CLASSES)


def compare(games, records, history, evidence):
    rows = []
    archive = {league: frame for league, frame in history.groupby("league")}

    @lru_cache(maxsize=64)
    def as_of(cutoff):
        return {(r["league"], r["event_id"]): r for r in settlement_finals(
            evidence, now=cutoff - pd.Timedelta(nanoseconds=1)
        )}

    @lru_cache(maxsize=128)
    def baseline(league, old_day):
        past = archive[league]
        return fit(past[past.date < old_day], league, old_day, "opponent")

    for game in games:
        record = records[game.league, game.event_id]
        fixture, prediction = record["fixture"], record["prediction"]
        kickoff = pd.Timestamp(fixture["verified_start_utc"])
        cutoff = kickoff - pd.Timedelta(hours=1)
        day = cutoff.date().isoformat()
        old_day = prediction["training_cutoff_exclusive"]
        row = dict(league=game.league, event_id=game.event_id, cutoff=cutoff.isoformat(),
                   outcome=game.outcome, frozen=game.probabilities, date_only=game.probabilities,
                   same_day=game.probabilities, available_same_day=[], included_prior_finals=[],
                   status="no_eligible_same_day_final")
        archive_rows = archive[game.league]
        recent = archive_rows[(archive_rows.date >= old_day) & (archive_rows.date <= day)]
        known = as_of(cutoff)
        accepted = recent.loc[[eligible(m, known.get((m.league, m.event_id)), game.event_id, cutoff)
                               for m in recent.itertuples()]]
        if accepted.event_id.duplicated().any():
            raise ValueError("Duplicate eligible archive ID")
        row["available_same_day"] = sorted(accepted.loc[accepted.date == day, "event_id"])
        row["same_day_observations"] = [
            {k: known[game.league, event_id][k] for k in ("event_id", "start_utc", "captured_at", "source_url")}
            for event_id in row["available_same_day"]
        ]
        rows.append(row)
        if not row["available_same_day"]:
            continue
        row["status"] = "frozen_baseline_not_reproducible"
        if record["requested_model_variant"] != "opponent" or game.frozen_at >= cutoff or old_day > day:
            continue
        try:
            old = baseline(game.league, old_day).predict(fixture["home"], fixture["away"])
        except ValueError:
            continue
        if old["training_games"] != prediction["training_games"] or not np.allclose(
            probabilities(old), game.probabilities, rtol=0, atol=1e-12
        ):
            continue
        older = archive_rows[archive_rows.date < old_day]
        date_finals = accepted[accepted.date < day]
        ordinary = pd.concat([older, date_finals], ignore_index=True)
        exact = pd.concat([older, accepted], ignore_index=True)
        # Both arms share the same weight anchor and lookback; inputs are filtered
        # explicitly above, so next midnight admits only the verified same-day rows.
        anchor = (cutoff + pd.Timedelta(days=1)).date().isoformat()
        a, b = [fit(data, game.league, anchor, "opponent").predict(fixture["home"], fixture["away"])
                for data in (ordinary, exact)]
        if b["training_games"] - a["training_games"] != len(row["available_same_day"]):
            raise ValueError("Date-only versus same-day training membership mismatch")
        if a["issues"] or b["issues"]:
            row["status"] = "model_history_warning"
            continue
        row.update(status="paired_replay", date_only=probabilities(a), same_day=probabilities(b),
                   included_prior_finals=sorted(date_finals.event_id))
    return rows


def summarize(rows):
    y = np.array([r["outcome"] for r in rows], dtype=int)
    out = {}
    for key in ("frozen", "date_only", "same_day"):
        p = np.array([r[key] for r in rows])
        out[key] = dict(n=len(y), correct=int((p.argmax(axis=1) == y).sum()),
                        brier=float(((p - np.eye(3)[y]) ** 2).sum(axis=1).mean()),
                        log_loss=float(-np.log(p[np.arange(len(y)), y].clip(1e-15)).mean()))
    out["same_day_pick_changes"] = sum(
        bool(np.argmax(r["date_only"]) != np.argmax(r["same_day"])) for r in rows
    )
    return out


def run(root):
    def read(path):
        return json.loads(path.read_bytes())

    ledger = root / "data/football_ledger"
    evidence_path = root / "data/football_fixture_checks/settlement_finals.json"
    records = {}
    for path in sorted((ledger / "forecasts").glob("*.json")):
        value = read(path)
        key = (value["fixture"]["league"], value["fixture"]["event_id"])
        if key in records:
            raise ValueError("Duplicate ledger identity")
        records[key] = value
    evidence = read_settlement_evidence(evidence_path)
    report_path = ledger / "latest.json"
    games, clock, _, _ = _football_games(list(records.values()), read(report_path), evidence)
    rows = compare(games, records, load(root / "data/football"), evidence)
    verified = [r for r in rows if r["status"] == "paired_replay"]
    by_league = defaultdict(list)
    for row in rows:
        by_league[row["league"]].append(row)
    return dict(kind="research_only_historical_replay", ledger_cutoff=clock.isoformat(),
                ledger_sha256=hashlib.sha256(report_path.read_bytes()).hexdigest(),
                settlement_sha256=hashlib.sha256(evidence_path.read_bytes()).hexdigest(),
                scored_cohort=summarize(rows), paired_only=summarize(verified) if verified else None,
                by_league={k: summarize(v) for k, v in sorted(by_league.items())}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = run(Path(__file__).resolve().parents[1])
    content = json.dumps(output, indent=2, allow_nan=False) + "\n"
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(content)
