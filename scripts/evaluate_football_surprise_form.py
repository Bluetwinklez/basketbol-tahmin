"""Compare recent opponent-adjusted points surprises with the fixed 1X2 reference."""
import argparse
from collections import defaultdict, deque
from functools import lru_cache
import hashlib
from itertools import groupby
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import softmax

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import ROOT, load

LEAGUES = ("EN1", "EN2")
SEASONS = ("2023-24", "2024-25", "2025-26", "2026-27")
ARMS = ("opponent", "surprise_form")
CLASSES = ("home", "draw", "away")
WINDOW, MIN_GAMES, SHRINK, MAX_AGE = 8, 4, 8, 90
RIDGE, BOUND = .05, .50


def expected_points(p):
    return 3*p[0]+p[1], 3*p[2]+p[1]


def form_value(history, day):
    eligible = [residual for earlier, residual in history if 0 < (day-earlier) <= MAX_AGE]
    if len(eligible) < MIN_GAMES:
        return None
    return sum(eligible)/(len(eligible)+SHRINK)


def outcome(home_goals, away_goals):
    return 0 if home_goals > away_goals else 2 if home_goals < away_goals else 1


def replay(frame, league):
    finals = frame[(frame.league == league) & (frame.status == "final") & frame.season.isin(SEASONS)]
    if finals.event_id.duplicated().any():
        raise ValueError("Duplicate fixture in football archive")
    finals = finals.sort_values(["date", "event_id"])
    states = defaultdict(lambda: deque(maxlen=WINDOW))

    @lru_cache(maxsize=1)
    def model(stamp):
        candidate = fit(frame, league, stamp, "opponent")
        if candidate.history.date.max() >= stamp:
            raise ValueError("Same-day or future goals in reference training")
        return candidate

    rows = []
    for stamp, batch in groupby(finals.itertuples(), key=lambda g: g.date):
        day = int(np.datetime64(stamp, "D").astype(int))
        updates = []
        for g in batch:
            hp, ap = (states[(g.season, team)] for team in (g.home, g.away))
            h, a = form_value(hp, day), form_value(ap, day)
            info = model(stamp).predict(g.home, g.away)
            if info["training_cutoff_exclusive"] != stamp:
                raise ValueError("Unexpected base model cutoff")
            p = [info["probabilities"][k] for k in CLASSES]
            y = outcome(g.home_goals, g.away_goals)
            eh, ea = expected_points(p)
            ah, aa = ((3, 0), (1, 1), (0, 3))[y]
            updates.append((hp, ap, ah-eh, aa-ea))
            rows.append(dict(event_id=f"{league}/{g.event_id}", day=stamp, season=g.season,
                             y=y, p=p, x=None if h is None or a is None else h-a))
        for hp, ap, rh, ra in updates:
            hp.append((day, rh))
            ap.append((day, ra))
    return rows


def design(x):
    # Directional form comparison; separate coefficient for the effect on draws.
    return np.array([[x, 0.], [0., abs(x)], [-x, 0.]])


def learn(rows, target):
    j = SEASONS.index(target)
    if j < 2:
        raise ValueError("Two prior seasons required")
    prior = SEASONS[j-2:j]
    before = [r for r in rows if r["season"] in prior and r["x"] is not None]
    after = [r for r in rows if r["season"] == target]
    counts = {s: sum(r["season"] == s for r in before) for s in prior}
    if not after or min(counts.values()) < 100 or max(r["day"] for r in before) >= min(r["day"] for r in after):
        raise ValueError("Incomplete or overlapping training period")
    if {r["event_id"] for r in before} & {r["event_id"] for r in after}:
        raise ValueError("Training and target fixture overlap")
    x = np.array([design(r["x"]) for r in before])
    offset = np.log([r["p"] for r in before])
    y = np.array([r["y"] for r in before])
    index = np.arange(len(y))
    onehot = np.eye(3)[y]

    def objective(beta):
        p = softmax(offset+x@beta, axis=1)
        return (-np.log(p[index, y]).mean() + RIDGE*(beta @ beta)/2,
                np.einsum("ni,nij->j", p-onehot, x)/len(y)+RIDGE*beta)

    result = minimize(objective, np.zeros(2), jac=True, bounds=[(-BOUND, BOUND)]*2, method="L-BFGS-B")
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError("Surprise form fit failed")
    return result.x, counts


def forecast(row, coefficient):
    if row["x"] is None or row["x"] == 0:
        return row["p"]
    return softmax(np.log(row["p"])+design(row["x"])@coefficient).tolist()


def summarize(rows):
    result = {}
    for arm in ARMS:
        items = [r for r in rows if r["variant"] == arm]
        data = metrics([r["y"] for r in items], [r["p"] for r in items])
        c = np.array(data["confusion_actual_by_predicted"])
        result[arm] = dict(**data["all"], correct=int(c.trace()), actual_draws=int(c[1].sum()),
                           picked_draws=int(c[:, 1].sum()), correct_draws=int(c[1, 1]),
                           form_available=sum(r["active"] for r in items))
    result["paired"] = paired(rows, *ARMS, replicates=2000)["changes"]
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate():
    paths = sorted(ROOT.rglob("*.json.gz")) + sorted(ROOT.glob("*.json"))
    hashes = {str(p): digest(p) for p in paths}
    frame = load()
    leagues = {}
    pool = {s: [] for s in SEASONS[2:]}
    for league in LEAGUES:
        rows = replay(frame, league)
        leagues[league] = {}
        for season in pool:
            coefficient, counts = learn(rows, season)
            arms = []
            for r in rows:
                if r["season"] != season:
                    continue
                same = {k: r[k] for k in ("event_id", "day", "y")}
                for variant, p in zip(ARMS, (r["p"], forecast(r, coefficient)), strict=True):
                    arms.append(dict(same, variant=variant, p=p, active=r["x"] is not None))
            leagues[league][season] = dict(coefficients=coefficient.tolist(), prior_eligible=counts, **summarize(arms))
            pool[season].extend(arms)
    if any(digest(Path(p)) != d for p, d in hashes.items()):
        raise ValueError("Archives changed during replay")
    return dict(evidence_kind="exploratory_retrospective", script_sha256=digest(Path(__file__)),
                input_manifest_sha256=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
                leagues=leagues, seasons={s: summarize(rows) for s, rows in pool.items()},
                limits="Same-day finals excluded, archive dates only, historical publication times unknown. "
                       "Same season/league form only, no odds, lineups, cup or international matches. "
                       "No production model or frozen forecasts changed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(), indent=2, allow_nan=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
