"""Exploratory 1X2 replay: is the draw frequency of past pairings informative?"""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import key, load

LEAGUES = ("EN1", "EN2", "TR1")
TARGET = ("2025-26", "2026-27")
CLASSES = ("home", "draw", "away")
LAST = 6
PRIOR = 12


def adjust(probs, observations, league_draws, league_matches):
    """Apply a shrinkage likelihood ratio to draw odds, not a pick quota."""
    if not observations:
        return list(probs)
    league = (league_draws + 1) / (league_matches + 3)
    estimate = (sum(observations) + PRIOR * league) / (len(observations) + PRIOR)
    odds_ratio = (estimate / (1 - estimate)) / (league / (1 - league))
    p = [probs[0], probs[1] * odds_ratio, probs[2]]
    return [value / sum(p) for value in p]


def pair(home, away):
    return tuple(sorted((key(home), key(away))))


def cohort(frame):
    result = []
    for league in LEAGUES:
        local = frame[(frame.league == league) & (frame.status == "final")]
        if local.empty or local.event_id.duplicated().any():
            raise ValueError(f"Empty archive or duplicate fixture: {league}")
        earlier = defaultdict(lambda: deque(maxlen=LAST))
        n, d = 0, 0
        for day, games in local.sort_values(["date", "event_id"]).groupby("date"):
            target = games[games.season.isin(TARGET)]
            if not target.empty:
                estimator = fit(local, league, day)
                for g in target.itertuples():
                    raw = estimator.predict(g.home, g.away)["probabilities"]
                    p = [raw[c] for c in CLASSES]
                    hist = earlier.get(pair(g.home, g.away), ())
                    result.append(dict(event_id=g.event_id, league=league, season=g.season,
                                       day=day, reference=p, h2h=adjust(p, hist, d, n),
                                       evidence=len(hist),
                                       y=0 if g.home_goals > g.away_goals
                                       else 1 if g.home_goals == g.away_goals else 2))
            for g in games.itertuples():
                draw = int(g.home_goals == g.away_goals)
                earlier[pair(g.home, g.away)].append(draw)
                n += 1
                d += draw
    return result


def summarize(rows):
    def pick(p):
        return max(range(3), key=p.__getitem__)

    y = [r["y"] for r in rows]
    compared = [dict(r, variant=k, p=r[k]) for r in rows for k in ("reference", "h2h")]
    result = {k: metrics(y, [r[k] for r in rows])["all"] for k in ("reference", "h2h")}
    return dict(**result, with_prior=sum(r["evidence"] > 0 for r in rows),
                draws_actual=y.count(1),
                draws_picked={k: sum(pick(r[k]) == 1 for r in rows) for k in result},
                draws_correct={k: sum(pick(r[k]) == r["y"] == 1 for r in rows) for k in result},
                difference=paired(compared, "reference", "h2h", replicates=2000))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    stage = cohort(load(include_licensed=False))
    groups = {f"{s}:{g}": summarize([r for r in stage if r["season"] == s and r["league"] == g])
              for s in TARGET for g in LEAGUES}
    files = [p for p in sorted(Path("data/football").glob("*.json.gz"))
             if p.name.split("_")[0] in LEAGUES]
    report = dict(kind="exploratory_archive_only", production_changed=False,
                  cap=LAST, prior=PRIOR, cutoff="strictly before fixture calendar day",
                  pooled=summarize(stage), season_league=groups,
                  input_hashes={p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
