"""Freeze and settle the football rating stack next to every frozen forecast of the ten study leagues.

Registration: docs/football-rating-stack.md. No published forecast, pick or default changes.
"""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.daily import digest as football_digest
from bbtahmin.football.data import load, write_json
from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.football_rating_stack import (
    COEFFICIENTS, LABELS, LEAGUES, Stack, compare, decide, fixture_features, load_coefficients, picks,
    picks_by_league, with_log_odds,
)
from bbtahmin.live_scorecard import _football_games
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, save_new
from bbtahmin.target_picks import load_policy

REPO = Path(__file__).resolve().parents[1]
SHADOW_ROOT = Path("data/football_stack_shadow")
PAIR_SPEC = "football-stack-shadow-pair-v1"
MODEL = "football-rating-stack-v1"
BASE_MODEL = "football-opponent-v1"  # The model behind the forecasts the stack was fitted on.
# Registered before the first pair. A change needs a new ledger directory and a new registration.
START = "2026-12-24T00:00:00+00:00"
PRIMARY_PAIRS = 500
CODE = ("scripts/run_football_stack_shadow.py", "src/bbtahmin/football_rating_stack.py")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def file_hash(paths, root):
    """One hash over sorted file names and bytes."""
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def ledger_forecasts(folder):
    """Checksum-verified frozen football forecasts of the study leagues, by file name."""
    records = {}
    for path in sorted(folder.glob("*.json")):
        record = read(path)
        payload = {key: value for key, value in record.items() if key != "payload_sha256"}
        if football_digest(payload) != record["payload_sha256"]:
            raise ValueError(f"Frozen football forecast hash mismatch: {path.name}")
        if record["fixture"]["league"] in LEAGUES:
            records[path.name] = record
    return records


def before_kickoff(fixture, clock):
    """A known start must be later than the clock. A date-only start needs a later UTC day."""
    if fixture.get("verified_start_utc"):
        return clock < timestamp(fixture["verified_start_utc"])
    return clock.date().isoformat() < fixture["date"]


def stack_probabilities(coefficients, league, base, features):
    row = with_log_odds(pd.DataFrame([dict(features, league=league, base=[base[k] for k in LABELS])]))
    return dict(zip(LABELS, map(float, Stack.load(coefficients).predict(row)[0])))


def freeze_pairs(ledger, forecasts, report, archive, coefficients, hashes, clock):
    """Write one pair per eligible forecast without one. clock is called again before every write."""
    started = clock()
    pending = {(row["fixture"]["league"], row["fixture"]["event_id"]) for row in report["forecasts"]
               if row["status"] == "pending" and not row.get("fixture_review")}
    counts, skipped, groups = Counter(new=0, reused=0), [], {}
    for name, record in forecasts.items():
        fixture = record["fixture"]
        if (ledger / name).exists():
            counts["reused"] += 1
            continue
        if not before_kickoff(fixture, started):
            continue
        reason = None
        if timestamp(record["recorded_at_utc"]) > started:
            reason = "Forecast is dated after the clock"
        elif (fixture["league"], fixture["event_id"]) not in pending:
            reason = "Not pending in the latest football report, or under fixture review"
        elif record["prediction"]["model"] != BASE_MODEL:
            reason = "Base model is not the one the stack was fitted on"
        if reason:
            skipped.append(dict(event_id=fixture["event_id"], reason=reason))
            continue
        # The stack may not know a result that the base forecast could not know.
        cutoff = record["prediction"]["training_cutoff_exclusive"]
        if cutoff > record["recorded_at_utc"][:10]:
            raise ValueError(f"Base training cutoff follows its forecast date: {name}")
        groups.setdefault((fixture["league"], cutoff), []).append((name, record))
    for (league, cutoff), items in sorted(groups.items()):
        table = fixture_features(archive[archive.league == league], [record["fixture"] for _, record in items], cutoff)
        for (name, record), features in zip(items, table.to_dict("records")):
            fixture, base = record["fixture"], record["prediction"]
            event = features.pop("event_id")
            features = {key: float(value) for key, value in features.items()}
            probabilities = stack_probabilities(coefficients, league, base["probabilities"], features)
            recorded = clock()
            if not before_kickoff(fixture, recorded):
                skipped.append(dict(event_id=event, reason="Kickoff passed before the pair was written"))
                continue
            save_new(ledger / name, dict(
                spec=PAIR_SPEC, recorded_at_utc=recorded.isoformat(), event_id=event, league=league,
                season=fixture["season"], home=fixture["home"], away=fixture["away"], match_date=fixture["date"],
                kickoff_utc=fixture.get("verified_start_utc"),
                base=dict(model=base["model"], recorded_at_utc=record["recorded_at_utc"],
                          probabilities={k: base["probabilities"][k] for k in LABELS}),
                stack=dict(model=MODEL, ratings_cutoff_exclusive=cutoff, features=features, probabilities=probabilities),
                hashes=dict(hashes, base_payload_sha256=record["payload_sha256"])))
            counts["new"] += 1
    return dict(counts), skipped


