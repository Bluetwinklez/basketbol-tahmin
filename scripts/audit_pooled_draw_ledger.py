"""Audit recorded football products on exactly the native scorecard cohort."""

from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

from bbtahmin.experiment_metrics import metrics
from bbtahmin.football.fixture_confirmation import (
    read_settlement_evidence,
    SETTLEMENT_FILE,
)
from bbtahmin.live_scorecard import _football_games

READ = lambda p: json.loads(p.read_text(encoding="utf8"))
LABELS = ("home", "draw", "away")


def outcome(h, a):
    return 0 if h > a else 2 if a > h else 1


def binary_report(rows, market):
    threshold_map = {
        "over25": lambda r: r["h"] + r["a"] > 2.5,
        "btts": lambda r: min(r["h"], r["a"]) > 0,
    }
    realized = threshold_map[market]
    cells, bins = np.zeros((2, 2), int), {}
    prior_wins = cold = 0
    err = 0.0
    for r in rows:
        y, p = int(realized(r)), r[market]
        cells[y, int(p >= 0.5)] += 1
        err += (p - y) ** 2
        bucket = min(9, int(p * 10))
        bins.setdefault(bucket, []).append((p, y))
        earlier = [
            realized(i)
            for i in rows
            if i["league"] == r["league"] and i["known"] and i["known"] < r["frozen"]
        ]
        cold += not earlier
        prior_wins += int((2 * sum(earlier) >= len(earlier)) == bool(y))
    return dict(
        n=len(rows),
        matrix_actual_by_predicted=cells.tolist(),
        correct=int(cells.trace()),
        observed_positive=int(cells[1].sum()),
        picked_positive=int(cells[:, 1].sum()),
        brier=err / len(rows),
        historical_majority_correct=prior_wins,
        cold_starts=cold,
        hindsight_majority_correct=int(cells.sum(axis=1).max()),
        bins={
            str(k): dict(
                n=len(v),
                p=float(np.mean(v, axis=0)[0]),
                actual=float(np.mean(v, axis=0)[1]),
            )
            for k, v in bins.items()
        },
    )


def groups(rows, fields):
    result = {}
    for r in rows:
        for field, indicator in fields.items():
            name = field + "=" + str(indicator(r))
            result.setdefault(name, []).append(r)
    return {
        k: dict(
            n=len(v),
            draw=sum(r["y"] == 1 for r in v),
            mean_draw=float(np.mean([r["p"][1] for r in v])),
        )
        for k, v in result.items()
    }


def run(dest):
    base = Path("data/football_ledger")
    raw = [READ(p) for p in sorted((base / "forecasts").glob("*.json"))]
    latest = READ(base / "latest.json")
    evidence = read_settlement_evidence(
        Path("data/football_fixture_checks") / SETTLEMENT_FILE
    )
    games, cutoff, availability, conflicts = _football_games(raw, latest, evidence)
    finals = {r["fixture"]["event_id"]: r for r in latest["forecasts"]}
    frozen = {(r["fixture"]["event_id"], r["recorded_at_utc"]): r for r in raw}
    rows = []
    for g in games:
        rec = finals[g.event_id]
        original = frozen[g.event_id, rec["recorded_at_utc"]]
        pred = original["prediction"]
        f = rec["result"]
        h, a = f["actual_home"], f["actual_away"]
        p = list(g.probabilities)
        top = sorted(range(3), key=lambda k: -p[k])
        lo, hi = pred["total_goals_80"]
        rows.append(
            dict(
                league=g.league,
                event_id=g.event_id,
                p=p,
                y=g.outcome,
                h=h,
                a=a,
                known=g.known_at.isoformat() if g.known_at is not None else None,
                frozen=g.frozen_at.isoformat(),
                model=pred["model"],
                code=original.get("source_code_sha256"),
                lh=pred["expected_home_goals"],
                la=pred["expected_away_goals"],
                gap=p[top[0]] - p[top[1]],
                top2="".join("1X2"[k] for k in sorted(top[:2])),
                dc=g.outcome in top[:2],
                exact=pred["most_likely_score"],
                lo=lo,
                hi=hi,
                over25=pred["over"]["2.5"],
                btts=pred["both_teams_score"],
            )
        )
    by_league = {}
    fields = dict(
        top_gap_lt_010=lambda r: r["gap"] < 0.10,
        goal_gap_lt_05=lambda r: abs(r["lh"] - r["la"]) < 0.5,
        total_lt_25=lambda r: r["lh"] + r["la"] < 2.5,
        joint_low_balanced=lambda r: (
            r["lh"] + r["la"] < 2.5,
            abs(r["lh"] - r["la"]) < 0.5,
        ),
    )
    for league in ["ALL", *sorted({r["league"] for r in rows})]:
        group = [r for r in rows if league == "ALL" or r["league"] == league]
        p = [r["p"] for r in group]
        by_league[league] = dict(
            metrics=metrics([r["y"] for r in group], p),
            mean_class=np.mean(p, axis=0).tolist(),
            strata=groups(group, fields),
        )
    bad = Counter(
        (tuple(r["exact"]), (r["h"], r["a"]))
        for r in rows
        if r["exact"] != [r["h"], r["a"]]
    )
    report = dict(
        cutoff=cutoff.isoformat(),
        availability=availability,
        conflicts=conflicts,
        issued_model_counts=Counter(r["model"] for r in rows),
        versions=Counter(r["model"] + "@" + str(r["code"]) for r in rows),
        by_league=by_league,
        over25=binary_report(rows, "over25"),
        btts=binary_report(rows, "btts"),
        double_chance={
            k: dict(
                n=sum(r["top2"] == k for r in rows),
                correct=sum(r["dc"] for r in rows if r["top2"] == k),
            )
            for k in ("1X", "12", "X2")
        },
        always_1X=sum(r["y"] != 2 for r in rows),
        exact_correct=len(rows) - sum(bad.values()),
        most_common_misses=[
            dict(predicted=k[0], actual=k[1], n=v) for k, v in bad.most_common(3)
        ],
        common_wrong_predictions=Counter(
            str(r["exact"]) for r in rows if r["exact"] != [r["h"], r["a"]]
        ).most_common(3),
        total_bias=float(np.mean([r["lh"] + r["la"] - r["h"] - r["a"] for r in rows])),
        interval_correct=sum(r["lo"] <= r["h"] + r["a"] <= r["hi"] for r in rows),
        interval_mean_width=float(np.mean([r["hi"] - r["lo"] for r in rows])),
        interval_median_width=median(r["hi"] - r["lo"] for r in rows),
    )
    report["metrics_by_issued_model"] = {}
    for model in report["issued_model_counts"]:
        sample = [r for r in rows if r["model"] == model]
        report["metrics_by_issued_model"][model] = metrics(
            [r["y"] for r in sample], [r["p"] for r in sample]
        )
    (dest / "live-audit.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
