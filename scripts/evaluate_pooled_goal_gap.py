"""Evaluate a single pre-registered pooled draw correction against Opponent."""

from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.forecast_exchange import ARCHIVE, FINAL_SPEC, PREDICTION_SPEC
from scripts.evaluate_football_draw import fit_close_draw, adjust_close_draw
from scripts.pooled_draw_inputs import LABELS, SEASONS, write_lines

MODEL = "pooled-draw-goals-v1"


def arrays(rows):
    probabilities = np.array([r["p"] for r in rows])
    goals = np.array([(r["lh"], r["la"]) for r in rows])
    design = np.column_stack(
        [np.ones(len(rows)), goals.sum(axis=1) - 2.5, np.abs(goals[:, 0] - goals[:, 1])]
    )
    return probabilities, design


def fit_offset(rows):
    y = np.array([r["y"] == 1 for r in rows], dtype=float)
    if len(y) < 200 or min(y.sum(), len(y) - y.sum()) < 20:
        return np.zeros(3)
    p, x = arrays(rows)
    offset = logit(p[:, 1])

    def objective(beta):
        z = offset + x @ beta
        cost = np.mean(np.logaddexp(0, z) - y * z) + 0.005 * np.dot(beta, beta)
        return cost, x.T @ (expit(z) - y) / len(y) + 0.01 * beta

    fitted = minimize(objective, np.zeros(3), jac=True, method="BFGS")
    if not fitted.success:
        raise ValueError(fitted.message)
    return fitted.x


def apply_offset(p, x, beta):
    adjusted = p.copy()
    adjusted[:, 1] *= np.exp(x @ beta)
    return adjusted / adjusted.sum(axis=1, keepdims=True)


def summarize(rows):
    y = np.array([r["y"] for r in rows])
    variants, scores = [], {}
    correct = {}
    for key in ("reference", "candidate", "previous_form"):
        p = np.array([r[key] for r in rows])
        correct[key] = p.argmax(axis=1) == y
        scores[key] = metrics(y, p, p.max(axis=1) >= 0.65)
        scores[key]["correct"] = int(correct[key].sum())
        scores[key]["double_chance_correct"] = int(
            sum(i in np.argsort(-v, kind="stable")[:2] for i, v in zip(y, p))
        )
        variants.extend(
            dict(event_id=r["event_id"], day=r["day"], y=r["y"], p=v, variant=key)
            for r, v in zip(rows, p)
        )
    fixed = ~correct["reference"] & correct["candidate"]
    broken = correct["reference"] & ~correct["candidate"]
    comparison = paired(variants, "reference", "candidate", replicates=2000)
    changes = comparison["changes"]
    qualifies = (
        fixed.sum() > broken.sum()
        and changes["log_loss"]["delta"] < 0
        and changes["brier"]["delta"] <= 0
    )
    return dict(
        scores=scores,
        fixed=int(fixed.sum()),
        broken=int(broken.sum()),
        fixed_examples=[r["event_id"] for i, r in enumerate(rows) if fixed[i]][:3],
        broken_examples=[r["event_id"] for i, r in enumerate(rows) if broken[i]][:3],
        comparison=comparison,
        full_screen=bool(qualifies),
    )


def training_rows(rows, season, boundary):
    return [r for r in rows if r["season"] < season and r["day"] < boundary]


def run(dest):
    raw = [
        json.loads(line)
        for line in (dest / "archive-inputs.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
    ]
    output, final_rows, predictions = {}, [], []
    for season in SEASONS[1:]:
        target = sorted(
            (r for r in raw if r["season"] == season),
            key=lambda r: (r["day"], r["event_id"]),
        )
        boundary = min(r["training_day"] for r in target)
        train = training_rows(raw, season, boundary)
        beta = fit_offset(train)
        p_train, x_train = arrays(train)
        old = fit_close_draw(
            np.array([r["y"] for r in train]), p_train, x_train[:, 1] + 2.5
        )
        p, x = arrays(target)
        candidate = apply_offset(p, x, beta)
        previous = adjust_close_draw(p, old, x[:, 1] + 2.5)
        for r, a, b, c in zip(target, p, candidate, previous, strict=True):
            r.update(
                reference=a.tolist(), candidate=b.tolist(), previous_form=c.tolist()
            )
            identity = dict(
                sport="football",
                league=r["league"],
                season=season,
                event_id=r["event_id"],
                provider_event_id=None,
                match_date=r["day"],
                kickoff_utc=None,
                cutoff_kind=ARCHIVE,
            )
            final_rows.append(
                dict(
                    **identity,
                    spec=FINAL_SPEC,
                    score=[r["h"], r["a"]],
                    source=r["source"],
                    first_final_observed_utc=None,
                )
            )
            for name, model in (
                ("reference", "football-opponent-v1"),
                ("candidate", MODEL),
            ):
                predictions.append(
                    dict(
                        **identity,
                        spec=PREDICTION_SPEC,
                        experiment=MODEL,
                        period=season,
                        lead_days=1,
                        cutoff_utc=r["forecast_day"] + "T00:00:00Z",
                        variant=name,
                        model_id=model,
                        class_labels=list(LABELS),
                        probabilities=r[name],
                        selected=max(r[name]) >= 0.65,
                    )
                )
        panels = {}
        for league in ["ALL", *sorted({r["league"] for r in target})]:
            part = [r for r in target if league == "ALL" or r["league"] == league]
            days = sorted({r["day"] for r in part})
            mid = days[len(days) // 2]
            full = summarize(part)
            halves = [
                summarize([r for r in part if (r["day"] >= mid) == late])
                for late in (False, True)
            ]
            stable = all(
                h["comparison"]["changes"]["accuracy"]["delta"] >= 0
                and h["comparison"]["changes"]["log_loss"]["delta"] <= 0
                for h in halves
            )
            panels[league] = dict(
                full=full,
                halves=halves,
                split_day=mid,
                passes=full["full_screen"] and stable,
            )
        output[season] = dict(
            training_cutoff_exclusive=boundary,
            training_games=len(train),
            training_first=min(r["day"] for r in train),
            training_last=max(r["day"] for r in train),
            target_first=target[0]["day"],
            target_last=target[-1]["day"],
            coefficients=beta.tolist(),
            previous_form_coefficients=old.tolist(),
            panels=panels,
        )
    passes = sorted(
        lg
        for lg in output[SEASONS[1]]["panels"]
        if lg != "ALL" and all(s["panels"][lg]["passes"] for s in output.values())
    )
    write_lines(dest / "predictions.jsonl", predictions)
    write_lines(dest / "finals.jsonl", final_rows)
    (dest / "archive-summary.json").write_text(
        json.dumps(
            dict(model=MODEL, periods=output, eligible_leagues=passes), indent=2
        ),
        encoding="utf8",
    )
    print("Eligible leagues:", passes)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
