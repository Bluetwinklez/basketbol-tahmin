"""Evaluate the target pick rules described in docs/target-picks.md.

Steps, in order: collect one league at a time, select thresholds on earlier seasons,
then confirm once on the last completed season and report the live ledger separately.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.target_picks import MARKETS, TOLERANCE, Z95, candidates, hit, wilson  # noqa: E402

BASKETBALL = ("E", "KBL", "JP_B1", "JP_B2", "PBA_GOV", "ABA", "ECW", "FEC", "UKR", "TR_BSL", "ARG_LNB", "NBA")
FOOTBALL = ("EN1", "EN2", "ES1", "IT1", "DE1", "FR1", "NL1", "PT1", "TR1", "BR1")
# No 2026-27 model when the rules were chosen. They were added later by the "japan" step.
NO_CURRENT_MODEL = ("JP_B1", "JP_B2")
CONFIRM_SEASON = {"BR1": "2025"}
GRID = [round(.5 + step / 100, 2) for step in range(41)]
MIN_SELECT, MIN_CONFIRM, TARGET = 100, 20, .70
OUTPUT = ROOT / "docs/kanit/target_picks"


def confirm_season(league):
    return CONFIRM_SEASON.get(league, "2025-26")


def basketball_rows(league, cache):
    """(event, season, date, p_home, home score, away score) from the league's own walk-forward."""
    if league in ("E", "NBA"):
        from bbtahmin import backtest
        from bbtahmin.tahmin import en_iyi_model
        folder = cache / f"backtest_{league}"
        backtest.run([league], str(folder), first_test=2016 if league == "NBA" else 2009)
        out = pd.read_csv(folder / "tahminler.csv")
        chosen = {season: en_iyi_model(league, sezon=season) for season in out.sezon.unique()}
        print("Model by season", chosen)
        out = out[out.model == out.sezon.map(chosen)]
        games = pd.read_parquet("data/maclar.parquet")
        games = games[(games.lig == league) & ~games.tarafsiz_saha.fillna(False).astype(bool)]
    elif league in ("ABA", "UKR", "TR_BSL", "ARG_LNB"):
        from bbtahmin import regional_model
        out, _, skipped = regional_model.walk_forward(league)
        print("Skipped seasons", skipped)
        out, games = out[out.variant == "selected_policy"], regional_model.load(league)
    elif league in ("ECW", "FEC"):
        from bbtahmin import competition_model
        out, games = competition_model.walk_forward(league), competition_model.load(league)
    else:
        from bbtahmin import asia_model
        out, _, skipped = asia_model.walk_forward(league)
        print("Skipped seasons", skipped)
        games = asia_model.load(league)
        out = out[out.variant == "selected_policy"] if len(out) else out
    if out.empty:
        return
    games = games.set_index("mac_id")
    for row in out[out.mac_id.isin(games.index)].itertuples():
        game = games.loc[row.mac_id]
        yield (row.mac_id, row.sezon, str(game.tarih_utc)[:10], {"ev_kazanir": row.p},
               int(game.ev_skor), int(game.dep_skor))


def football_rows(league, cache):
    from bbtahmin.football.challenger import fit
    from bbtahmin.football.data import load
    frame = load()
    frame = frame[(frame.league == league) & (frame.status == "final")]
    for (season, month), games in frame.groupby(["season", frame.date.str[:7]]):
        if season > confirm_season(league):
            continue
        try:
            model = fit(frame, league, month + "-01")
        except ValueError as exc:
            print(f"Skipped {season} {month}: {exc}")
            continue
        for game in games.to_dict("records"):
            prediction = model.predict(game["home"], game["away"])
            if not prediction["issues"]:
                yield (game["event_id"], season, game["date"], prediction,
                       int(game["home_goals"]), int(game["away_goals"]))


