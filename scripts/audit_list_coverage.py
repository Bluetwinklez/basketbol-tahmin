"""Which fixtures of pick-list football leagues have a forecast, and why the others do not.

Reads stored files only (no network, no pandas) and takes its clock from the last daily report.
"""
import argparse
import gzip
import json
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

# Leagues with an independent publisher; a test keeps this equal to fixture_confirmation.CODES.
CHECKED_LEAGUES = frozenset("DE1 EN1 EN2 ES1 FR1 IT1 NL1 PT1 TR1".split())
WINDOW_DAYS = 7  # Both the publisher check and the forecast step look this far ahead.


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def listed_leagues(root):
    policy = _json(Path(root) / "docs/kanit/target_picks/policy.json")
    return sorted({rule["league"] for rule in policy["rules"] if rule["sport"] == "football"})


def archive_rows(root, leagues, year):
    """Stored fixtures of the seasons that started last year or this year."""
    folder, rows = Path(root) / "data/football", {}
    for league in leagues:
        for season in (year - 1, year):
            for path in sorted(folder.glob(f"{league}_{season}*.json.gz")) + sorted(
                    folder.glob(f"licensed_overlays/{league}_{season}*.json.gz")):
                for row in json.loads(gzip.decompress(path.read_bytes()).decode("utf8"))["rows"]:
                    rows.setdefault((league, row["season"], row["home"], row["away"]), row)
    return list(rows.values())


def reason(row, skip, check, now):
    """Name why an upcoming fixture has no forecast."""
    if row["league"] not in CHECKED_LEAGUES:
        return "no independent source for this league"
    observation = (check or {}).get("observation")
    if observation:
        start = datetime.fromisoformat(observation["start_utc"])
        if start > now + timedelta(days=WINDOW_DAYS):
            return "kickoff is beyond the forecast window; due on a later run"
        if start <= now:
            return "kickoff has passed"
    elif date.fromisoformat(row["date"]) > now.date() + timedelta(days=WINDOW_DAYS):
        return "not checked yet (more than 7 days ahead); due on a later run"
    elif check:
        return f"publisher match {check['status']} (team names, or date more than 2 days apart)"
    return skip or "not reached by the last run"


def audit(rows, forecasts, report, checks, now, days=14):
    """Upcoming fixtures, each with a forecast or a reason."""
    skips = {s["event_id"]: s["reason"] for s in report["skipped"] if s.get("event_id")}
    reviews = {c["event_id"]: c for c in checks["reviews"]}
    frozen_ids = {f["event_id"] for f in forecasts}
    out = []
    for row in rows:
        day = date.fromisoformat(row["date"])
        if row["status"] != "scheduled" or not now.date() <= day <= now.date() + timedelta(days=days):
            continue
        covered = row["event_id"] in frozen_ids or _frozen(row, forecasts)
        out.append(dict(date=row["date"], league=row["league"], home=row["home"], away=row["away"],
                        reason=None if covered else reason(
                            row, skips.get(row["event_id"]), reviews.get(row["event_id"]), now)))
    return sorted(out, key=lambda r: (r["date"], r["league"], r["home"]))


def _frozen(row, forecasts):
    """A forecast of the same ordered pair within a week covers a moved fixture."""
    day = date.fromisoformat(row["date"])
    return any(all(f[k] == row[k] for k in ("league", "home", "away"))
               and abs((date.fromisoformat(f["date"]) - day).days) <= 7 for f in forecasts)


def past_misses(rows, forecasts, first_day, now):
    """Per league: (fixtures dated since the first forecast and before today, those with none)."""
    totals, missed = Counter(), Counter()
    for row in rows:
        if first_day < date.fromisoformat(row["date"]) < now.date():
            totals[row["league"]] += 1
            missed[row["league"]] += not _frozen(row, forecasts)
    return {league: (totals[league], missed[league]) for league in sorted(totals)}


def run(root, days=14):
    root = Path(root)
    report = _json(root / "data/football_ledger/latest.json")
    checks = _json(root / "data/football_fixture_checks/latest.json")
    now = datetime.fromisoformat(report["checked_at_utc"])
    leagues = listed_leagues(root)
    records = [_json(p) for p in sorted((root / "data/football_ledger/forecasts").glob("*.json"))]
    forecasts = [r["fixture"] for r in records]
    rows = archive_rows(root, leagues, now.year)
    first_day = min((date.fromisoformat(r["recorded_at_utc"][:10]) for r in records), default=now.date())
    return dict(checked_at_utc=report["checked_at_utc"], leagues=leagues,
                upcoming=audit(rows, forecasts, report, checks, now, days),
                past=past_misses(rows, forecasts, first_day, now))


def text(result):
    lines = [f"Last daily run: {result['checked_at_utc']}", "", "Upcoming by day (forecast / without):"]
    days = sorted({r["date"] for r in result["upcoming"]})
    for day in days:
        games = [r for r in result["upcoming"] if r["date"] == day]
        without = [r for r in games if r["reason"]]
        lines.append(f"{day}: {len(games) - len(without)} / {len(without)}")
        for (league, why), count in sorted(Counter((r["league"], r["reason"]) for r in without).items()):
            lines.append(f"  {league} {count}: {why}")
    lines += ["", "Past fixtures since the first forecast (total / never forecast):"]
    lines += [f"{league}: {total} / {missed}" for league, (total, missed) in result["past"].items()]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()
    print(text(run(args.root, args.days)))
