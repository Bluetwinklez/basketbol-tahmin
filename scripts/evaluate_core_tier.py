"""Measure the core tier of the pick list on the cached walk-forward picks (docs/target-picks.md).

The tier is a view of the main list: the list's own pick of each game, kept when its model
probability is at least 80%. evaluate writes docs/kanit/target_picks/tiers.json, register adds
the tier to the policy. Standard library only, so it runs with little memory.
"""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

TARGET_PICKS = Path(__file__).resolve().parents[1] / "docs/kanit/target_picks"
MINIMUM, MARKED, FLOORS = .80, .85, (.75, .80, .85)
STOP_RULE = dict(look_every=200, upper_bound_below=.80)
# Read on 25 December 2026, before this script existed: (hits rate, picks) of 2025-26.
EXPECTED = {"0.80": (.871, 1363), "0.85": (.915, 634)}
# The next two and wilson() equal bbtahmin.target_picks, which cannot be imported without pandas.
TOLERANCE = 1e-9
Z95 = 1.959963984540054


def wilson(rate, n):
    denominator = 1 + Z95**2 / n
    center = (rate + Z95**2 / (2 * n)) / denominator
    radius = Z95 * (rate * (1 - rate) / n + Z95**2 / (4 * n**2)) ** .5 / denominator
    return [float(max(0, center - radius)), float(min(1, center + radius))]


def digest(value):
    """SHA-256 of the canonical JSON form, as the policy check computes it."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def last_season(league):
    return "2025" if league == "BR1" else "2025-26"


def main_picks(rows, rules, minimum):
    """The main list's pick of every game, chosen as target_picks.choose_pick does.

    rows are dicts of one or more leagues. The tier's floor must not be applied before this choice:
    the list may show a lower-probability market of the same game.
    """
    games = {}
    for row in rows:
        rule = rules.get((row["league"], row["market"]))
        if rule is None or float(row["probability"]) < max(rule["threshold"], minimum) - TOLERANCE:
            continue
        key, rank = (row["league"], row["event_id"]), (rule["confirm"]["ci95"][0], row["market"])
        if key not in games or rank > games[key][0]:
            games[key] = rank, row
    return [row for _, row in games.values()]


def summary(rows, weeks):
    n, hits = len(rows), sum(row["hit"] == "True" for row in rows)
    return dict(n=n, hits=hits, hit_rate=hits / n if n else None, ci95=wilson(hits / n, n) if n else None,
                mean_probability=sum(float(row["probability"]) for row in rows) / n if n else None,
                picks_per_week=n / weeks)


def split(rows, field, weeks):
    parts = defaultdict(list)
    for row in rows:
        parts[row[field]].append(row)
    return {name: summary(part, weeks) for name, part in sorted(parts.items())}


def evaluate(cache, policy):
    rules = {(rule["league"], rule["market"]): rule for rule in policy["rules"]}
    hashes, rows, weeks = {}, defaultdict(list), defaultdict(set)
    for league in sorted({league for league, _ in rules}):
        content = (cache / f"{league}.csv").read_bytes()
        hashes[f"{league}.csv"] = hashlib.sha256(content).hexdigest()
        for row in csv.DictReader(content.decode("utf-8").splitlines()):
            if row["season"] > last_season(league):
                continue
            period = "confirm" if row["season"] == last_season(league) else "select"
            rows[period].append(row)
            weeks[period].add(date.fromisoformat(row["date"][:10]).isocalendar()[:2])
    periods = {}
    for period in ("confirm", "select"):
        picks, count = main_picks(rows[period], rules, policy["minimum_probability"]), len(weeks[period])
        floors = {}
        for floor in FLOORS:
            kept = [row for row in picks if float(row["probability"]) >= floor - TOLERANCE]
            floors[f"{floor:.2f}"] = dict(all=summary(kept, count), by_sport=split(kept, "sport", count),
                                          by_league=split(kept, "league", count))
        periods[period] = dict(weeks_with_games=count, floors=floors)
    return dict(
        spec="core-tier-v1", minimum_probability=MINIMUM, marked_probability=MARKED,
        main_minimum_probability=policy["minimum_probability"],
        rules=[dict(sport=rule["sport"], league=rule["league"], market=rule["market"], threshold=rule["threshold"],
                    rank=rule["confirm"]["ci95"][0]) for rule in policy["rules"]],
        cache_sha256=hashes, periods=periods)


def check(result, policy):
    """Refuse a result that does not reproduce the published record and the plan's numbers."""
    for period in ("confirm", "select"):
        row, record = result["periods"][period]["floors"]["0.75"]["all"], policy["record"][period]
        if (row["n"], row["hits"]) != (record["n"], record["hits"]):
            raise ValueError(f"The main list's {period} record is not reproduced: {row}")
    for floor, (rate, n) in EXPECTED.items():
        row = result["periods"]["confirm"]["floors"][floor]["all"]
        if (round(row["hit_rate"], 3), row["n"]) != (rate, n):
            raise ValueError(f"The planned numbers at {floor} are not reproduced: {row}")


def record(result):
    """What the policy repeats of the evidence: both floors in both periods."""
    return {name: {period: result["periods"][period]["floors"][f"{floor:.2f}"]["all"] for period in ("confirm", "select")}
            for name, floor in (("core", MINIMUM), ("marked", MARKED))}


def _write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def register(folder, registered):
    """Add the tier to the policy, or move its start. The rest of the policy stays as it is."""
    policy = json.loads((folder / "policy.json").read_text(encoding="utf-8"))
    result = json.loads((folder / "tiers.json").read_text(encoding="utf-8"))
    check(result, policy)
    policy["core"] = dict(
        registered_at_utc=registered.isoformat(), minimum_probability=MINIMUM, marked_probability=MARKED,
        stop_rule=STOP_RULE, evidence=dict(file="tiers.json", canonical_sha256=digest(result)), record=record(result))
    _write(folder / "policy.json", policy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("evaluate", "register"))
    parser.add_argument("--cache", type=Path, help="Folder of evaluate_target_picks.py collect; for evaluate")
    parser.add_argument("--registered", type=datetime.fromisoformat,
                        help="Start of the tier (UTC), later than the merge; for register")
    options = parser.parse_args()
    if options.step == "register":
        start = options.registered
        if start is None or start.tzinfo is None or start <= datetime.now(timezone.utc):
            parser.error("--registered must be a future time with a timezone")
        register(TARGET_PICKS, start.astimezone(timezone.utc))
    elif not options.cache:
        parser.error("evaluate needs --cache")
    else:
        published = json.loads((TARGET_PICKS / "policy.json").read_text(encoding="utf-8"))
        measured = evaluate(options.cache, published)
        check(measured, published)
        _write(TARGET_PICKS / "tiers.json", measured)
        for period, part in measured["periods"].items():
            for floor, row in part["floors"].items():
                print(period, floor, row["all"])