def collect(league, cache):
    sport = "football" if league in FOOTBALL else "basketball"
    rows = []
    for event, season, date, prediction, home, away in (
            football_rows if sport == "football" else basketball_rows)(league, cache):
        if season > confirm_season(league):
            continue
        for market, (pick, probability) in candidates(sport, prediction).items():
            rows.append(dict(sport=sport, league=league, season=season, date=date, event_id=event,
                             market=market, pick=pick, probability=probability,
                             hit=hit(market, pick, home, away), home_or_draw=home >= away))
    columns = ("sport", "league", "season", "date", "event_id", "market", "pick", "probability",
               "hit", "home_or_draw")
    frame = pd.DataFrame(rows, columns=columns)
    frame.to_csv(cache / f"{league}.csv", index=False)
    print(league, frame.drop_duplicates("event_id").groupby("season").size().to_dict())


def read_league(cache, league):
    return pd.read_csv(cache / f"{league}.csv", dtype={"season": str, "event_id": str})


def read(cache):
    return {league: read_league(cache, league)
            for league in (*BASKETBALL, *FOOTBALL)}


def summary(frame, market=None):
    n = len(frame)
    result = dict(n=n, hits=int(frame.hit.sum()), hit_rate=float(frame.hit.mean()) if n else None,
                  ci95=wilson(float(frame.hit.mean()), n) if n else None,
                  mean_probability=float(frame.probability.mean()) if n else None)
    if market == "double_chance":
        difference = frame.hit.astype(float) - frame.home_or_draw.astype(float)
        result["home_or_draw_rate"] = float(frame.home_or_draw.mean()) if n else None
        result["lower_bound_of_gain"] = (float(difference.mean() - Z95 * difference.std(ddof=1) / np.sqrt(n))
                                         if n > 1 else None)
    return result


def selected(frame, threshold):
    return frame[frame.probability >= threshold - TOLERANCE]


def qualifies(result, market):
    return (result["n"] >= MIN_SELECT and result["ci95"][0] >= TARGET
            and (market != "double_chance" or result["lower_bound_of_gain"] > 0))


def choose(frame, market):
    """Lowest grid threshold that meets the rule on SELECT games, else None."""
    for threshold in GRID:
        result = summary(selected(frame, threshold), market)
        if result["n"] < MIN_SELECT:
            break
        if qualifies(result, market):
            return threshold, result
    return None, None


def best_failed(frame, market):
    """The highest SELECT lower bound with enough picks, to show how far a failed pair was."""
    rows = [dict(threshold=t, **summary(selected(frame, t), market)) for t in GRID]
    rows = [row for row in rows if row["n"] >= MIN_SELECT]
    return max(rows, key=lambda row: row["ci95"][0]) if rows else None


def select(cache):
    pairs, history = [], {}
    for league, frame in read(cache).items():
        # The last completed season is counted here but its hits are not read.
        games = frame.drop_duplicates("event_id").groupby("season").size()
        history[league] = {season: int(n) for season, n in games.items()}
        frame = frame[frame.season < confirm_season(league)]
        sport = "football" if league in FOOTBALL else "basketball"
        for market in MARKETS[sport]:
            part = frame[frame.market == market]
            threshold, result = choose(part, market)
            pairs.append(dict(sport=sport, league=league, market=market, threshold=threshold, select=result,
                              select_all_games=summary(part, market),
                              best_below_rule=None if threshold else best_failed(part, market)))
    save("selection.json", dict(spec="target-picks-selection-v1", games_by_season=history, pairs=pairs))
    for pair in pairs:
        shown = pair["select"] or pair["best_below_rule"]
        print(pair["league"], pair["market"], pair["threshold"], shown and (
            shown["n"], round(shown["hit_rate"], 3), [round(v, 3) for v in shown["ci95"]]))


def one_per_game(picks, order):
    """Keep one market per game, the pair with the highest value in order."""
    if picks.empty:
        return picks
    rank = [order[pair] for pair in zip(picks.league, picks.market)]
    picks = picks.assign(rank=rank).sort_values(["rank", "market"], ascending=False)
    return picks.drop_duplicates(["league", "event_id"])


def pooled(picks, order):
    chosen = one_per_game(picks, order)
    return dict(**summary(chosen),
                by_sport={sport: summary(part) for sport, part in chosen.groupby("sport")},
                by_league={league: summary(part) for league, part in chosen.groupby("league")},
                without_one_per_game=summary(picks))