def saved_pairs(ledger, forecasts, coefficients, start):
    """Reread every pair and check it against its frozen forecast and the fixed coefficients."""
    pairs = {}
    for path in sorted(ledger.glob("*.json")):
        pair, base = checked(read(path)), forecasts.get(path.name)
        if (pair["spec"] != PAIR_SPEC or base is None
                or pair["hashes"]["base_payload_sha256"] != base["payload_sha256"]
                or pair["hashes"]["coefficients_sha256"] != coefficients["sha256"]
                or any(pair[k] != base["fixture"][k] for k in ("event_id", "league", "season", "home", "away"))
                or pair["match_date"] != base["fixture"]["date"]
                or pair["kickoff_utc"] != base["fixture"].get("verified_start_utc")
                or any(pair["base"]["probabilities"][k] != base["prediction"]["probabilities"][k] for k in LABELS)
                or pair["stack"]["ratings_cutoff_exclusive"] != base["prediction"]["training_cutoff_exclusive"]):
            raise ValueError(f"Saved pair does not match its frozen forecast or coefficients: {path.name}")
        recorded = timestamp(pair["recorded_at_utc"])
        if not max(start, timestamp(base["recorded_at_utc"])) <= recorded or not before_kickoff(base["fixture"], recorded):
            raise ValueError(f"Saved pair has an invalid freeze time: {path.name}")
        again = stack_probabilities(coefficients, pair["league"], pair["base"]["probabilities"], pair["stack"]["features"])
        if not np.allclose([again[k] for k in LABELS], [pair["stack"]["probabilities"][k] for k in LABELS], atol=1e-9):
            raise ValueError(f"Saved stack probabilities cannot be reproduced: {path.name}")
        pairs[pair["league"], pair["event_id"]] = pair
    return pairs


def settle(pairs, games):
    """Pairs with an accepted final, by kickoff then event ID."""
    rows = []
    for game in games:
        pair = pairs.get((game.league, game.event_id))
        if pair is None:
            continue
        if timestamp(pair["recorded_at_utc"]) >= game.start:
            raise ValueError(f"Pair was not frozen before kickoff: {game.event_id}")
        rows.append(dict(event_id=game.event_id, league=game.league, start=game.start,
                         date=game.start.date().isoformat(), y=game.outcome,
                         home_goals=game.final_score[0], away_goals=game.final_score[1], pair_sha256=pair["sha256"],
                         base=[pair["base"]["probabilities"][k] for k in LABELS],
                         stack=[pair["stack"]["probabilities"][k] for k in LABELS]))
    return sorted(rows, key=lambda row: (row["start"], row["event_id"]))


def summarize(rows, policy):
    if not rows:
        return dict(games=0)
    frame = pd.DataFrame(rows)
    base, stack = np.array(frame.base.tolist()), np.array(frame["stack"].tolist())
    return dict(compare(frame, base, stack), match_dates=int(frame.date.nunique()),
                picks_at_least_75=dict(base=picks(frame, base, policy), stack=picks(frame, stack, policy)))


def summarize_picks_by_league(rows, policy):
    if not rows:
        return {}
    frame = pd.DataFrame(rows)
    base, stack = np.array(frame.base.tolist()), np.array(frame["stack"].tolist())
    return picks_by_league(frame, base, stack, policy)


def primary_read(path, rows, policy, clock):
    """The one registered read: the first 500 settled pairs, written once and never recomputed."""
    if path.exists():
        return checked(read(path))
    if len(rows) < PRIMARY_PAIRS:
        return None
    chosen = rows[:PRIMARY_PAIRS]
    result = summarize(chosen, policy)
    return save_new(path, dict(
        spec="football-stack-shadow-primary-read-v1", read_at_utc=clock.isoformat(), start_utc=START,
        result=result, decision=decide(result),
        games=[{k: row[k] for k in ("event_id", "pair_sha256", "home_goals", "away_goals")} for row in chosen]))


