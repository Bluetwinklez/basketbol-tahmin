"""Reproduce the frozen live scorecard and export its match-level audit."""

import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path

from bbtahmin import live_scorecard as score
from bbtahmin.quality import timestamp
from scripts.live_scorecard import read_ledgers, run


def rows(root):
    basketball, checks, football, report, evidence = read_ledgers(root)
    bgames, bcutoff, _ = score._basketball_games(basketball, checks)
    fgames, fcutoff, _, conflicts = score._football_games(football, report, evidence)
    conflict_by_id = {(r["league"], r["event_id"]): r["reason"] for r in conflicts}
    games = {(sport, game.league, game.event_id): game
             for sport, group in (("basketball", bgames), ("football", fgames)) for game in group}
    b_records, f_records = {}, {}
    b_counts, f_counts = Counter(), Counter()
    captures = {}
    for check in checks:
        for batch in check["settlements"]:
            for result in batch["games"]:
                if result["status"] == "final":
                    key = batch["forecast_sha256"], result["event_id"]
                    capture = timestamp(result["captured_at"])
                    if key not in captures or capture < captures[key][0]:
                        captures[key] = capture, result
    for record in basketball:
        for item in record["forecasts"]:
            key = score._key(item["fixture"])
            b_counts[key] += 1
            score._retain_earliest(b_records, item["fixture"], record, item)
    for record in football:
        key = score._key(record["fixture"])
        f_counts[key] += 1
        score._retain_earliest(f_records, record["fixture"], record, record)

    def base(sport, key, frozen, repeats):
        time, digest, item = frozen
        fixture = item["fixture"]
        game = games.get((sport, *key))
        return dict(sport=sport, league=key[0], event_id=key[1], home=fixture["home"], away=fixture["away"],
                    forecast_sha256=digest, frozen_at_utc=time.isoformat(), repeat_forecasts=repeats - 1,
                    first_final_observed_utc=game.known_at.isoformat() if game and game.known_at is not None else "",
                    correct=int(max(range(len(game.probabilities)), key=game.probabilities.__getitem__)
                                == game.outcome) if game else "",
                    final_score="", probabilities=",".join(map(str, game.probabilities)) if game else "",
                    review_reason="", late_observation="", moved_kickoff="", known_kickoff_utc="",
                    archive_match_date="", kickoff_due="", status="")

    def kickoff(row, start, day, clock):
        row["archive_match_date"] = day
        if start:
            actual = timestamp(start)
            row["known_kickoff_utc"] = actual.isoformat()
            row["kickoff_due"] = "yes" if actual <= clock else "no"
            if row["first_final_observed_utc"]:
                delay = timestamp(row["first_final_observed_utc"]) - actual
                row["late_observation"] = "yes" if delay.total_seconds() > 86400 else "no"
        elif day:
            row["kickoff_due"] = "archive_day_passed" if day < clock.date().isoformat() else (
                "no" if day > clock.date().isoformat() else "unknown")

    for key, frozen in sorted(b_records.items()):
        row = base("basketball", key, frozen, b_counts[key])
        fixture = frozen[2]["fixture"]
        kickoff(row, fixture["start_utc"], "", bcutoff)
        final = captures.get((frozen[1], key[1]))
        if final:
            row["final_score"] = f'{final[1]["actual_home"]}-{final[1]["actual_away"]}'
        row["status"] = "scored" if ("basketball", *key) in games else "pending"
        yield row

    aliases, _, _ = score._football_evidence(evidence, fcutoff)
    report_rows = {score._key(r["fixture"]): r for r in report["forecasts"]}
    seen = set()
    for key, frozen in sorted(f_records.items(), key=lambda item: item[1][0]):
        row = base("football", key, frozen, f_counts[key])
        fixture = frozen[2]["fixture"]
        kickoff(row, fixture.get("verified_start_utc"), fixture["date"], fcutoff)
        daily = report_rows.get(key)
        status = "outside_daily_report"
        provider = fixture.get("independent_fixture", {}).get("provider_event_id")
        providers = {(key[0], str(provider))} if provider else aliases.get(key, set())
        if daily is not None:
            canonical_provider = next(iter(providers)) if len(providers) == 1 else None
            duplicate = canonical_provider is not None and canonical_provider in seen
            if canonical_provider is not None:
                seen.add(canonical_provider)
            result = daily.get("result")
            if result:
                row["final_score"] = f'{result["actual_home"]}-{result["actual_away"]}'
            if duplicate:
                status = "duplicate_provider"
            elif review := daily.get("fixture_review"):
                status = "fixture_review"
                row["review_reason"] = review["status"]
                observed = timestamp(review["observed_start_utc"])
                row["moved_kickoff"] = "utc_date_disagrees" if observed.date().isoformat() != fixture["date"] else ""
                kickoff(row, review["observed_start_utc"], fixture["date"], fcutoff)
            elif key in conflict_by_id:
                status = "final_conflict"
                row["review_reason"] = conflict_by_id[key]
            elif ("football", *key) in games:
                status = "scored"
            elif daily["status"] == "publisher_final":
                status = "no_verified_kickoff"
                p = daily["prediction"]["probabilities"]
                row["probabilities"] = ",".join(str(p[label]) for label in score.CLASSES["football"])
                row["correct"] = int(max(score.CLASSES["football"], key=p.__getitem__)
                                     == result["actual_outcome"])
            else:
                status = "pending"
        row["status"] = status
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    snapshot = run(args.root, args.output)
    audit = list(rows(args.root))
    leagues = defaultdict(Counter)
    for row in audit:
        counts = leagues[row["sport"], row["league"]]
        counts["predicted"] += 1
        counts["kickoff_due_verified"] += row["kickoff_due"] == "yes"
        counts["archive_day_passed_kickoff_unverified"] += row["kickoff_due"] == "archive_day_passed"
        status = row["status"]
        counts[status] += 1
        counts["scored_correct"] += row["correct"] if status == "scored" else 0
        counts["legacy_correct"] += row["correct"] if status == "no_verified_kickoff" else 0
        counts["repeat_forecasts"] += row["repeat_forecasts"]
        counts["fixture_utc_date_disagrees"] += bool(row["moved_kickoff"])
        counts["first_final_observed_over_24h_after_kickoff"] += row["late_observation"] == "yes"
        counts["scored_first_final_observation_unknown"] += status == "scored" and not row["first_final_observed_utc"]
        counts["due_pending_verified"] += status == "pending" and row["kickoff_due"] == "yes"
        counts["excluded"] += status not in {"scored", "pending", "outside_daily_report"}
    for sport, data in snapshot["sports"].items():
        available = data["availability"]["by_league"]
        for (row_sport, league), values in leagues.items():
            if sport != row_sport:
                continue
            for name, number in available.get(league, {}).items():
                if name not in {"scored_without_observation"} and values[name] != number:
                    raise ValueError(f"Audit diverges from scorecard: {sport}/{league}/{name}")
    for filename, data in (("audit-fixtures.csv", audit), ("audit-leagues.csv", [{"sport": sport,
            "league": league, **counts} for (sport, league), counts in sorted(leagues.items())])):
        fields = list(dict.fromkeys(key for row in data for key in row))
        with (args.output / filename).open("w", encoding="utf-8", newline="") as stream:
            output = csv.DictWriter(stream, fields)
            output.writeheader()
            output.writerows(data)


if __name__ == "__main__":
    main()
