"""Test every unlisted pick list pair once, as fixed in docs/football-list-extension.md.

The test reads the listed policy and never changes it. The separate register step adds the pairs
that passed to the policy as a later registration group.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.prospective import canonical  # noqa: E402
from bbtahmin.target_picks import MARKETS, candidates, hit, load_policy  # noqa: E402
from scripts.evaluate_target_picks import (BASKETBALL, FOOTBALL, MIN_CONFIRM, MIN_SELECT, TARGET,  # noqa: E402
                                           basketball_rows, confirm_season, football_rows, live_rows,
                                           models, one_per_game, save, selected, summary)

MINIMUM, SEED, RESAMPLES = .75, 20261222, 10_000
CHOICES = {"winner": ("home", "away"), "1x2": ("home", "draw", "away"), "double_chance": ("1X", "X2", "12"),
           "over_under_2.5": ("over", "under"), "both_teams_score": ("yes", "no")}
TARGET_PICKS = ROOT / "docs/kanit/target_picks"
OUTPUT = ROOT / "docs/kanit/football_list_extension/result.json"


def unlisted(policy):
    """(sport, league, market) of every served pair without a rule."""
    listed = {(rule["sport"], rule["league"], rule["market"]) for rule in policy["rules"]}
    return [(sport, league, market)
            for sport, leagues in (("basketball", BASKETBALL), ("football", FOOTBALL))
            for league in leagues for market in MARKETS[sport] if (sport, league, market) not in listed]


def collect(sport, league, cache):
    rows = []
    source = football_rows if sport == "football" else basketball_rows
    for event, season, date, prediction, home, away in source(league, cache):
        if season > confirm_season(league):
            continue
        for market, (pick, probability) in candidates(sport, prediction).items():
            rows.append(dict(sport=sport, league=league, season=season, date=date, event_id=event, market=market,
                             pick=pick, probability=probability, hit=hit(market, pick, home, away),
                             home_or_draw=home >= away, home_score=home, away_score=away))
    columns = ["sport", "league", "season", "date", "event_id", "market", "pick", "probability", "hit",
               "home_or_draw", "home_score", "away_score"]
    frame = pd.DataFrame(rows, columns=columns)
    frame.to_csv(cache / f"{league}.csv", index=False)
    print(league, frame.drop_duplicates("event_id").groupby("season").size().to_dict(), flush=True)


def read(cache, league):
    return pd.read_csv(cache / f"{league}.csv", dtype={"season": str, "event_id": str, "pick": str})


def paired_gain(picks, market, choice):
    """Model hit minus fixed-choice hit on the same picks, with match dates resampled."""
    fixed = np.array([hit(market, choice, row.home_score, row.away_score) for row in picks.itertuples()])
    frame = pd.DataFrame(dict(date=picks.date.to_numpy(), gain=picks.hit.to_numpy().astype(float) - fixed))
    days = frame.groupby("date").gain.agg(["sum", "size"]).to_numpy()
    rng = np.random.default_rng(SEED)
    means = []
    for _ in range(RESAMPLES):
        total, count = days[rng.integers(len(days), size=len(days))].sum(axis=0)
        means.append(total / count)
    return dict(fixed_hit_rate=float(fixed.mean()), gain=float(frame.gain.mean()),
                ci95=[float(value) for value in np.percentile(means, [2.5, 97.5])])


def judge(frame, market, last):
    """The three conditions of the protocol for one pair's picks of at least the minimum."""
    picks = selected(frame[frame.season <= last], MINIMUM)
    rows = dict(all_completed=summary(picks), select=summary(picks[picks.season < last]),
                confirm=summary(picks[picks.season == last]))
    against = {choice: paired_gain(picks, market, choice) for choice in CHOICES[market]} if len(picks) else {}
    checks = dict(
        all_completed=rows["all_completed"]["n"] >= MIN_SELECT and rows["all_completed"]["ci95"][0] >= TARGET,
        confirm=rows["confirm"]["n"] >= MIN_CONFIRM and rows["confirm"]["hit_rate"] >= TARGET,
        beats_every_fixed_choice=bool(against) and all(row["ci95"][0] > 0 for row in against.values()))
    return dict(**rows, picks=picks.pick.value_counts().to_dict(), against_fixed=against, checks=checks,
                passed=all(checks.values()))


def by_season(frame, market):
    """Added after the results were seen; it decides nothing. Passed pairs, season by season."""
    rows = []
    for season, picks in selected(frame, MINIMUM).groupby("season"):
        rows.append(dict(season=season, **summary(picks),
                         against_fixed={choice: paired_gain(picks, market, choice) for choice in CHOICES[market]}))
    return rows


