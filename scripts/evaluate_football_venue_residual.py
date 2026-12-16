"""Test team-specific home/away scoring shares; never change live forecasts."""
import argparse
from datetime import date, timedelta
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.special import expit, logit
from scipy.stats import skellam

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import load

LEAGUES = ("EN1", "EN2")
SEASONS = ("2025-26", "2026-27")
LABELS = ("home", "draw", "away")
ARMS = ("opponent", "venue_residual")
# Fixed before replay: 20 roughly three-goal matches at the maximum binomial curvature.
RIDGE = 15.0
MAX_SHIFT = 0.25


def cutoff_day(match_day):
    """Refresh weekly, with at least one date of separation from the target."""
    day = date.fromisoformat(match_day) - timedelta(days=1)
    return (day - timedelta(days=day.weekday())).isoformat()


def venue_effects(model):
    """Fit a regularized scoring-share offset for hosting and visiting separately.

    One penalized Newton step around the opponent model keeps this a small
    correction. Goal totals are conditioned on, not predicted by this layer.
    """
    h = model.history
    teams = {team: i for i, team in enumerate(model.strengths)}
    home = np.asarray([teams[t] for t in h.home])
    away = np.asarray([teams[t] + len(teams) for t in h.away])
    effects = np.asarray(list(model.strengths.values()))
    lh = np.clip(model.home_mean * effects[home, 0] * effects[away-len(teams), 1], .1, 6)
    la = np.clip(model.away_mean * effects[away-len(teams), 0] * effects[home, 1], .1, 6)
    p = lh / (lh + la)
    goals = h.home_goals.to_numpy() + h.away_goals.to_numpy()
    weights = h.weight.to_numpy()
    score = weights * (h.home_goals.to_numpy() - goals*p)
    curvature = weights * goals * p * (1-p)
    n = len(teams)
    grad = np.bincount(home, score, minlength=2*n) + np.bincount(away, score, minlength=2*n)
    hessian = np.diag(RIDGE + np.bincount(home, curvature, minlength=2*n)
                      + np.bincount(away, curvature, minlength=2*n))
    np.add.at(hessian, (home, away), curvature)
    np.add.at(hessian, (away, home), curvature)
    coef = np.linalg.solve(hessian, grad)
    # Hold fixed the candidate's league-wide venue intercept.
    coef[:n] -= coef[:n].mean()
    coef[n:] -= coef[n:].mean()
    return {t: (float(coef[i]), float(coef[n+i])) for t, i in teams.items()}


def adjusted_goals(home_goals, away_goals, shift):
    total = home_goals + away_goals
    home = total * expit(logit(home_goals / total) + np.clip(shift, -MAX_SHIFT, MAX_SHIFT))
    return home, total-home


def replay(frame, league):
    @lru_cache(maxsize=16)
    def model_at(cutoff):
        model = fit(frame, league, cutoff, "opponent")
        if model.history.date.max() >= cutoff:
            raise ValueError("Training history crossed the cutoff")
        return model, venue_effects(model)

    target = frame[(frame.league == league) & frame.season.isin(SEASONS) & (frame.status == "final")]
    if target.event_id.duplicated().any():
        raise ValueError("Duplicate evaluation fixture")
    rows = {season: [] for season in SEASONS}
    for g in target.sort_values(["date", "event_id"]).itertuples():
        cutoff = cutoff_day(g.date)
        model, offsets = model_at(cutoff)
        pred = model.predict(g.home, g.away)
        if not pred["training_cutoff_exclusive"] == cutoff < g.date:
            raise ValueError("Forecast did not use the assigned prior-date cutoff")
        old = [pred["probabilities"][key] for key in LABELS]
        shift = offsets.get(g.home, (0., 0.))[0] + offsets.get(g.away, (0., 0.))[1]
        lh, la = adjusted_goals(pred["expected_home_goals"], pred["expected_away_goals"], shift)
        new = [float(skellam.sf(0, lh, la)), float(skellam.pmf(0, lh, la)), float(skellam.cdf(-1, lh, la))]
        y = 0 if g.home_goals > g.away_goals else 2 if g.home_goals < g.away_goals else 1
        common = dict(event_id=f"{league}/{g.event_id}", day=g.date, cutoff=cutoff, y=y)
        rows[g.season].extend(dict(common, variant=name, p=p) for name, p in zip(ARMS, (old, new), strict=True))
    return rows


def summarize(rows):
    result = {}
    for arm in ARMS:
        sample = [r for r in rows if r["variant"] == arm]
        data = metrics([r["y"] for r in sample], [r["p"] for r in sample])
        confusion = np.asarray(data["confusion_actual_by_predicted"])
        result[arm] = dict(**data["all"], correct=int(confusion.trace()), draws=int(confusion[1, :].sum()),
                           draws_predicted=int(confusion[:, 1].sum()), draws_correct=int(confusion[1, 1]))
    result["paired"] = paired(rows, *ARMS, replicates=2000)["changes"]
    return result


def evaluate():
    root = Path("data/football")
    paths = sorted(root.rglob("*.json.gz")) + sorted(root.glob("*.json"))
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    before = {path: digest(path) for path in paths}
    frame = load()
    leagues = {league: replay(frame, league) for league in LEAGUES}
    if any(digest(path) != expected for path, expected in before.items()):
        raise ValueError("Football archives changed during replay")
    return dict(
        evidence_kind="exploratory_retrospective",
        script_sha256=digest(Path(__file__)),
        input_manifest_sha256=hashlib.sha256(
            json.dumps({str(path): h for path, h in before.items()}, sort_keys=True).encode()
        ).hexdigest(),
        seasons={
            season: {
                "per_league": {league: summarize(parts[season]) for league, parts in leagues.items()},
                "pooled": summarize([row for parts in leagues.values() for row in parts[season]]),
                "first_day": min(row["day"] for parts in leagues.values() for row in parts[season]),
                "last_day": max(row["day"] for parts in leagues.values() for row in parts[season]),
            } for season in SEASONS
        },
        note="Same archive matches, no skipped matches or target tuning. Historical publisher availability "
             "cannot be reconstructed. Not live accuracy; no production change.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(), indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
