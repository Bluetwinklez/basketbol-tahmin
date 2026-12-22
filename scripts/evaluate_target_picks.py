"""Evaluate the target pick rules described in docs/target-picks.md.

Steps, in order: collect one league at a time, select thresholds on earlier seasons,
then confirm once on the last completed season and report the live ledger separately.
"""
import argparse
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


def read(cache):
    return {league: pd.read_csv(cache / f"{league}.csv", dtype={"season": str, "event_id": str})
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


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("collect", "select"))
    parser.add_argument("--league", choices=(*BASKETBALL, *FOOTBALL), nargs="+", default=[*BASKETBALL, *FOOTBALL])
    parser.add_argument("--cache", type=Path, required=True, help="Folder outside the repository")
    options = parser.parse_args()
    options.cache.mkdir(parents=True, exist_ok=True)
    if options.step == "collect":
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            for code in options.league:
                collect(code, options.cache)
    else:
        select(options.cache)
