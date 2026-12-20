"""Audit changes to published football scorecards, without updating either ledger."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isclose, log
from pathlib import Path
from types import SimpleNamespace

from bbtahmin.football.fixture_confirmation import (
    read_settlement_evidence, retain_settlement_facts, settlement_finals,
)
from bbtahmin.football.health import held_fixture_reviews
from bbtahmin.live_scorecard import _football_games
from bbtahmin.quality import timestamp
from bbtahmin.shadow import evaluate

LABELS = ("home", "draw", "away")


def read(path):
    return json.loads(path.read_bytes())


def snapshot(root):
    ledger = root / "data/football_ledger"
    daily = ledger / "latest.json"
    evidence = root / "data/football_fixture_checks/settlement_finals.json"
    scorecard = root / "docs/kanit/live_scorecard/scorecard.json"
    records = []
    hashes = {}
    for path in sorted((ledger / "forecasts").glob("*.json")):
        body = path.read_bytes()
        records.append(json.loads(body))
        hashes[path.name] = sha256(body).hexdigest()
    games, cutoff, _, conflicts = _football_games(records, read(daily), read_settlement_evidence(evidence))
    if cutoff.isoformat() != read(scorecard)["sports"]["football"]["cutoff_utc"]:
        raise ValueError("Scorecard/ledger cutoff mismatch")
    total = read(scorecard)["sports"]["football"]["total"]["model"]
    stats = summarize(games)
    if len(games) != total["n"] or any(
        not isclose(stats[key], total[key], abs_tol=1e-12) for key in ("accuracy", "brier", "log_loss")
    ):
        raise ValueError("Published scorecard cannot be reconstructed from saved inputs")
    return games, hashes, dict(cutoff=cutoff.isoformat(), conflicts=conflicts,
                               scorecard_sha256=sha256(scorecard.read_bytes()).hexdigest(),
                               daily_sha256=sha256(daily.read_bytes()).hexdigest(),
                               evidence_sha256=sha256(evidence.read_bytes()).hexdigest())


def summarize(games):
    out = Counter()
    picks = Counter()
    good = 0
    brier = ll = 0.0
    for game in games:
        p, y = game.probabilities, game.outcome
        pick = max(range(len(LABELS)), key=p.__getitem__)
        out[LABELS[y]] += 1
        picks[LABELS[pick]] += 1
        good += pick == y
        brier += sum((prob - (i == y)) ** 2 for i, prob in enumerate(p))
        ll -= log(max(1e-15, p[y]))
    n = len(games)
    return dict(n=n, correct=good, accuracy=good/n if n else None,
                brier=brier/n if n else None, log_loss=ll/n if n else None,
                actual=dict(out), picks=dict(picks))


def result_signature(game):
    return game.frozen_at, game.outcome, game.probabilities, game.market


def changes(before, after):
    def unique(games):
        by_id = {(game.league, game.event_id): game for game in games}
        if len(by_id) != len(games):
            raise ValueError("Duplicate scored fixture identity")
        return by_id

    old, new = unique(before), unique(after)
    common = old.keys() & new.keys()
    shared = sorted(common)
    changed = [k for k in shared if result_signature(old[k]) != result_signature(new[k])]
    timestamps_only = [k for k in shared if k not in changed and old[k].known_at != new[k].known_at]
    added = [new[k] for k in sorted(new.keys() - old.keys())]
    removed = [old[k] for k in sorted(old.keys() - new.keys())]
    by_league = defaultdict(list)
    for game in added:
        by_league[game.league].append(game)
    return dict(before=summarize(before), after=summarize(after), common=len(common), changed=changed,
                observation_time_changes=timestamps_only, added=summarize(added), removed=summarize(removed),
                removed_ids=[(game.league, game.event_id) for game in removed],
                added_by_league={league: summarize(games) for league, games in sorted(by_league.items())},
                added_ids=[(game.league, game.event_id) for game in added])



def summarize_shadow_reports(reports):
    rows = {}
    for report in reports:
        if (not report["source_snapshot_verified"] or report["production_default_changed"]
                or report["rejected"] or report["pending"]):
            raise ValueError("Unverified or incomplete shadow report")
        for row in report["rows"]:
            key = (row["event_id"], row["variant"])
            if row["league"] != "FR1" or key in rows:
                raise ValueError("Non-FR1 or duplicate forward match")
            rows[key] = row
    events = sorted({key[0] for key in rows})
    arms = {"reference": [], "candidate": []}
    picks_changed = 0
    for event in events:
        if any((event, arm) not in rows for arm in arms):
            raise ValueError("Missing paired forecast")
        ref, cand = (rows[event, arm] for arm in arms)
        if any(ref[label] != cand[label] for label in ("day", "y", "record_sha256", "source_url")):
            raise ValueError("Inconsistent paired identity or outcome")
        for arm, row in (("reference", ref), ("candidate", cand)):
            arms[arm].append(SimpleNamespace(probabilities=row["p"], outcome=row["y"]))
        picks_changed += max(range(3), key=ref["p"].__getitem__) != max(range(3), key=cand["p"].__getitem__)
    return dict(unique_events=len(events), forecast_days=len({row["day"] for row in rows.values()}),
                picks_changed=picks_changed, **{arm: summarize(games) for arm, games in arms.items()})


def shadow_replay(root):
    source = root / "data/ligue1_davidson_shadow"
    report_path = source / "latest.json"
    published = read(report_path)
    clock = timestamp(published["checked_at_utc"])
    registry = read(root / "data/football/fixture_reviews.json")["reviews"]
    held = held_fixture_reviews(registry)
    provider_prefix = "https://www.espn.com/soccer/game/_/gameId/"
    held_providers = {f"{r['league']}:{r['source_url'][len(provider_prefix):]}"
                      for r in held.values() if r["source_url"].startswith(provider_prefix)}
    fixture = root / "data/football_fixture_checks"
    facts = read_settlement_evidence(fixture / "settlement_finals.json")
    retain_settlement_facts(facts, read(fixture / "latest.json"))
    finals = [r for r in settlement_finals(facts, held, held_providers, now=clock) if r["league"] == "FR1"]
    if {p.name for p in (source / "experiments").iterdir() if p.is_dir()} != {
        r["experiment_id"] for r in published["experiments"]
    }:
        raise ValueError("Saved and reported experiment identities differ")
    replayed = []
    for expected in published["experiments"]:
        identity = expected["experiment_id"]
        replay = evaluate(source / "experiments" / identity, finals, now=clock,
                          active=expected["active_experiment"])
        # Metrics include platform-dependent floating-point aggregation; selected paired rows are exact.
        if any(replay[k] != expected[k] for k in ("rows", "pending", "rejected", "settled_games",
                                                  "source_snapshot_verified")):
            raise ValueError("Published forward comparison cannot be reconstructed")
        replayed.append(replay)
    return dict(published_sha256=sha256(report_path.read_bytes()).hexdigest(),
                checked_at_utc=clock.isoformat(), experiment_ids=[e["experiment_id"] for e in published["experiments"]],
                **summarize_shadow_reports(replayed))

def run(before_root, after_root):
    before, before_hashes, before_meta = snapshot(before_root)
    after, after_hashes, after_meta = snapshot(after_root)
    common = before_hashes.keys() & after_hashes.keys()
    return dict(spec="football-scorecard-cohort-delta-v1", before_inputs=before_meta, after_inputs=after_meta,
                unchanged_forecast_files=sum(before_hashes[k] == after_hashes[k] for k in common),
                modified_forecast_files=[k for k in sorted(common) if before_hashes[k] != after_hashes[k]],
                absent_old_forecast_files=sorted(before_hashes.keys()-after_hashes.keys()),
                ligue1_shadow=shadow_replay(after_root), **changes(before, after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.before, args.after), indent=2, allow_nan=False))
