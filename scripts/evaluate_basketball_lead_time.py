"""What does freezing basketball forecasts about six days early cost?

Research only. Collect one league at a time into a cache folder, then report once.
Protocol: docs/basketball-lead-time.md.
"""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.ozellik import FEATURES, build_features, select_columns  # noqa: E402
from scripts.evaluate_basketball_rating_stack import LOCAL_TIME, confident, interval, measures  # noqa: E402
from scripts.evaluate_football_rating_stack import committed  # noqa: E402

LEAGUES = ("NBA", "E", "ABA", "TR_BSL", "UKR", "ARG_LNB", "KBL")
SEASONS = ("2024-25", "2025-26")
# Newest result day an arm may use, in UTC days before the game.
FRESH, STALE = 1, 6
# Inputs that need only dates and venues of earlier games, not their scores.
SCHEDULE = ["rest_diff", "back_to_back_diff", "load7_diff", "road_streak_diff", "games_diff", "europe_load_diff"]
# All that build_features reads.
INPUTS = ["mac_id", "lig", "sezon", "tarih_utc", "ev", "dep", "ev_skor", "dep_skor", "tarafsiz_saha"]
OUTPUT = ROOT / "docs/kanit/basketball_lead_time/evidence.json"


def as_known(games, season, lead, every=1, **settings):
    """Production features of each game of the season from results up to lead UTC days earlier.

    With every above 1, only each such match date is replayed.
    """
    games = games[INPUTS]
    day = games.tarih_utc.dt.floor("D")
    parts = []
    for today in sorted(day[games.sezon == season].unique())[::every]:
        past = games[day <= today - pd.Timedelta(days=lead)]
        queries = games[(day == today) & (games.sezon == season)].assign(ev_skor=np.nan, dep_skor=np.nan)
        built = build_features(pd.concat([past, queries], ignore_index=True), **settings)
        parts.append(built.set_index("mac_id").loc[queries.mac_id])
    return pd.concat(parts)


def swap(games, x, season, known):
    """The fitting rows of x stay as they are. Only the season being predicted gets the other features."""
    result, test = x.copy(), (games.sezon == season).to_numpy()
    result.loc[test, known.columns] = known.loc[games.mac_id[test]].to_numpy()
    return result


def core_probabilities(games, x, season):
    """The E and NBA fold of backtest.run, limited to the model that production selects."""
    from bbtahmin.model import fit_predict, regression
    from bbtahmin.tahmin import en_iyi_model
    previous = max(s for s in games.sezon.unique() if s < season)
    train, val, test = ((games.sezon < previous).to_numpy(), (games.sezon == previous).to_numpy(),
                        (games.sezon == season).to_numpy())
    margin = (games.ev_skor - games.dep_skor).to_numpy(float)
    columns = select_columns(x, margin, train, val, FEATURES)
    chosen = en_iyi_model(games.lig.iloc[0], sezon=season)
    parts = []
    for name in ("logistic", "mov_elo", "skor") if chosen == "topluluk" else (chosen,):
        if name == "mov_elo":
            parts.append(x.loc[test, "elo_p"].to_numpy())
        elif name == "skor":
            predicted, fitted = regression(x, margin, train, val, test, columns)
            parts.append(norm.cdf(predicted / max(fitted["residual_sigma"], 1e-6)))
        else:
            parts.append(fit_predict(name, x, (margin > 0).astype(int), train, val, test, columns)[0])
    return np.mean(parts, axis=0), chosen


def regional_probabilities(games, x, season):
    from bbtahmin.asia_model import fit_fold
    probabilities, _, _, info = fit_fold(games, x, season)
    return probabilities[info["selected"]], info["selected"]


def archive(league):
    """Results in the order the production walk-forward uses."""
    if league in ("E", "NBA"):
        games = pd.read_parquet("data/maclar.parquet")
        games = games[(games.lig == league) & (games.ev_skor > 0) & (games.dep_skor > 0)]
        return games.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    from bbtahmin import asia_model, regional_model
    return (regional_model if league in regional_model.CODES else asia_model).load(league)


def settings_for(league, season):
    if league not in ("E", "NBA"):
        return {}
    from bbtahmin.tahmin import parametreler
    mov, alpha = parametreler(league, sezon=season)
    if mov["sezon"] != season:
        raise ValueError(f"No walk-forward parameters for {league} {season}")
    return dict(k=mov["k"], advantage=mov["home_advantage"], shrink=mov["shrink"], alpha=alpha, mov=True)


def dropped(games, season):
    """Results of either team that STALE may not see and FRESH may, per game of the season."""
    day = games.tarih_utc.dt.floor("D")
    dates = pd.concat([pd.Series(day.dt.tz_localize(None).to_numpy(), index=games[side]) for side in ("ev", "dep")])
    dates = {team: np.sort(group.to_numpy()) for team, group in dates.groupby(level=0)}
    counts = []
    for row, today in zip(games.itertuples(), day.dt.tz_localize(None)):
        if row.sezon == season:
            gaps = [(np.datetime64(today) - dates[team]) / np.timedelta64(1, "D") for team in (row.ev, row.dep)]
            counts.append([int(((gap >= FRESH) & (gap < STALE)).sum()) for gap in gaps])
    return np.array(counts)


