"""How often the pick list's stop rule suspends a rule whose true hit rate is known.

A fixed-seed simulation. League shares are the listed pick counts of the last completed season,
one rule per league. No outcomes are read. The core tier's withdrawal rule is simulated the same way,
on its total.
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

SEED, RUNS, LOOKS = 20261222, 20000, 2
CORE_LOOKS = 5


def shares(folder, policy):
    def read(name):
        return json.loads((folder / name).read_text(encoding="utf-8"))
    rules = {rule["league"] for rule in policy["rules"]}
    listed = read("floor.json")["minimums"]["0.75"]["confirm"]["by_league"]
    counts = {league: row["n"] for league, row in listed.items() if league in rules}
    counts.update({row["league"]: row["confirm"]["n"] for row in read("extension.json")["leagues"] if row["passed"]})
    if "japan" in policy:
        counts.update({row["league"]: row["confirm"]["n"] for row in read("japan.json")["leagues"] if row["passed"]})
    return dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])))


def simulate(stop, counts, rate, wilson):
    """Share of runs in which each rule, and any rule, is suspended by the last look."""
    rng, names, stopped, any_stopped = random.Random(SEED), list(counts), Counter(), 0
    for _ in range(RUNS):
        n, hits, out, listed = Counter(), Counter(), set(), 0
        while listed < LOOKS * stop["look_every"]:
            name = rng.choices(names, weights=list(counts.values()))[0]
            if name in out:
                continue  # A suspended rule adds no picks.
            listed += 1
            n[name] += 1
            hits[name] += rng.random() < rate
            if listed % stop["look_every"] == 0:
                out.update(key for key in n if n[key] >= stop["min_picks"]
                           and wilson(hits[key] / n[key], n[key])[1] < stop["upper_bound_below"])
        stopped.update(out)
        any_stopped += bool(out)
    return {name: stopped[name] / RUNS for name in names}, any_stopped / RUNS


def simulate_core(stop, rate, wilson, looks=CORE_LOOKS):
    """Share of runs in which the core tier is withdrawn at or before each look."""
    rng, withdrawn = random.Random(SEED), Counter()
    for _ in range(RUNS):
        hits = 0
        for number in range(1, looks + 1):
            hits += sum(rng.random() < rate for _ in range(stop["look_every"]))
            n = number * stop["look_every"]
            if wilson(hits / n, n)[1] < stop["upper_bound_below"]:
                withdrawn[number] += 1
                break
    return [sum(withdrawn[k] for k in range(1, number + 1)) / RUNS for number in range(1, looks + 1)]


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    from bbtahmin.target_picks import load_policy, wilson

    folder = root / "docs/kanit/target_picks"
    policy = load_policy(folder / "policy.json")
    counts = shares(folder, policy)
    for rate in (.80, .65):
        by_rule, any_rule = simulate(policy["stop_rule"], counts, rate, wilson)
        print(f"True hit rate {rate:.0%}: at least one rule suspended in {any_rule:.1%} of runs")
        for name, value in by_rule.items():
            print(f"  {name}: share {counts[name] / sum(counts.values()):.1%}, suspended {value:.1%}")
    if "core" in policy:
        for rate in (.87, .84, .80, .75, .70):
            by_look = simulate_core(policy["core"]["stop_rule"], rate, wilson)
            print(f"Core tier, true hit rate {rate:.0%}: withdrawn by look 1 to {CORE_LOOKS}: "
                  + ", ".join(f"{value:.2%}" for value in by_look))
