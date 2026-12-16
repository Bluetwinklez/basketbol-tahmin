"""Compare a fixed, pooled 1X2 classifier with daily goal-model probabilities."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import load

LEAGUES = ("EN1", "EN2", "TR1")
DEV = ("2023-24", "2024-25")
TEST = ("2025-26", "2026-27")
FIT_BEFORE = "2025-07-01"
CLASSES = ("home", "draw", "away")
BLEND = .5
CONFIG = dict(max_iter=100, max_leaf_nodes=7, min_samples_leaf=40, l2_regularization=10,
              learning_rate=.05, random_state=20261213, early_stopping=False)


def form(results):
    """Last-five results, shrunk by two neutral draws for a thin history."""
    n = len(results)
    return ((sum(p for p, _ in results) + 2) / (n + 2),
            sum(gd for _, gd in results) / (n + 2))


def feature_rows(frame, leagues=LEAGUES):
    """Generate every eligible archive final, with the entire match day withheld."""
    rows = []
    for league in leagues:
        local = frame[(frame.league == league) & (frame.status == "final")]
        earlier = defaultdict(lambda: deque(maxlen=5))
        ordered = local.sort_values(["date", "event_id"])
        start = ordered.loc[ordered.season.isin((*DEV, *TEST)), "date"].min()
        if not isinstance(start, str):
            continue
        for game in ordered[ordered.date < start].itertuples():
            remember(earlier, game)
        for day, games in ordered[ordered.date >= start].groupby("date"):
            target = games[games.season.isin((*DEV, *TEST))]
            if not target.empty:
                ref = fit(local, league, day)
                for g in target.itertuples():
                    result = ref.predict(g.home, g.away)
                    p = [result["probabilities"][k] for k in CLASSES]
                    features = [result["expected_home_goals"], result["expected_away_goals"],
                                *p, *form(earlier[g.home]), *form(earlier[g.away]),
                                *[float(league == code) for code in LEAGUES]]
                    rows.append(dict(league=league, season=g.season, event_id=g.event_id,
                                     day=day, x=features, p=p, y=outcome(g.home_goals, g.away_goals)))
            for g in games.itertuples():
                remember(earlier, g)
    return rows


def remember(earlier, game):
    goal_diff = game.home_goals - game.away_goals
    earlier[game.home].append((3 if goal_diff > 0 else int(goal_diff == 0), goal_diff))
    earlier[game.away].append((3 if goal_diff < 0 else int(goal_diff == 0), -goal_diff))


def outcome(home, away):
    return 0 if home > away else 1 if home == away else 2


def split(rows):
    if any((r["season"] in DEV) != (r["day"] < FIT_BEFORE) for r in rows):
        raise ValueError("Season/date disagrees with the fixed training split")
    if len({r["event_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate football fixture")
    return ([r for r in rows if r["season"] in DEV],
            [r for r in rows if r["season"] in TEST])


def fit_direct(dev):
    if not dev or any(r["season"] not in DEV or r["day"] >= FIT_BEFORE for r in dev):
        raise ValueError("Only fixed earlier seasons can train the classifier")
    y = [r["y"] for r in dev]
    if set(y) != {0, 1, 2}:
        raise ValueError("Development must contain each 1X2 result")
    learner = HistGradientBoostingClassifier(**CONFIG)
    learner.fit([r["x"] for r in dev], y)
    if not np.array_equal(learner.classes_, [0, 1, 2]):
        raise ValueError("Wrong 1X2 class order")
    return learner


def with_candidate(rows, learner):
    if not rows:
        raise ValueError("Empty target cohort")
    direct = learner.predict_proba([r["x"] for r in rows])
    base = np.asarray([r["p"] for r in rows])
    blend = ((1. - BLEND) * base + BLEND * direct).tolist()
    return [dict(r, candidate=p) for r, p in zip(rows, blend, strict=True)]


def summarize(rows):
    y = [r["y"] for r in rows]
    output = {key: metrics(y, [r[key] for r in rows]) for key in ("p", "candidate")}
    competing = [dict(r, variant=v, p=r[k]) for k, v in (("p", "reference"), ("candidate", "blend")) for r in rows]
    return dict(reference=output["p"], candidate=output["candidate"],
                first_day=min(r["day"] for r in rows), last_day=max(r["day"] for r in rows),
                changed=int(sum(np.argmax(r["p"]) != np.argmax(r["candidate"]) for r in rows)),
                difference=paired(competing, "reference", "blend", replicates=2000))


def study(frame):
    dev, test = split(feature_rows(frame))
    scored = with_candidate(test, fit_direct(dev))
    return dict(
        evidence_kind="exploratory_chronological_archive", production_changed=False,
        development_games=len(dev), last_development=max(r["day"] for r in dev),
        development_dates=list(DEV), test_seasons=list(TEST), training_cutoff=FIT_BEFORE,
        classifier=CONFIG, mix=BLEND, pooled=summarize(scored),
        season={s: summarize([r for r in scored if r["season"] == s]) for s in TEST},
        league={league: summarize([r for r in scored if r["league"] == league]) for league in LEAGUES},
        season_league={f"{s}:{g}": summarize([r for r in scored if (r["season"], r["league"]) == (s, g)])
                       for s in TEST for g in LEAGUES},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = study(load())
    inputs = list(Path("data/football").glob("*.json.gz"))
    inputs += list(Path("data/football/licensed_overlays").glob("*.json.gz"))
    inputs += [Path("data/football/fixture_reviews.json")]
    report["input_sha256"] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inputs)
                              if p.name.split("_")[0] in LEAGUES or p.name == "fixture_reviews.json"}
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
