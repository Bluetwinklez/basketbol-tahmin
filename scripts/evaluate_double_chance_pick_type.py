"""Double chance pick types, as registered in docs/double-chance-pick-type.md.

Reads the walk-forward pick cache, lists picks by the first registration's rules and
reports each pick type and probability band. It changes no list, rule or probability.
No pandas, and no bbtahmin import, which would load it.
"""
import argparse
import csv
import hashlib
import io
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "docs/kanit/target_picks/policy.json"
LEDGER_VIEW = ROOT / "docs/kanit/live_scorecard/target_picks.json"
OUTPUT = ROOT / "docs/kanit/pick_type/result.json"
CONFIRM_SEASON = {"BR1": "2025"}
# Same values as bbtahmin.target_picks.
TOLERANCE = 1e-9
Z95 = 1.959963984540054
TYPES = ("12", "1X", "X2")
BANDS = (("75%-80%", .75, .80), ("80%-90%", .80, .90), ("90%-100%", .90, 1.0))
UPPER_BELOW, HIT_BELOW = .77, .75
PERIODS = ("earlier", "confirm")


def wilson(rate, n):
    denominator = 1 + Z95**2 / n
    center = (rate + Z95**2 / (2 * n)) / denominator
    radius = Z95 * (rate * (1 - rate) / n + Z95**2 / (4 * n**2)) ** .5 / denominator
    return [max(0., center - radius), min(1., center + radius)]


def summary(picks):
    n, hits = len(picks), sum(row["hit"] for row in picks)
    return dict(n=n, hits=hits, hit_rate=hits / n if n else None,
                ci95=wilson(hits / n, n) if n else None,
                mean_probability=sum(row["probability"] for row in picks) / n if n else None)


def read(path, hashes):
    """File text, with its SHA-256 noted under the file name."""
    content = path.read_bytes()
    hashes[path.name] = hashlib.sha256(content).hexdigest()
    return content.decode("utf-8")


def period(league, season):
    last = CONFIRM_SEASON.get(league, "2025-26")
    return "confirm" if season == last else "earlier" if season < last else None


def listed_picks(rows, policy):
    """One pick per game among the rows that meet a rule, ranked as the published list ranks them."""
    rules = {(rule["league"], rule["market"]): rule for rule in policy["rules"]}
    best, met = {}, {}
    for row in rows:
        rule = rules.get((row["league"], row["market"]))
        when = period(row["league"], row["season"])
        probability = float(row["probability"])
        if (rule is None or when is None
                or probability < max(rule["threshold"], policy["minimum_probability"]) - TOLERANCE):
            continue
        game = (row["league"], row["event_id"])
        rank = (rule["confirm"]["ci95"][0], row["market"])
        met[game] = met.get(game, 0) + 1
        if game not in best or rank > best[game][0]:
            best[game] = (rank, dict(league=row["league"], event_id=row["event_id"], market=row["market"],
                                     pick=row["pick"], probability=probability, period=when,
                                     date=row["date"], hit=row["hit"] == "True"))
    return [dict(pick, other_markets=met[game] - 1) for game, (_, pick) in best.items()]


def band(probability):
    for label, _, upper in BANDS[:-1]:
        if probability < upper - TOLERANCE:
            return label
    return BANDS[-1][0]


def class_of(pick):
    return (pick["pick"], band(pick["probability"])) if pick["market"] == "double_chance" else None


def below_floor(earlier, confirm):
    return bool(earlier["n"] and confirm["n"]
                and earlier["ci95"][1] < UPPER_BELOW and confirm["hit_rate"] < HIT_BELOW)


def weeks(picks):
    """Calendar weeks with any listed pick, per period."""
    return {name: len({date.fromisoformat(p["date"]).isocalendar()[:2] for p in picks if p["period"] == name})
            for name in PERIODS}


