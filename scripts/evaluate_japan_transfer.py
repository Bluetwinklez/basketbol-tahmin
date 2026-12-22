"""Test the Japan model on the reorganised 2026-27 leagues, as fixed in docs/japan-transfer.md.

`check` compares the 2025-26 fold with cached target-pick rows. It computes nothing for 2026-27.
`run` scored 2026-27 once, while asia_model.py still refused those dates. The guard was replaced afterwards.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from bbtahmin import asia_model  # noqa: E402
from bbtahmin.evaluation import metrics, paired  # noqa: E402
from bbtahmin.ozellik import build_features  # noqa: E402
from bbtahmin.target_picks import TOLERANCE, wilson  # noqa: E402

LEAGUES = ("JP_B1", "JP_B2")
SEASON, PREVIOUS = "2026-27", "2025-26"
MINIMUM, TARGET, MIN_SEASON, MIN_ALL = .75, .70, 20, 100
REPLICATES, SEED = 10000, 20261222
# The archive snapshot fixed with the protocol.
SNAPSHOT = {"JP_B1": "76e546551e2a7e39dabf2169db449a9ae23962ca746afdf77c0896dd8a59e04d",
            "JP_B2": "efa2bc28fcc57d5244f5a70fd629d63624e6a1cefca8b541844da248d8fea8e2"}
# competition_code, source division, source event
IDENTITY = {"JP_B1": ("JP_PREMIER", 1, 2), "JP_B2": ("JP_ONE", 2, 7)}


def check_identity(archives):
    """Refuse 2026-27 rows that are not the reorganised league stored under their legacy code."""
    clubs = {}
    for league, games in archives.items():
        current = games[games.sezon == SEASON]
        found = set(current[["competition_code", "source_division", "source_event"]].itertuples(index=False, name=None))
        if found != {IDENTITY[league]}:
            raise ValueError(f"{league}: unexpected {SEASON} identity {found}")
        clubs[league] = set(current.ev) | set(current.dep)
    if len(clubs) == 2 and set.intersection(*clubs.values()):
        raise ValueError(f"A club plays in both {SEASON} leagues")


def season_probabilities(games, season):
    """The production selected policy for one season, in the order of games."""
    probabilities, _, _, info = asia_model.fit_fold(games, build_features(games), season)
    part = games[games.sezon == season]
    return pd.Series(probabilities[info["selected"]], index=part.mac_id.to_numpy()), info


def earlier_rows(league, games):
    out, folds, skipped = asia_model.walk_forward(league, games[games.sezon < SEASON].reset_index(drop=True))
    return out[out.variant == "selected_policy"], folds, skipped


def home_rate(games):
    """Home win rate of all games on earlier UTC days, for every game."""
    day = games.tarih_utc.dt.floor("D")
    daily = (games.ev_skor > games.dep_skor).groupby(day).agg(["sum", "count"]).sort_index()
    before = daily.cumsum() - daily
    return day.map(before["sum"] / before["count"].where(before["count"] > 0))


def season_frame(league, games):
    """One row per 2026-27 game: model and baseline probability, result and strata."""
    games = games.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    probability, info = season_probabilities(games, SEASON)
    previous = games[games.sezon == PREVIOUS]
    known = set(previous.ev) | set(previous.dep)
    games = games.assign(baseline=home_rate(games))
    part = games[games.sezon == SEASON]
    return pd.DataFrame(dict(
        mac_id=part.mac_id, day=part.tarih_utc.dt.strftime("%Y-%m-%d"), month=part.tarih_utc.dt.strftime("%Y-%m"),
        p=part.mac_id.map(probability), y=(part.ev_skor > part.dep_skor).astype(int), baseline=part.baseline,
        new_club=~(part.ev.isin(known) & part.dep.isin(known)))).reset_index(drop=True), info


def picks(frame):
    """Games whose favourite has at least the minimum probability; a tie favours the home side."""
    favourite = np.maximum(frame.p, 1 - frame.p)
    part = frame[favourite >= MINIMUM - TOLERANCE]
    hits = int(((part.p >= .5) == part.y).sum())
    n = len(part)
    return dict(n=n, hits=hits, hit_rate=hits / n if n else None, ci95=wilson(hits / n, n) if n else None)


def calibration(frame):
    """Home win probability against home wins in 10-point bins."""
    band = np.minimum((frame.p * 10 + TOLERANCE).astype(int), 9)
    return [dict(lower=int(i) / 10, upper=(int(i) + 1) / 10, n=len(part),
                 mean_probability=float(part.p.mean()), home_win_rate=float(part.y.mean()))
            for i, part in frame.groupby(band)]


def part_report(frame):
    return dict(**metrics(frame.y, frame.p), picks=picks(frame))


def judge(current, earlier):
    """The three pass conditions and the descriptive tables for one league.

    current is season_frame output; earlier holds p and y of the earlier walk-forward seasons.
    """
    season = picks(current)
    together = picks(pd.concat([earlier[["p", "y"]], current[["p", "y"]]], ignore_index=True))
    records = current[["mac_id", "y", "day", "p"]]
    compared = paired(records.assign(p=current.baseline), records, replicates=REPLICATES, seed=SEED)
    loss = compared["changes"]["log_loss"]
    conditions = dict(
        season_picks=season["n"] >= MIN_SEASON and season["hit_rate"] >= TARGET,
        all_seasons_picks=together["n"] >= MIN_ALL and together["ci95"][0] >= TARGET,
        log_loss_beats_home_rate=loss["day_block_95_interval"][1] < 0)
    return dict(
        passed=all(conditions.values()), conditions=conditions, season_picks=season, all_seasons_picks=together,
        all_games=metrics(current.y, current.p), home_rate_baseline=metrics(current.y, current.baseline),
        model_minus_home_rate=compared,
        calibration=calibration(current),
        by_new_club={name: part_report(part) for name, part in
                     (("with", current[current.new_club]), ("without", current[~current.new_club])) if len(part)},
        by_month={month: part_report(part) for month, part in current.groupby("month")})


def load(league):
    digest = hashlib.sha256(Path(f"data/asia/{league}.parquet").read_bytes()).hexdigest()
    if digest != SNAPSHOT[league]:
        raise ValueError(f"{league}: the archive is not the snapshot fixed in the protocol")
    return asia_model.load(league)


def check(cache):
    """Compare the 2025-26 fold with the cached rows; games after 2025-26 are dropped first."""
    for league in LEAGUES:
        games = asia_model.load(league)
        games = games[games.sezon <= PREVIOUS].reset_index(drop=True)
        probability, info = season_probabilities(games, PREVIOUS)
        cached = pd.read_csv(cache / f"{league}.csv", dtype={"season": str})
        cached = cached[cached.season == PREVIOUS].set_index("event_id")
        if not len(cached) or set(cached.index) != set(probability.index):
            raise SystemExit(f"{league}: the cached games differ")
        home = cached.probability.where(cached.pick == "home", 1 - cached.probability)
        difference = float((probability.loc[home.index] - home).abs().max())
        print(league, info["selected"], len(home), "games, largest difference", difference)
        if not difference <= 1e-9:
            raise SystemExit(f"{league}: the cached probabilities are not reproduced")


def run(output):
    if output.exists():
        raise SystemExit(f"{output} exists; the protocol allows one run")
    archives = {league: load(league) for league in LEAGUES}
    check_identity(archives)
    result = dict(spec="japan-transfer-v1", protocol="docs/japan-transfer.md", leagues={})
    for league, games in archives.items():
        current, info = season_frame(league, games)
        earlier, folds, skipped = earlier_rows(league, games)
        result["leagues"][league] = dict(
            dataset_sha256=SNAPSHOT[league], last_game_day=current.day.max(), fold=info,
            earlier_seasons=sorted(earlier.sezon.unique()), skipped=skipped, **judge(current, earlier))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    for league, row in result["leagues"].items():
        print(league, "passed" if row["passed"] else "failed", row["conditions"], row["season_picks"],
              row["all_seasons_picks"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("check", "run"))
    parser.add_argument("--cache", type=Path, help="Folder with the cached JP_B1.csv and JP_B2.csv (check)")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/kanit/japan_transfer/result.json")
    options = parser.parse_args()
    if options.step == "check" and not options.cache:
        parser.error("check needs --cache")
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        check(options.cache) if options.step == "check" else run(options.output)