def live_rows():
    """Every scored ledger game as pick rows. Retrospective: these results were already public."""
    from bbtahmin.live_scorecard import _basketball_games, _football_games
    from scripts.live_scorecard import load_inputs
    basketball, checks, football, report, evidence, _ = load_inputs(ROOT)
    games = [("basketball", game) for game in _basketball_games(basketball, checks)[0]]
    games += [("football", game) for game in _football_games(football, report, evidence)[0]]
    rows = []
    for sport, game in games:
        home, away = game.final_score
        for market, (pick, probability) in candidates(sport, game.prediction).items():
            rows.append(dict(sport=sport, league=game.league, event_id=game.event_id, market=market, pick=pick,
                             probability=probability, hit=hit(market, pick, home, away), home_or_draw=home >= away,
                             gate=sport == "football" or bool(game.prediction.get("selection_eligible")),
                             model=game.prediction["model"].split("/")[0]))
    return pd.DataFrame(rows)


def models(league):
    from bbtahmin import asia_model, competition_model, regional_model
    from bbtahmin.tahmin import MODELLER
    if league in FOOTBALL:
        return ["football-opponent-v1"]
    if league in ("E", "NBA"):
        return list(MODELLER)
    return [next(module.SPEC for module in (asia_model, competition_model, regional_model) if league in module.CODES)]


def against_no_draw(frames):
    """Added after the results were seen; it reports and never changes a rule.

    Double chance picks against always taking "12" (no draw) on the same games.
    """
    from bbtahmin.football.data import load
    archive = load()
    archive = archive[(archive.status == "final") & archive.league.isin(FOOTBALL)]
    decided = dict(zip(archive.event_id, archive.home_goals != archive.away_goals))
    picks = pd.concat([frames[league][frames[league].market == "double_chance"] for league in FOOTBALL])
    picks = picks.assign(no_draw=picks.event_id.map(decided).astype(bool),
                         confirm=picks.season == picks.league.map(confirm_season))

    def row(part):
        gain = part.hit.astype(float) - part.no_draw.astype(float)
        error = Z95 * gain.std(ddof=1) / np.sqrt(len(part))
        return dict(n=len(part), hit_rate=float(part.hit.mean()), no_draw_rate=float(part.no_draw.mean()),
                    gain=float(gain.mean()), gain_ci95=[float(gain.mean() - error), float(gain.mean() + error)])
    return {name: dict(total=row(part), leagues={league: row(rows) for league, rows in part.groupby("league")})
            for name, part in (("select", picks[~picks.confirm]), ("confirm", picks[picks.confirm]))}


def by_probability(picks):
    """Added after the results were seen. Hit rate of the headline picks by model probability."""
    edges = [.5, .6, .7, .8, .9, 1.01]
    bands = [(low, high, picks[(picks.probability >= low) & (picks.probability < high)])
             for low, high in zip(edges, edges[1:])]
    return [dict(lower=low, upper=min(high, 1.), **summary(part)) for low, high, part in bands]