def classes(picks):
    result = []
    for pick_type in TYPES:
        for label, _, _ in BANDS:
            part = [p for p in picks if class_of(p) == (pick_type, label)]
            row = {name: summary([p for p in part if p["period"] == name]) for name in PERIODS}
            result.append(dict(pick=pick_type, band=label, **row,
                               below_floor=below_floor(row["earlier"], row["confirm"])))
    return result


def evaluate(picks):
    table = classes(picks)
    failing = {(row["pick"], row["band"]) for row in table if row["below_floor"]}
    kept = [p for p in picks if class_of(p) not in failing]
    weeks_of = weeks(picks)  # The same weeks for both lists, so volumes compare.

    def listing(part):
        rows = {}
        for name in PERIODS:
            chosen = [p for p in part if p["period"] == name]
            rows[name] = dict(summary(chosen), picks_per_week=len(chosen) / weeks_of[name] if weeks_of[name] else None)
        return rows
    other = [p for p in picks if class_of(p) is None]
    return dict(
        classes=table,
        other_markets={name: summary([p for p in other if p["period"] == name]) for name in PERIODS},
        list_total=listing(picks),
        without_failing_classes_retrospective_selected_on_same_data=dict(
            listing(kept), removed_games_with_another_qualifying_market=sum(
                1 for p in picks if class_of(p) in failing and p["other_markets"])),
        weeks_with_a_pick=weeks_of)


def check_totals(result, record):
    """The listed picks must be the list's own: same number of picks and hits."""
    for name, key in (("earlier", "select"), ("confirm", "confirm")):
        ours, theirs = result["list_total"][name], record[key]
        if (ours["n"], ours["hits"]) != (theirs["n"], theirs["hits"]):
            raise ValueError(f"{name}: {ours['hits']}/{ours['n']} picks, the list's record has "
                             f"{theirs['hits']}/{theirs['n']}")


def live_view(view, policy):
    """What the published list shows for the first registration. Reported only."""
    start = policy["registered_at_utc"]
    pending = [dict(market=p["market"], pick=p["pick"], probability=p["model_probability"])
               for p in view["picks"] if p.get("registered_at_utc", start) == start]
    counts = {f"{kind} {label}": sum(class_of(p) == (kind, label) for p in pending)
              for kind in TYPES for label, _, _ in BANDS}
    total = next(row for row in view["results"]["totals"] if row["registered_at_utc"] == start)
    return dict(generated_at_utc=view["generated_at_utc"], settled_since_registration=total,
                upcoming_picks=len(pending), upcoming_by_class=counts,
                retrospective_record_not_split_by_type=view["record"]["live"])


def run(cache):
    hashes = {}
    policy = json.loads(read(POLICY, hashes))
    rows = []
    for league in sorted({rule["league"] for rule in policy["rules"]}):
        rows += csv.DictReader(io.StringIO(read(cache / f"{league}.csv", hashes), newline=""))
    result = evaluate(listed_picks(rows, policy))
    check_totals(result, policy["record"])
    live = live_view(json.loads(read(LEDGER_VIEW, hashes)), policy)
    return dict(spec="double-chance-pick-type-v1", protocol="docs/double-chance-pick-type.md",
                criterion=dict(earlier_upper_bound_below=UPPER_BELOW, confirm_hit_rate_below=HIT_BELOW),
                sha256=hashes, **result, live_reported_only=live)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Folder with the walk-forward pick CSV files")
    options = parser.parse_args()
    value = run(options.cache)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    for row in value["classes"]:
        print(row["pick"], row["band"], row["below_floor"],
              *[(row[n]["n"], row[n]["hits"], row[n]["ci95"] and [round(x, 3) for x in (row[n]["hit_rate"], *row[n]["ci95"])])
                for n in PERIODS])
    for key in ("other_markets", "list_total", "without_failing_classes_retrospective_selected_on_same_data",
                "weeks_with_a_pick", "live_reported_only"):
        print(key, json.dumps(value[key]))
