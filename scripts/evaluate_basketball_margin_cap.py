"""Measure a fixed blowout cap in the margin-weighted Elo update; research only."""
import argparse
import hashlib
from itertools import groupby
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.elo import expected, update
from bbtahmin.experiment_metrics import paired
from bbtahmin.ozellik import build_features
from bbtahmin.shadow_models import FORFEIT_GAMES
from scripts.evaluate_improvement_basketball import load

# Predeclared single candidate; do not tune this cap on target outcomes.
CAP = 25
LEAGUES = ("NBA", "E", "TR_BSL", "KBL")
SEASONS = ("2024-25", "2025-26", "2026-27")
ARMS = ("uncapped", "cap25")


def trajectory(games, margin_cap=None):
    if games.lig.nunique() != 1 or games.mac_id.duplicated().any():
        raise ValueError("Replay requires a single league and distinct fixtures")
    if margin_cap is not None and (type(margin_cap) is not int or margin_cap <= 0):
        raise ValueError("A margin cap must be a positive integer")
    ordered = games.sort_values(["tarih_utc", "mac_id"]).assign(day=lambda g: g.tarih_utc.dt.floor("D"))
    ratings, seasons, predictions = {}, {}, {}
    for _, games_on_day in groupby(ordered.itertuples(index=False), key=lambda row: row.day):
        prepare = []
        for row in games_on_day:
            for team in (row.ev, row.dep):
                if team not in ratings:
                    ratings[team] = 1500.
                elif seasons[team] != row.sezon:
                    ratings[team] = 1500 + .75 * (ratings[team] - 1500)
                seasons[team] = row.sezon
            advantage = 0 if not pd.isna(row.tarafsiz_saha) and row.tarafsiz_saha else 50
            predictions[row.mac_id] = expected(ratings[row.ev], ratings[row.dep], advantage)
            prepare.append((row, advantage))
        for row, advantage in prepare:
            if pd.isna(row.ev_skor) or pd.isna(row.dep_skor):
                continue
            if row.ev_skor == row.dep_skor:
                raise ValueError("Tied score cannot update a basketball rating")
            margin = abs(row.ev_skor - row.dep_skor)
            if margin_cap is not None:
                margin = min(margin, margin_cap)
            home, away = (margin, 0) if row.ev_skor > row.dep_skor else (0, margin)
            ratings[row.ev], ratings[row.dep] = update(
                ratings[row.ev], ratings[row.dep], home, away, 20, advantage, True
            )
    return predictions


def compare(games, league):
    old, new = trajectory(games), trajectory(games, CAP)
    legacy = build_features(games).set_index("mac_id").elo_p
    if not np.array_equal(legacy.to_numpy(), np.asarray([old[key] for key in legacy.index])):
        raise ValueError("Uncapped replay diverged from the repository reference")
    rows = {season: [] for season in SEASONS}
    for game in games.sort_values(["tarih_utc", "mac_id"]).itertuples():
        if game.sezon not in rows:
            continue
        common = dict(event_id=f"{league}:{game.mac_id}", day=game.tarih_utc.strftime("%Y-%m-%d"),
                      y=int(game.ev_skor > game.dep_skor))
        for arm, pred in zip(ARMS, (old, new), strict=True):
            p = float(pred[game.mac_id])
            rows[game.sezon].append(dict(common, variant=arm, p=[1-p, p]))
    return rows


def summarize(rows):
    result = {}
    for arm in ARMS:
        arm_rows = [r for r in rows if r["variant"] == arm]
        p, y = np.asarray([r["p"][1] for r in arm_rows]), np.asarray([r["y"] for r in arm_rows])
        correct = np.count_nonzero((p > .5) == y)
        result[arm] = dict(
            games=len(y), correct=int(correct), accuracy=float(correct / len(y)),
            brier=float(np.mean((p - y)**2)),
            log_loss=float(-np.log(np.clip(np.where(y == 1, p, 1-p), 1e-15, 1)).mean()),
        )
    delta = paired(rows, *ARMS, replicates=2000)["changes"]
    delta["brier"]["delta"] /= 2
    delta["brier"]["day_block_95_interval"] = [bound / 2 for bound in delta["brier"]["day_block_95_interval"]]
    result["paired_day_bootstrap"] = delta
    return result


def evaluate():
    counts, leagues, hashes = {}, {}, {}
    pooled = {season: [] for season in SEASONS}
    for league in LEAGUES:
        games, input_hashes = load(league)
        # The runtime loader merges the EuroLeague overlay even if filtering to NBA.
        overlay = Path("data/recent/E.parquet")
        if league == "NBA" and overlay.exists():
            input_hashes[str(overlay)] = hashlib.sha256(overlay.read_bytes()).hexdigest()
        hashes.update(input_hashes)
        excluded = games.loc[games.mac_id.isin(FORFEIT_GAMES), "mac_id"].tolist()
        games = games.loc[~games.mac_id.isin(excluded)].reset_index(drop=True)
        if games[["ev_skor", "dep_skor"]].isna().any().any():
            raise ValueError("Final-only archive required")
        blocks = compare(games, league)
        leagues[league] = {}
        counts[league] = {"known_forfeits": excluded}
        for season, rows in blocks.items():
            if not rows:
                leagues[league][season] = None
                continue
            part = games.loc[games.sezon.eq(season)]
            counts[league][season] = dict(capped_updates=int((abs(part.ev_skor-part.dep_skor) > CAP).sum()),
                                         first_day=min(r["day"] for r in rows), last_day=max(r["day"] for r in rows))
            leagues[league][season] = summarize(rows)
            pooled[season].extend(rows)
    if any(hashlib.sha256(Path(p).read_bytes()).hexdigest() != h for p, h in hashes.items()):
        raise ValueError("Archive changed during evaluation")
    return dict(
        evidence_kind="exploratory_retrospective", cap_points=CAP, input_sha256=hashes,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        leagues=leagues, cohorts=counts, pooled={s: summarize(rows) for s, rows in pooled.items()},
        note="Brier uses the binary one-probability convention. Only the score margin in Elo updating "
             "changes. No match-day outcomes enter match-day picks. Incomplete current archives do not "
             "measure live performance; Elo-only comparison is not a comparison of production score models."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(), indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