def confirm(cache, registered):
    selection = json.loads((OUTPUT / "selection.json").read_text(encoding="utf-8"))
    frames, live = read(cache), live_rows()
    pairs, seen, seen_live = [], [], []
    for pair in selection["pairs"]:
        if pair["threshold"] is None:
            continue
        league, market = pair["league"], pair["market"]
        season = frames[league][frames[league].season == confirm_season(league)]
        picks = selected(season[season.market == market], pair["threshold"])
        result = summary(picks, market)
        days = (pd.to_datetime(season.date.max()) - pd.to_datetime(season.date.min())).days + 1
        games = season.event_id.nunique()
        result.update(season=confirm_season(league), games=games, coverage=len(picks) / games,
                      picks_per_week=len(picks) / (days / 7), picks=picks.pick.value_counts().to_dict())
        if result["n"] < MIN_CONFIRM:
            status = "unconfirmed"
        elif result["hit_rate"] < TARGET:
            status = "failed"
        elif market == "double_chance" and result["hit_rate"] < result["home_or_draw_rate"]:
            status = "failed"
        else:
            status = "passed"
        ledger = live[(live.league == league) & (live.market == market) & live.model.isin(models(league))]
        ledger = selected(ledger, pair["threshold"])
        pairs.append(dict(pair, confirm=result, status=status, models=models(league),
                          production_model_covers_2026_27=league not in NO_CURRENT_MODEL,
                          live=dict(gated=summary(ledger[ledger.gate], market), all=summary(ledger, market))))
        seen.append(picks)
        seen_live.append(ledger)

    def pool(chosen, frames, order):
        parts = [frame for pair, frame in zip(pairs, frames) if chosen(pair)]
        ranks = {(pair["league"], pair["market"]): order(pair) for pair in pairs}
        return pooled(pd.concat(parts), ranks) if parts else None

    def select_bound(pair):
        return pair["select"]["ci95"][0]

    def confirm_bound(pair):
        return pair["confirm"]["ci95"][0] if pair["confirm"]["n"] else 0.

    def current(pair):
        return pair["production_model_covers_2026_27"]

    def published(pair):
        return current(pair) and pair["status"] == "passed"

    gated = [frame[frame.gate] for frame in seen_live]
    evidence = dict(
        spec="target-picks-evidence-v1", protocol="docs/target-picks.md",
        games_by_season=selection["games_by_season"], pairs=pairs,
        not_selected=[pair for pair in selection["pairs"] if pair["threshold"] is None],
        pooled_confirm=dict(
            headline=pool(current, seen, select_bound),
            headline_with_japan=pool(lambda pair: True, seen, select_bound),
            after_dropping_failures_not_clean=pool(published, seen, confirm_bound)),
        pooled_live=dict(all_selected_rules=pool(current, gated, select_bound),
                         published_rules=pool(published, gated, confirm_bound),
                         published_rules_without_data_gate=pool(published, seen_live, confirm_bound)),
    )
    headline = pd.concat([picks for pair, picks in zip(pairs, seen) if current(pair)])
    headline = one_per_game(headline, {(pair["league"], pair["market"]): select_bound(pair) for pair in pairs})
    evidence["post_hoc_headline_by_probability"] = {
        sport: by_probability(part) for sport, part in headline.groupby("sport")}
    evidence["post_hoc_double_chance_against_no_draw"] = against_no_draw(frames)
    save("evidence.json", evidence)
    from bbtahmin.prospective import canonical
    import hashlib
    evidence = json.loads((OUTPUT / "evidence.json").read_text(encoding="utf-8"))
    keep = ("n", "hits", "hit_rate", "ci95", "mean_probability")
    save("policy.json", dict(
        spec="target-picks-policy-v1", registered_at_utc=registered, target_hit_rate=TARGET,
        evidence=dict(file="evidence.json", canonical_sha256=hashlib.sha256(canonical(evidence)).hexdigest()),
        rules=[dict({key: pair[key] for key in ("sport", "league", "market", "threshold", "models")},
                    select={key: pair["select"][key] for key in keep},
                    confirm={key: pair["confirm"][key] for key in ("season", *keep)})
               for pair in evidence["pairs"] if published(pair)]))
    for pair in evidence["pairs"]:
        print(pair["league"], pair["market"], pair["threshold"], pair["status"],
              *[(row["n"], row["hit_rate"] and round(row["hit_rate"], 3), row["mean_probability"] and round(row["mean_probability"], 3))
                for row in (pair["select"], pair["confirm"], pair["live"]["gated"], pair["live"]["all"])])
    for group in ("pooled_confirm", "pooled_live"):
        for name, row in evidence[group].items():
            print(group, name, row and {key: row[key] for key in ("n", "hits", "hit_rate", "ci95")})