def markdown(report):
    lines = ["# Football rating stack shadow run", "",
             f"Checked {report['checked_at_utc'][:16].replace('T', ' ')} UTC. Pairs: {report['pairs']}. "
             f"Settled: {report['settled']['games']}. Not settled: {report['unsettled']}.", ""]
    primary = report["primary_read"]
    if primary:
        lines.append(f"**Primary read ({PRIMARY_PAIRS} pairs, {primary['read_at_utc'][:10]}): "
                     f"{'passed' if primary['decision']['passed'] else 'not passed'}.** Later numbers are descriptive.")
    else:
        lines.append(f"The only decision is read once, at {PRIMARY_PAIRS} settled pairs. "
                     "Until then every number here is descriptive.")

    def pick_cell(row):
        return f"{row['hits']} of {row['n']} ({row['hit_rate']:.1%})" if row["n"] else "none"

    for title, result in (("All settled pairs", report["settled"]), ("Primary read", primary and primary["result"])):
        if not result or not result["games"]:
            continue
        n, base, stack, change = result["games"], *result["arms"].values(), result["stack_minus_base"]

        def ci(name, scale=1, digits=5):
            low, high = change[name]["ci95"]
            return (f"{scale * change[name]['delta']:+.{digits}f} "
                    f"[{scale * low:+.{digits}f}, {scale * high:+.{digits}f}]")
        lines += ["", f"## {title}", "", f"{n} games on {result['match_dates']} dates. "
                  "Intervals resample match dates.", "",
                  "| | Base | Stack | Stack minus base (95% interval) |", "|---|---:|---:|---:|"]
        for label, key, name in (("Correct 1X2", "correct", "correct_1x2"),
                                 ("Double chance", "double_chance_correct", "double_chance")):
            lines.append(f"| {label} | {base[key]} ({base[key] / n:.1%}) | {stack[key]} ({stack[key] / n:.1%}) "
                         f"| {ci(name, 100, 2)} pp |")
        for label, key in (("Brier", "brier"), ("Log loss", "log_loss")):
            lines.append(f"| {label} | {base[key]:.5f} | {stack[key]:.5f} | {ci(key)} |")
        chosen = [result["picks_at_least_75"][arm]["all"] for arm in ("base", "stack")]
        lines.append("| Picks of at least 75% | " + " | ".join(pick_cell(row) for row in chosen)
                     + " | not paired |")
    by_league = report.get("picks_at_least_75_by_league") or {}
    if by_league:
        lines += ["", "## Picks of at least 75% by league (descriptive)", "",
                  "All settled pairs. Base and stack columns are not paired. "
                  "The last four columns count games where both arms list a pick.", "",
                  "| League | Base | Stack | Both hit | Only base | Only stack | Neither |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for league, entry in by_league.items():
            paired = entry["paired"]
            lines.append(
                f"| {league} | {pick_cell(entry['base'])} | {pick_cell(entry['stack'])} "
                f"| {paired['both_hit']} | {paired['only_base']} | {paired['only_stack']} | {paired['neither']} |"
            )
    return "\n".join(lines + ["", "Research only. The published forecasts do not use the stack.", ""])


def run(output=SHADOW_ROOT, *, root=REPO, now=None, start=START):
    """now and start are for tests and dry runs. The command line always uses the real clock."""
    root, output, start = Path(root), Path(output), timestamp(start)

    def clock():
        return timestamp(now or pd.Timestamp.now(tz="UTC"))
    coefficients = load_coefficients()
    football = root / "data/football_ledger"
    forecasts, report = ledger_forecasts(football / "forecasts"), read(football / "latest.json")
    ledger = output / "forecasts"
    counts, skipped = dict(new=0, reused=0), []
    if clock() >= start:
        archive_files = [*(root / "data/football").glob("*_20*.json.gz"),
                         *(root / "data/football/licensed_overlays").glob("*.json.gz"),
                         root / "data/football/fixture_reviews.json"]
        archive = load(root / "data/football")
        hashes = dict(coefficients_sha256=coefficients["sha256"],
                      code_sha256=file_hash([REPO / name for name in CODE], REPO),
                      archive_sha256=file_hash([path for path in archive_files if path.exists()], root))
        counts, skipped = freeze_pairs(ledger, forecasts, report, archive, coefficients, hashes, clock)
    pairs = saved_pairs(ledger, forecasts, coefficients, start)
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    # The scorecard's join: publisher finals of the football ledger without disputed or reviewed games.
    games, *_ = _football_games([read(path) for path in sorted((football / "forecasts").glob("*.json"))],
                                report, evidence)
    rows = settle(pairs, games)
    policy = load_policy(REPO / "docs/kanit/target_picks/policy.json")
    result = dict(
        spec="football-stack-shadow-report-v1", checked_at_utc=clock().isoformat(), start_utc=start.isoformat(),
        model=MODEL, coefficients_sha256=coefficients["sha256"], pairs=len(pairs), new_pairs=counts["new"],
        reused_pairs=counts["reused"], skipped=skipped, unsettled=len(pairs) - len(rows),
        settled=summarize(rows, policy),
        picks_at_least_75_by_league=summarize_picks_by_league(rows, policy),
        primary_pairs=PRIMARY_PAIRS,
        primary_read=primary_read(output / "primary_read.json", rows, policy, clock()),
        production_default_changed=False)
    write_json(output / "latest.json", result)
    (output / "latest.md").write_text(markdown(result), encoding="utf-8", newline="\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SHADOW_ROOT)
    report = run(parser.parse_args().output)
    summary = ("### Football rating stack shadow run\n\n"
               f"New pairs: {report['new_pairs']}. Reused: {report['reused_pairs']}. Verified: {report['pairs']}. "
               f"Settled: {report['settled']['games']}. Skipped: {len(report['skipped'])}. "
               f"Primary read: {'done' if report['primary_read'] else 'not yet'}.\n")
    print(summary, end="")
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(summary)


if __name__ == "__main__":
    main()
