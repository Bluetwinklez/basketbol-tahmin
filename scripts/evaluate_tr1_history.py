"""Paired offline test of the added TR1 2025-26 scores on 2026-27 forecasts (docs/tr1-history.md).

The scores are joined in memory only. The football archive is read, never written.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.football import data  # noqa: E402
from bbtahmin.football.challenger import fit  # noqa: E402
from bbtahmin.football.model import score  # noqa: E402
from bbtahmin.target_picks import TOLERANCE, candidates, hit, wilson  # noqa: E402
from scripts.evaluate_tr1_archive import completed  # noqa: E402

SCORES = ROOT / "docs/kanit/tr1_archive/scores.json"
OUTPUT = ROOT / "docs/kanit/tr1_history"
SEASON = "2026-27"
MINIMUM, RESAMPLES, SEED = .75, 10_000, 20261222
ARMS = ("stored", "added")


def arms():
    """Both histories, the added scores, and the scored 2026-27 games (the same in both)."""
    frame = data.load(ROOT / "data/football")
    frame = frame[frame.league == "TR1"].reset_index(drop=True)
    added = json.loads(SCORES.read_text(encoding="utf-8"))["rows"]
    targets = frame[(frame.season == SEASON) & (frame.status == "final")].sort_values(["date", "event_id"])
    if max(row["date"] for row in added) >= targets.date.min():
        raise ValueError("An added score is not earlier than every forecast game")
    return dict(stored=frame, added=completed(frame, added)), added, targets


def forecasts(frame, targets):
    """Monthly refits. A game with history issues is left out, as production refuses it."""
    out = {}
    for month, games in targets.groupby(targets.date.str[:7]):
        cutoff = month + "-01"
        try:
            model = fit(frame, "TR1", cutoff)
        except ValueError:
            continue
        latest = model.history.date.max()
        for game in games.to_dict("records"):
            if not latest < cutoff <= game["date"]:
                raise ValueError(f"History is not earlier than the game: {game['event_id']}")
            prediction = model.predict(game["home"], game["away"])
            if not prediction["issues"]:
                out[game["event_id"]] = prediction
    return out


def split(predictions, targets):
    """Event IDs by which arm can forecast them."""
    stored, added = (set(predictions[arm]) for arm in ARMS)
    return dict(both=stored & added, stored_only=stored - added, added_only=added - stored,
                neither=set(targets.event_id) - stored - added)


def interval(differences, dates, resamples=RESAMPLES, seed=SEED):
    """95% percentile interval of the mean per-game difference, resampling match dates."""
    days, group = np.unique(np.asarray(dates), return_inverse=True)
    totals = np.bincount(group, weights=np.asarray(differences, dtype=float))
    sizes = np.bincount(group)
    draws = np.random.default_rng(seed).integers(len(days), size=(resamples, len(days)))
    means = totals[draws].sum(axis=1) / sizes[draws].sum(axis=1)
    return [float(v) for v in np.quantile(means, [.025, .975])]


def game_row(game, prediction):
    home, away = int(game["home_goals"]), int(game["away_goals"])
    pick, probability = candidates("football", prediction)["double_chance"]
    return dict(event_id=game["event_id"], date=game["date"], home=game["home"], away=game["away"],
                score=[home, away], probabilities=prediction["probabilities"],
                log_loss=score(prediction, home, away)["log_loss"],
                hit_1x2=hit("1x2", candidates("football", prediction)["1x2"][0], home, away),
                pick=pick, probability=probability, hit=hit("double_chance", pick, home, away),
                no_draw=home != away)


def tally(hits):
    n, k = len(hits), int(sum(hits))
    return dict(n=n, hits=k, hit_rate=k / n if n else None, ci95=wilson(k / n, n) if n else None)


def summary(rows):
    listed = [row for row in rows if row["probability"] >= MINIMUM - TOLERANCE]
    return dict(games=len(rows),
                log_loss=float(np.mean([row["log_loss"] for row in rows])) if rows else None,
                one_x_two=tally([row["hit_1x2"] for row in rows]),
                double_chance=tally([row["hit"] for row in listed]),
                always_12_on_those_picks=tally([row["no_draw"] for row in listed]),
                always_12_all_games=tally([row["no_draw"] for row in rows]))


def verdict(ci95, stored, added):
    """The fixed bar: a clearly lower log loss and no lower double chance hit rate."""
    rates = [arm["double_chance"]["hit_rate"] for arm in (stored, added)]
    better = ci95[1] < 0
    kept = None not in rates and rates[1] >= rates[0]
    return dict(log_loss_clearly_lower=better, double_chance_not_lower=kept, passed=better and kept)


def count():
    frames, added, targets = arms()
    predictions = {arm: forecasts(frames[arm], targets) for arm in ARMS}
    groups = split(predictions, targets)
    dates = targets[targets.event_id.isin(groups["both"])].date
    save("counts.json", dict(
        spec="tr1-history-counts-v1", added_scores=len(added), scored_games=len(targets),
        first_game=targets.date.min(), last_game=targets.date.max(),
        games={name: len(ids) for name, ids in groups.items()}, paired_match_dates=int(dates.nunique())))


def evaluate():
    frames, added, targets = arms()
    predictions = {arm: forecasts(frames[arm], targets) for arm in ARMS}
    groups = split(predictions, targets)
    games = targets.to_dict("records")

    def rows(arm, ids):
        return [game_row(game, predictions[arm][game["event_id"]]) for game in games if game["event_id"] in ids]

    paired = {arm: rows(arm, groups["both"]) for arm in ARMS}
    differences = [b["log_loss"] - a["log_loss"] for a, b in zip(paired["stored"], paired["added"])]
    ci95 = interval(differences, [row["date"] for row in paired["stored"]])
    both = {arm: summary(paired[arm]) for arm in ARMS}
    result = dict(
        spec="tr1-history-result-v1", protocol="docs/tr1-history.md", minimum_probability=MINIMUM,
        resamples=RESAMPLES, seed=SEED, added_scores=len(added), scored_games=len(targets),
        games={name: len(ids) for name, ids in groups.items()}, paired=both,
        log_loss_difference=dict(mean=float(np.mean(differences)), ci95=ci95,
                                 note="added minus stored; below zero favours the added scores"),
        only_one_arm=dict(stored=summary(rows("stored", groups["stored_only"])),
                          added=summary(rows("added", groups["added_only"]))),
        bar=verdict(ci95, both["stored"], both["added"]))
    save("result.json", result)
    save("games.json", dict(spec="tr1-history-games-v1", paired=paired,
                            added_only=rows("added", groups["added_only"]),
                            stored_only=rows("stored", groups["stored_only"])))
    print(json.dumps(result, indent=1))


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("count", "evaluate"))
    step = parser.parse_args().step
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        count() if step == "count" else evaluate()