def floor(cache, registered, minimum):
    """Require a minimum probability for every published pick.

    Added after the first results were seen. The rules, their order and the evidence stay as
    they are; the seasons before the last completed one are the check that did not suggest it.
    """
    from bbtahmin.target_picks import load_policy
    policy = load_policy(OUTPUT / "policy.json")
    frames, live = read(cache), live_rows()
    live = live[live.gate]
    order = {(rule["league"], rule["market"]): rule["confirm"]["ci95"][0] for rule in policy["rules"]}

    def picks(limit):
        parts = dict(select=[], confirm=[], live=[])
        for rule in policy["rules"]:
            league, threshold = rule["league"], max(limit, rule["threshold"])
            frame = frames[league][frames[league].market == rule["market"]]
            last = confirm_season(league)
            parts["select"].append(selected(frame[frame.season < last], threshold))
            parts["confirm"].append(selected(frame[frame.season == last], threshold))
            ledger = live[(live.league == league) & (live.market == rule["market"]) & live.model.isin(rule["models"])]
            parts["live"].append(selected(ledger, threshold))
        return {name: one_per_game(pd.concat(rows), order) for name, rows in parts.items()}

    def report(part):
        return dict(**summary(part), by_sport={sport: summary(rows) for sport, rows in part.groupby("sport")},
                    by_league={league: summary(rows) for league, rows in part.groupby("league")})
    limits = {f"{limit:.2f}": {name: report(part) for name, part in picks(limit).items()}
              for limit in (.50, .70, .75, .80)}
    save("floor.json", dict(spec="target-picks-floor-v1", chosen=minimum, minimums=limits))
    listed = picks(minimum)["confirm"]
    for rule in policy["rules"]:
        rule["history"] = dict(season=confirm_season(rule["league"]), **summary(
            listed[(listed.league == rule["league"]) & (listed.market == rule["market"])]))
    keep = ("n", "hits", "hit_rate", "ci95", "mean_probability")
    policy.update(registered_at_utc=registered, minimum_probability=minimum,
                  record={name: {key: limits[f"{minimum:.2f}"][name][key] for key in keep}
                          for name in ("select", "confirm", "live")})
    save("policy.json", policy)
    for limit, row in limits.items():
        print(limit, {name: (part["n"], round(part["hit_rate"], 3)) for name, part in row.items()})


def extend(cache):
    """Add basketball leagues whose picks of at least the minimum probability pass on their own.

    The criterion is in docs/target-picks.md under "Added leagues". It was fixed after the first
    results were seen and uses live results, so only games from registration on are clean evidence.
    """
    from bbtahmin.prospective import canonical
    from bbtahmin.target_picks import load_policy
    policy, live = load_policy(OUTPUT / "policy.json"), live_rows()
    if "extension" in policy:
        raise ValueError("The policy is already extended")
    minimum, listed = policy["minimum_probability"], {rule["league"] for rule in policy["rules"]}
    live, leagues, keep = live[live.gate], [], ("n", "hits", "hit_rate", "ci95", "mean_probability")
    parts = dict(select=[], confirm=[], live=[])
    for league in BASKETBALL:
        if league in listed or league in NO_CURRENT_MODEL:
            continue
        frame, last = read_league(cache, league), confirm_season(league)
        frame = selected(frame[frame.market == "winner"], minimum)
        ledger = selected(live[(live.league == league) & (live.market == "winner") & live.model.isin(models(league))],
                          minimum)
        rows = dict(select=frame[frame.season < last], confirm=frame[frame.season == last], live=ledger)
        together = summary(pd.concat([frame, ledger]))
        row = {name: summary(part) for name, part in rows.items()}
        passed = (together["n"] >= MIN_SELECT and together["ci95"][0] >= TARGET
                  and row["confirm"]["n"] >= MIN_CONFIRM and row["confirm"]["hit_rate"] >= TARGET
                  and (row["live"]["n"] < MIN_CONFIRM or row["live"]["hit_rate"] >= TARGET))
        leagues.append(dict(league=league, passed=passed, together=together, **row))
        print(league, passed, {k: (v["n"], v["hits"]) for k, v in dict(row, together=together).items()})
        if passed:
            confirmed = dict(season=last, **row["confirm"])
            policy["rules"].append(dict(sport="basketball", league=league, market="winner", threshold=minimum,
                                        models=models(league), basis="extension", select=row["select"],
                                        confirm=confirmed, history=confirmed))
            for name, part in rows.items():
                parts[name].append(part)
    # The added leagues had no rule, so none of their games is in the earlier record.
    add_to_record(policy, parts)
    extension = dict(spec="target-picks-extension-v1", minimum_probability=minimum, leagues=leagues)
    policy["extension"] = dict(file="extension.json", canonical_sha256=hashlib.sha256(canonical(extension)).hexdigest())
    save("extension.json", extension)
    save("policy.json", policy)