def collect(league, cache):
    """Forecasts of both arms. Prints reproduction checks only, never a score."""
    everything, parts, checks = archive(league), [], {}
    fold = core_probabilities if league in ("E", "NBA") else regional_probabilities
    reference = pd.read_csv(cache / "reference" / f"{league}.csv", dtype=dict(season=str, event_id=str))
    reference = reference[reference.market == "winner"].set_index("event_id")
    reference = reference.probability.where(reference["pick"] == "home", 1 - reference.probability)
    for season in SEASONS:
        games = everything[everything.sezon <= season].reset_index(drop=True)
        settings = settings_for(league, season)
        x, test = build_features(games, **settings), (games.sezon == season).to_numpy()
        fresh, stale = x[test].set_index("mac_id"), as_known(games, season, STALE, **settings)
        # One NBA replay takes hours, so its FRESH check covers every 20th date.
        replay = as_known(games, season, FRESH, every=20 if league == "NBA" else 1, **settings)
        arms = dict(fresh=x, stale=swap(games, x, season, stale),
                    stale_known_schedule=swap(games, x, season, stale.assign(**fresh[SCHEDULE])))
        predicted, models = {}, set()
        for name, features in arms.items():
            predicted[name], model = fold(games, features, season)
            models.add(model)
        if len(models) != 1:
            raise ValueError("The arms use different models")
        rows, lost = games[test], dropped(games, season)
        neutral = rows.tarafsiz_saha.eq(True).fillna(False).astype(bool) if league in ("E", "NBA") else False
        part = pd.DataFrame(dict(
            league=league, season=season, event_id=rows.mac_id,
            day=rows.tarih_utc.dt.tz_convert(LOCAL_TIME.get(league, "UTC")).dt.strftime("%Y-%m-%d"),
            y=(rows.ev_skor > rows.dep_skor).astype(int), dropped_home=lost[:, 0], dropped_away=lost[:, 1],
            **predicted))[~np.asarray(neutral) if league in ("E", "NBA") else slice(None)]
        old = reference.reindex(part.event_id).to_numpy()
        checks[season] = dict(
            games=len(part), neutral_left_out=int(test.sum()) - len(part), model=models.pop(),
            missing_from_walk_forward=int(np.isnan(old).sum()),
            largest_gap_to_walk_forward=float(np.nanmax(np.abs(old - part.fresh))),
            games_in_feature_replay=len(replay),
            largest_feature_gap_to_replay=float(np.abs(fresh.loc[replay.index] - replay).to_numpy().max()))
        parts.append(part)
        print(league, season, checks[season], flush=True)
    pd.concat(parts).to_csv(cache / f"{league}.csv", index=False)
    (cache / f"{league}.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")


def compare(rows, stale="stale"):
    """FRESH against STALE on identical games. Brier is the sum over both classes."""
    arms = dict(fresh=rows.fresh.to_numpy(), stale=rows[stale].to_numpy())
    scores = {name: measures(rows.y, p) for name, p in arms.items()}
    return dict(games=len(rows), dates=int(rows.day.nunique()),
                changed_picks=int(((arms["fresh"] >= .5) != (arms["stale"] >= .5)).sum()),
                mean_absolute_change=float(np.abs(arms["fresh"] - arms["stale"]).mean()),
                arms={name: dict(correct=int(s[:, 0].sum()), log_loss=float(s[:, 1].mean()),
                                 brier=float(s[:, 2].mean()), picks_at_least_75=confident(arms[name], s[:, 0]))
                      for name, s in scores.items()},
                fresh_minus_stale=interval(scores["fresh"] - scores["stale"], rows.day))


def decide(pooled):
    better = pooled["fresh_minus_stale"]["log_loss"]["ci95"][1] < 0
    kept = pooled["arms"]["fresh"]["correct"] >= pooled["arms"]["stale"]["correct"]
    return dict(log_loss_interval_below_zero=better, no_loss_in_correct_picks=kept, passed=better and kept)


def evaluate(rows):
    """All leagues and both seasons pooled decide. Everything else is descriptive."""
    pooled, lost = compare(rows), rows[["dropped_home", "dropped_away"]]
    return dict(pooled=pooled, decision=decide(pooled),
                descriptive_only=dict(
                    without_nba=compare(rows[rows.league != "NBA"]),
                    seasons={season: compare(part) for season, part in rows.groupby("season")},
                    leagues={league: dict(
                        compare(part), results_dropped_per_team=float(lost.loc[part.index].to_numpy().mean()),
                        share_with_a_dropped_result=float((lost.loc[part.index].sum(axis=1) > 0).mean()))
                        for league, part in rows.groupby("league", sort=False)},
                    against_stale_with_known_schedule=compare(rows, "stale_known_schedule")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("collect", "report"))
    parser.add_argument("league", nargs="?", choices=LEAGUES)
    parser.add_argument("--cache", type=Path, required=True,
                        help="Work folder; its reference folder holds evaluate_target_picks.py collect output")
    options = parser.parse_args()
    if not committed(Path(__file__).resolve()):
        parser.error("Commit this script first")
    if options.step == "collect":
        if options.league is None:
            parser.error("Name one league")
        collect(options.league, options.cache)
        return
    files = [options.cache / f"{league}.csv" for league in LEAGUES]
    rows = pd.concat([pd.read_csv(path, dtype=dict(event_id=str)) for path in files], ignore_index=True)
    checks = {league: json.loads((options.cache / f"{league}.json").read_text(encoding="utf-8"))
              for league in LEAGUES}
    result = dict(spec="basketball-lead-time-v1", protocol="docs/basketball-lead-time.md", reproduction=checks,
                  forecasts_sha256={path.stem: sha256(path.read_bytes()).hexdigest() for path in files},
                  **evaluate(rows))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
