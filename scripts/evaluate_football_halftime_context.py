"""Research-only prior half-time pace/strength; no target half-time is used."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.data import event_id, load, write_json
from bbtahmin.football_rating_stack import Stack, with_log_odds
from scripts.evaluate_improvement_football import season_predictions

SOURCE = "d2e7f3a19cc33c927bc094a6206e6251475cfa20"
SEASONS = ("2022-23", "2023-24", "2024-25", "2025-26")
LEAGUES = ("EN1", "EN2")
HASHES = {
    "EN1_2022-23.json": "8d09f0f9846981626cdfec48903e1f21e7c79aabe6f92535c9e092e8e79b808b",
    "EN1_2023-24.json": "03e13eafbf78dfe00d7e89dd3bf6643986eb6e8fd86c7664aeb8c5bc0bed88d0",
    "EN1_2024-25.json": "c3d18f552d83382cd4b6b21127adbbfe38e7f8618ddc979fb5404f2df07d0a75",
    "EN1_2025-26.json": "d6070bdf731546ccf97767f062e8af4bd26dd309dee69f6092025bf9c78f43c1",
    "EN2_2022-23.json": "baa3c014bd0789b086a0bdfe69e3f20bf7d9ce57adbb32336f1a8eb6a63231d8",
    "EN2_2023-24.json": "630878e082701dc51e36dc48dfe07250c09bdd0a319bef299a278e9d651c55f6",
    "EN2_2024-25.json": "65b13a9e769ac2ed78a3c3f628cb5d76e196d514d4eeb7e0f743a8dd332d8e4f",
    "EN2_2025-26.json": "492a2fad47b787d694a33f06c6a9828fcb91f6351e2466385550c9a2d98a44ae",
}
CONTROL = ["log_home", "log_away", "ft_net_home", "ft_net_away", "ft_total_home", "ft_total_away"]
EXTRA = ["ht_net_home", "ht_net_away", "ht_total_home", "ht_total_away", "ht_draw_home", "ht_draw_away"]


def score_pair(value):
    if not isinstance(value, list) or len(value) != 2 or any(
        type(n) is not int or not 0 <= n <= 30 for n in value
    ):
        raise ValueError("Invalid score")
    return tuple(value)


def source_rows(payload, league, season):
    result = {}
    for row in payload["matches"]:
        scores = row["score"]
        ft = score_pair(scores["ft"] if isinstance(scores, dict) else scores)
        ht = score_pair(scores["ht"]) if isinstance(scores, dict) and "ht" in scores else None
        if ht is not None and any(h > f for h, f in zip(ht, ft)):
            raise ValueError("Half-time exceeds full-time")
        eid = event_id(league, season, row["date"], row["team1"], row["team2"])
        if eid in result:
            raise ValueError("Duplicate source fixture")
        result[eid] = (ft, ht)
    return result


def join_sources(frame, directory):
    halves, audit = {}, {}
    for league in LEAGUES:
        for season in SEASONS:
            name = f"{league}_{season}.json"
            raw = (directory / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != HASHES[name]:
                raise ValueError("Input hash mismatch: " + name)
            records = source_rows(json.loads(raw), league, season)
            target = frame[(frame.league == league) & (frame.season == season) & (frame.status == "final")]
            if set(target.event_id) != set(records) or target.event_id.duplicated().any():
                raise ValueError("Archive/source cohort mismatch: " + name)
            for r in target.itertuples():
                ft, ht = records[r.event_id]
                if ft != (r.home_goals, r.away_goals):
                    raise ValueError("Full-time mismatch: " + r.event_id)
                halves[r.event_id] = ht
            audit[name] = {"exact": len(records), "halftime": sum(ht is not None for _, ht in records.values())}
    return halves, audit


def features(frame, halves):
    rows = []
    for league, games in frame.groupby("league"):
        previous = defaultdict(lambda: deque(maxlen=5))
        for _, group in games.sort_values(["date", "event_id"]).groupby("date"):
            today = list(group.itertuples())
            for g in today:
                r = {"event_id": g.event_id, "eligible": True}
                for side, team in (("home", g.home), ("away", g.away)):
                    values = list(previous[team])
                    ht = [v[1] for v in values if v[1] is not None]
                    r["eligible"] &= len(values) >= 3 and len(ht) >= 3
                    for name, points in (("ft", [v[0] for v in values]), ("ht", ht)):
                        r[f"{name}_net_{side}"] = float(np.mean([a-b for a,b in points])) if points else 0.
                        r[f"{name}_total_{side}"] = float(np.mean([a+b for a,b in points])) if points else 0.
                    r[f"ht_draw_{side}"] = float(np.mean([a == b for a,b in ht])) if ht else 0.
                rows.append(r)
            # All fixtures on a date receive features before any of their outcomes are read.
            for g in today:
                h = halves[g.event_id]
                ft = (g.home_goals, g.away_goals)
                previous[g.home].append((ft, h))
                previous[g.away].append((ft[::-1], h[::-1] if h is not None else None))
    return pd.DataFrame(rows)


def evaluate(frame, source_dir):
    halves, audit = join_sources(frame, source_dir)
    history = frame[frame.event_id.isin(halves)]
    context = features(history, halves)
    rows = []
    for league in LEAGUES:
        for season in SEASONS[1:]:
            prediction, skipped = season_predictions(frame, league, season, variants=("baseline",))
            if skipped or len(prediction) != len(history[(history.league == league) & (history.season == season)]):
                raise ValueError("Baseline did not retain all fixtures")
            rows.extend(prediction)
    data = with_log_odds(pd.DataFrame(rows).rename(columns={"p": "base"}).merge(context, validate="one_to_one"))
    train = data[(data.season == SEASONS[1]) & data.eligible]
    test = data[data.season.isin(SEASONS[2:])].copy()
    if not len(train) or len(test) != 1874:
        raise ValueError("Fixed train/test gate failed")
    eligible = test.eligible.to_numpy(bool)
    control = Stack(train, CONTROL, 25.)
    candidate = Stack(train, CONTROL + EXTRA, 25.)
    test["raw"] = test.base
    for model, name in ((control, "control"), (candidate, "halftime")):
        p = np.array(test.base.tolist())
        p[eligible] = model.predict(test.loc[eligible])
        test[name] = p.tolist()
    def summarize(part):
        variants = ("raw", "control", "halftime")
        result = {name: metrics(part.y, part[name].tolist()) for name in variants}
        compare = [
            {"event_id": r.event_id, "day": r.day, "y": r.y, "variant": name, "p": getattr(r, name)}
            for r in part.itertuples() for name in variants
        ]
        result["control_vs_halftime"] = paired(compare, "control", "halftime")
        result["eligible"] = int(part.eligible.sum())
        return result
    return {
        "spec": "football_prior_halftime_v1", "source_commit": SOURCE, "audit": audit,
        "train_games_eligible": len(train), "train_games_total": int((data.season == SEASONS[1]).sum()),
        "all": summarize(test), "by_league": {str(k): summarize(g) for k,g in test.groupby("league")},
        "by_season": {str(k): summarize(g) for k,g in test.groupby("season")},
        "row_sha256": hashlib.sha256(test[["event_id","day","y","eligible","raw","control","halftime"]].to_json(
            orient="records", double_precision=15).encode()).hexdigest(),
        "production_changed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(Path("data").resolve()):
        raise ValueError("Research output cannot overwrite production data")
    write_json(args.output, evaluate(load(), args.source_dir))


if __name__ == "__main__":
    main()