def add_to_record(policy, parts):
    """Add the picks of newly listed leagues to the record shown with the list."""
    for name, frames in parts.items():
        old, new = policy["record"][name], summary(pd.concat(frames))
        n, hits = old["n"] + new["n"], old["hits"] + new["hits"]
        mean = (old["n"] * old["mean_probability"] + new["n"] * new["mean_probability"]) / n
        policy["record"][name] = dict(n=n, hits=hits, hit_rate=hits / n, ci95=wilson(hits / n, n),
                                      mean_probability=mean)


def japan(cache):
    """Add the Japanese leagues that passed docs/japan-transfer.md on the reorganised 2026-27 season.

    Earlier seasons come from the cached rows, which that study reproduces. Nothing is tuned.
    """
    from bbtahmin.prospective import canonical
    from bbtahmin.target_picks import load_policy
    policy = load_policy(OUTPUT / "policy.json")
    if "japan" in policy:
        raise ValueError("The policy already has the Japanese leagues")
    transfer = "../japan_transfer/result.json"
    result = json.loads((OUTPUT / transfer).read_text(encoding="utf-8"))
    minimum, leagues, parts = policy["minimum_probability"], [], dict(select=[], confirm=[])
    for league in NO_CURRENT_MODEL:
        tested = result["leagues"][league]
        frame, last = read_league(cache, league), confirm_season(league)
        frame = selected(frame[(frame.market == "winner") & (frame.season <= last)], minimum)
        rows = dict(select=frame[frame.season < last], confirm=frame[frame.season == last])
        row = {name: summary(part) for name, part in rows.items()}
        for count in ("n", "hits"):
            if row["select"][count] + row["confirm"][count] + tested["season_picks"][count] != \
                    tested["all_seasons_picks"][count]:
                raise ValueError(f"{league}: the cached rows are not the ones the transfer run counted")
        passed = (tested["passed"] and row["confirm"]["n"] >= MIN_CONFIRM and row["confirm"]["hit_rate"] >= TARGET)
        leagues.append(dict(league=league, passed=passed, **row, transfer=tested["season_picks"]))
        print(league, passed, {name: (value["n"], value["hits"]) for name, value in row.items()})
        if passed:
            confirmed = dict(season=last, **row["confirm"])
            policy["rules"].append(dict(sport="basketball", league=league, market="winner", threshold=minimum,
                                        models=models(league), basis="japan-transfer", select=row["select"],
                                        confirm=confirmed, history=confirmed))
            for name, part in rows.items():
                parts[name].append(part)
    add_to_record(policy, parts)
    added = dict(spec="target-picks-japan-v1", minimum_probability=minimum, leagues=leagues,
                 transfer=dict(file=transfer, canonical_sha256=hashlib.sha256(canonical(result)).hexdigest()))
    policy["japan"] = dict(file="japan.json", canonical_sha256=hashlib.sha256(canonical(added)).hexdigest())
    save("japan.json", added)
    save("policy.json", policy)


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("collect", "select", "confirm", "floor", "extend", "japan"))
    parser.add_argument("--league", choices=(*BASKETBALL, *FOOTBALL), nargs="+", default=[*BASKETBALL, *FOOTBALL])
    parser.add_argument("--cache", type=Path, required=True, help="Folder outside the repository")
    parser.add_argument("--registered", help="Policy start (UTC), later than the merge")
    parser.add_argument("--minimum", type=float, choices=(.70, .75, .80), default=.75,
                        help="Lowest model probability of any published pick")
    options = parser.parse_args()
    options.cache.mkdir(parents=True, exist_ok=True)
    if options.step == "collect":
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            for code in options.league:
                collect(code, options.cache)
    elif options.step == "select":
        select(options.cache)
    elif options.step == "extend":
        extend(options.cache)
    elif options.step == "japan":
        japan(options.cache)
    else:
        if not options.registered or pd.Timestamp(options.registered) <= pd.Timestamp.now(tz="UTC"):
            parser.error("--registered must be a future UTC time")
        if options.step == "confirm":
            confirm(options.cache, options.registered)
        else:
            floor(options.cache, options.registered, options.minimum)