def compare_listed(policy, cache):
    """Counts of the listed football rules now, against the stored ones."""
    evidence = json.loads((TARGET_PICKS / "evidence.json").read_text(encoding="utf-8"))
    floor = json.loads((TARGET_PICKS / "floor.json").read_text(encoding="utf-8"))["minimums"][f"{MINIMUM:.2f}"]
    stored = {(pair["league"], pair["market"]): pair for pair in evidence["pairs"]}
    rules = [rule for rule in policy["rules"] if rule["sport"] == "football"]
    order = {(rule["league"], rule["market"]): rule["confirm"]["ci95"][0] for rule in rules}
    rows, listed = [], {"select": [], "confirm": []}
    for rule in rules:
        league, market, last = rule["league"], rule["market"], confirm_season(rule["league"])
        frame = read(cache, league)
        frame = frame[frame.market == market]
        parts = dict(select=frame[frame.season < last], confirm=frame[frame.season == last])
        row = dict(league=league, market=market, threshold=rule["threshold"])
        for name, part in parts.items():
            old = stored[league, market][name]
            new = summary(selected(part, rule["threshold"]))
            row[name] = dict(stored=[old["n"], old["hits"]], now=[new["n"], new["hits"]])
            listed[name].append(selected(part, max(MINIMUM, rule["threshold"])))
        rows.append(row)
    # floor.json counts one pick per game, so compare by league in that form.
    leagues = []
    for name, parts in listed.items():
        chosen = one_per_game(pd.concat(parts), order)
        for league, part in chosen.groupby("league"):
            old, new = floor[name]["by_league"][league], summary(part)
            leagues.append(dict(season_group=name, league=league, stored=[old["n"], old["hits"]],
                                now=[new["n"], new["hits"]]))
    return dict(rules=rows, listed_picks_at_minimum=leagues)


def main(cache):
    policy = load_policy(TARGET_PICKS / "policy.json")
    pairs = unlisted(policy)
    live = live_rows()
    live = live[live.gate]
    frames, results = {}, []
    for sport, league, market in pairs:
        if league not in frames:
            frames[league] = read(cache, league)
        frame = frames[league]
        ledger = live[(live.league == league) & (live.market == market) & live.model.isin(models(league))]
        results.append(dict(sport=sport, league=league, market=market,
                            **judge(frame[frame.market == market], market, confirm_season(league)),
                            live=summary(selected(ledger, MINIMUM))))
        if results[-1]["passed"]:
            last = frame[(frame.market == market) & (frame.season <= confirm_season(league))]
            results[-1]["post_hoc_by_season"] = by_season(last, market)
    result = dict(spec="football-list-extension-v1", protocol="docs/football-list-extension.md",
                  code_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  minimum_probability=MINIMUM, seed=SEED, resamples=RESAMPLES, pairs_tested=len(results),
                  pairs=results, listed_comparison=compare_listed(policy, cache))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    for row in results:
        print(row["sport"], row["league"], row["market"], row["passed"], row["checks"],
              *[(row[name]["n"], row[name]["hits"]) for name in ("all_completed", "confirm", "live")])
    print(json.dumps(result["listed_comparison"]))


def register(registered):
    """Add the pairs that passed as a new group; the existing registration stays as it is."""
    policy = load_policy(TARGET_PICKS / "policy.json")
    file = "../football_list_extension/result.json"
    if any(group["evidence"]["file"] == file for group in policy.get("groups", [])):
        raise ValueError("The policy already has this group")
    result = json.loads((TARGET_PICKS / file).read_text(encoding="utf-8"))
    rules = []
    for pair in result["pairs"]:
        if pair["passed"]:
            confirmed = dict(season=confirm_season(pair["league"]), **pair["confirm"])
            rules.append(dict(sport=pair["sport"], league=pair["league"], market=pair["market"],
                              threshold=result["minimum_probability"], models=models(pair["league"]),
                              select=pair["select"], confirm=confirmed, history=confirmed))
    policy.setdefault("groups", []).append(dict(
        registered_at_utc=pd.Timestamp(registered).tz_convert("UTC").isoformat(),
        minimum_probability=result["minimum_probability"], stop_rule=policy["stop_rule"],
        evidence=dict(file=file, canonical_sha256=hashlib.sha256(canonical(result)).hexdigest()), rules=rules))
    save("policy.json", policy)
    load_policy(TARGET_PICKS / "policy.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("collect", "test", "register"))
    parser.add_argument("--league", choices=(*BASKETBALL, *FOOTBALL), help="One league to collect")
    parser.add_argument("--cache", type=Path, help="Folder outside the repository; not used by register")
    parser.add_argument("--registered", help="Start of the new group (UTC), later than the merge")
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
        main(options.cache)
    else:
        if not options.league:
            parser.error("collect needs --league")
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            collect("football" if options.league in FOOTBALL else "basketball", options.league, options.cache)
