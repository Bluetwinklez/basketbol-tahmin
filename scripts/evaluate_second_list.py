"""Test the listed pairs once in the 70% to 75% band, as fixed in docs/second-list.md.

The separate register step adds the pairs that passed to the policy as a later group.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.prospective import canonical  # noqa: E402
from bbtahmin.target_picks import TOLERANCE, groups, load_policy, required  # noqa: E402
from scripts.evaluate_football_list_extension import CHOICES, TARGET_PICKS, collect, paired_gain, read  # noqa: E402
from scripts.evaluate_target_picks import (BASKETBALL, FOOTBALL, confirm_season, live_rows, models,  # noqa: E402
                                           one_per_game, save, summary)

LOW, HIGH = .70, .75
MIN_ALL, MIN_CONFIRM, TARGET, FLOOR = 100, 20, .70, .65
OUTPUT = ROOT / "docs/kanit/second_list/result.json"


def listed_pairs(policy):
    """Every pair that the list uses now, with its present minimum."""
    return {(rule["sport"], rule["league"], rule["market"]): required(group, rule)
            for group in groups(policy) for rule in group["rules"]}


def band(frame, minimums):
    """Picks inside the band in games where no listed rule is met. minimums maps a market to its minimum."""
    met = frame.probability >= frame.market.map(minimums).fillna(2) - TOLERANCE
    free = ~frame.event_id.isin(frame.event_id[met])
    return frame[free & (frame.probability >= LOW - TOLERANCE) & (frame.probability < HIGH - TOLERANCE)]


def judge(picks, market, last):
    picks = picks[picks.season <= last]
    rows = dict(all_completed=summary(picks), select=summary(picks[picks.season < last]),
                confirm=summary(picks[picks.season == last]))
    everything, confirm = rows["all_completed"], rows["confirm"]
    against = {choice: paired_gain(picks, market, choice) for choice in CHOICES[market]} if len(picks) else {}
    checks = dict(
        all_completed=everything["n"] >= MIN_ALL and everything["hit_rate"] >= TARGET and everything["ci95"][0] >= FLOOR,
        confirm=confirm["n"] >= MIN_CONFIRM and confirm["hit_rate"] >= FLOOR,
        beats_every_fixed_choice=bool(against) and all(row["ci95"][0] > 0 for row in against.values()))
    return dict(**rows, against_fixed=against, checks=checks, passed=all(checks.values()))


def main(cache, output):
    pairs = listed_pairs(load_policy(TARGET_PICKS / "policy.json"))
    live = live_rows()
    live = live[live.gate].assign(event_id=lambda rows: rows.event_id.astype(str))
    results, kept = [], []
    for league in sorted({key[1] for key in pairs}):
        minimums = {market: value for (_, code, market), value in pairs.items() if code == league}
        past = band(read(cache, league), minimums)
        ledger = band(live[(live.league == league) & live.model.isin(models(league))], minimums)
        for sport, code, market in (key for key in pairs if key[1] == league):
            row = dict(sport=sport, league=league, market=market,
                       **judge(past[past.market == market], market, confirm_season(league)),
                       live=summary(ledger[ledger.market == market]))
            results.append(row)
            if row["passed"]:
                kept.append(past[(past.market == market) & (past.season <= confirm_season(league))])
            print(league, market, row["passed"], row["checks"], row["all_completed"]["n"], row["all_completed"]["hit_rate"],
                  row["confirm"]["n"], row["confirm"]["hit_rate"], row["live"]["n"], row["live"]["hits"])
    together = {}
    if kept:
        order = {(row["league"], row["market"]): row["confirm"]["ci95"][0] for row in results if row["passed"]}
        games = one_per_game(pd.concat(kept), order)
        confirm = games.season == games.league.map(confirm_season)
        together = dict(select=summary(games[~confirm]), confirm=summary(games[confirm]))
    result = dict(spec="second-list-v1", protocol="docs/second-list.md", minimum_probability=LOW, maximum_probability=HIGH,
                  pairs_tested=len(results), pairs=results, passed_together=together)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(together)


def register(registered):
    """Add the passed pairs as a later group. Existing registrations stay as they are."""
    policy, file = load_policy(TARGET_PICKS / "policy.json"), "../second_list/result.json"
    if any(group["evidence"]["file"] == file for group in policy["groups"]):
        raise ValueError("The policy already has this group")
    result = json.loads((TARGET_PICKS / file).read_text(encoding="utf-8"))
    rules = []
    for pair in result["pairs"]:
        if pair["passed"]:
            confirmed = dict(season=confirm_season(pair["league"]), **pair["confirm"])
            rules.append(dict(sport=pair["sport"], league=pair["league"], market=pair["market"], threshold=LOW,
                              models=models(pair["league"]), select=pair["select"], confirm=confirmed, history=confirmed))
    policy["groups"].append(dict(
        registered_at_utc=pd.Timestamp(registered).tz_convert("UTC").isoformat(), minimum_probability=LOW,
        maximum_probability=HIGH, stop_rule=dict(policy["stop_rule"], upper_bound_below=LOW),
        evidence=dict(file=file, canonical_sha256=hashlib.sha256(canonical(result)).hexdigest()), rules=rules))
    save("policy.json", policy)
    load_policy(TARGET_PICKS / "policy.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("collect", "test", "register"))
    parser.add_argument("--league", choices=(*BASKETBALL, *FOOTBALL))
    parser.add_argument("--cache", type=Path, help="Folder outside the repository; not used by register")
    parser.add_argument("--registered", help="Start of the new group (UTC), later than the merge")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()
    if options.step == "register":
        if not options.registered or pd.Timestamp(options.registered) <= pd.Timestamp.now(tz="UTC"):
            parser.error("--registered must be a future UTC time")
        register(options.registered)
        sys.exit()
    if not options.cache:
        parser.error("collect and test need --cache")
    options.cache.mkdir(parents=True, exist_ok=True)
    if options.step == "test":
        main(options.cache, options.output)
    elif not options.league:
        parser.error("collect needs --league")
    else:
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            collect("football" if options.league in FOOTBALL else "basketball", options.league, options.cache)
