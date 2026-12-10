"""Research only: apply a prior-date, season-local correction to CBA total forecasts."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

from bbtahmin import cba_model

SHRINK_GAMES = 40


def add_prior_offset(predictions):
    """Use the archive's day labels; apply no outcome from the current game date."""
    out = predictions.copy()
    if out.empty or out.mac_id.duplicated().any():
        raise ValueError("Expected non-empty, uniquely identified CBA predictions")
    if not np.isfinite(out[["total", "total_prediction"]].to_numpy()).all():
        raise ValueError("Non-finite score or forecast")
    out = out.assign(
        # The CBA source records the China calendar date at UTC midnight for date-only rows.
        date_key=pd.to_datetime(out.tarih_utc, utc=True, errors="raise").dt.tz_convert("Asia/Shanghai").dt.date,
        residual=out.total - out.total_prediction,
    )
    if out.date_key.isna().any() or out.sezon.isna().any():
        raise ValueError("Missing CBA date or season")
    days = out.groupby(["sezon", "date_key"], sort=True).residual.agg(["sum", "size"])
    prior_sum = days.groupby(level=0)["sum"].cumsum() - days["sum"]
    prior_n = days.groupby(level=0)["size"].cumsum() - days["size"]
    days["total_offset"] = prior_sum / (SHRINK_GAMES + prior_n)
    out = out.join(days["total_offset"], on=["sezon", "date_key"])
    out["candidate_total"] = out.total_prediction + out.total_offset
    return out


def metrics(frame):
    return {
        "games": len(frame),
        "winner_correct_both": int(((frame.p >= 0.5) == frame.y).sum()),
        "accuracy_both": float(((frame.p >= 0.5) == frame.y).mean()),
        "binary_brier_both": float(((frame.p - frame.y) ** 2).mean()),
        "log_loss_both": float(log_loss(frame.y, frame.p, labels=[0, 1])),
        "baseline_total_mae": float((frame.total_prediction - frame.total).abs().mean()),
        "candidate_total_mae": float((frame.candidate_total - frame.total).abs().mean()),
        "baseline_total_bias_prediction_minus_actual": float((frame.total_prediction - frame.total).mean()),
        "candidate_total_bias_prediction_minus_actual": float((frame.candidate_total - frame.total).mean()),
    }


def total_mae_delta_interval(frame):
    """Exploratory paired bootstrap by China-local calendar week."""
    loss = (frame.candidate_total - frame.total).abs() - (frame.total_prediction - frame.total).abs()
    week = pd.to_datetime(frame.date_key).dt.to_period("W-SUN")
    blocks = frame.assign(loss_delta=loss).groupby(week, sort=True).loss_delta.agg(["sum", "size"])
    replacement = np.random.default_rng(20261210).integers(len(blocks), size=(5000, len(blocks)))
    draw_delta = (
        blocks["sum"].to_numpy()[replacement].sum(axis=1)
        / blocks["size"].to_numpy()[replacement].sum(axis=1)
    )
    return np.quantile(draw_delta, [0.025, 0.975]).tolist()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=cba_model.DATA)
    args = parser.parse_args(argv)
    g = pd.read_parquet(args.archive).sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    # Only archived day-precision inputs are studied. Never silently reinterpret mixed precision.
    if not g.date_precision.eq("day").all():
        parser.error("CBA research snapshot requires date-only historical rows")
    x = add_prior_offset(cba_model.walk_forward(g))
    report = {
        "archive_sha256": hashlib.sha256(args.archive.read_bytes()).hexdigest(),
        "baseline": cba_model.SPEC,
        "shrink_zero_pseudogames": SHRINK_GAMES,
        "same_date_finals_allowed": False,
        "seasons": {
            season: metrics(part) | {"candidate_minus_baseline_total_mae_week_bootstrap95": total_mae_delta_interval(part)}
            for season, part in x.groupby("sezon")
        },
        "all_archived_test_rows": metrics(x),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
