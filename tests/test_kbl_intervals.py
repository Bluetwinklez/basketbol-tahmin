import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bbtahmin.asia_model import fit_fold as asia_fit_fold
from bbtahmin.forecast_exchange import verify_delivery
from bbtahmin.ozellik import build_features
from scripts.evaluate_kbl_intervals import (
    assert_centers_and_probs_identical,
    build_exchange_rows,
    calibrate_conformal_half_width,
    evaluate_decision_gate,
    load_kbl_archive,
    make_interval,
    summarize_intervals,
    winkler_score,
)


def _rec(eid, kickoff, resid):
    return dict(event_id=eid, kickoff_utc=kickoff, abs_residual=resid)


def test_prior_oos_residual_selection_deduplicates_and_enforces_utc_day_boundary():
    target_cutoff = "2025-10-05T00:00:00+00:00"
    pool = [
        _rec("g1", "2025-10-01T08:00:00+00:00", 5.0),
        _rec("g1", "2025-10-01T09:00:00+00:00", 99.0),  # duplicate event_id ignored
        _rec("g2", "2025-10-02T08:00:00+00:00", 10.0),
        _rec("g3", "2025-10-03T08:00:00+00:00", 15.0),
        _rec("g4", "2025-10-04T23:59:59+00:00", 20.0),
        _rec("g5", "2025-10-05T00:00:00+00:00", 100.0),  # same UTC day -> withheld
        _rec("g6", "2025-10-05T06:00:00+00:00", 200.0),  # same UTC day -> withheld
        _rec("g7", None, 300.0),  # missing time evidence -> excluded
    ]
    # n=4 valid prior games, min_games=4, alpha=0.2 -> k = ceil(5*0.8) = 4 -> 20.0
    hw, fb, meta = calibrate_conformal_half_width(pool, target_cutoff, alpha=0.20, min_games=4)
    assert fb is None
    assert hw == pytest.approx(20.0)
    assert meta["pool_n"] == 4
    assert meta["duplicates_ignored"] == 1
    assert meta["not_prior_ignored"] == 2
    assert meta["missing_time_excluded"] == 1
    assert meta["order_index_k"] == 4


def test_small_sample_and_missing_time_fallbacks():
    cutoff = "2025-10-05T00:00:00+00:00"
    # Empty pool
    hw, fb, _ = calibrate_conformal_half_width([], cutoff, alpha=0.20, min_games=5)
    assert hw is None and fb == "empty_pool"

    # Only missing time evidence
    hw, fb, _ = calibrate_conformal_half_width([_rec("g1", None, 5.0)], cutoff, alpha=0.20, min_games=1)
    assert hw is None and fb == "missing_time_evidence"

    # Insufficient sample (n < min_games)
    small = [_rec(f"g{i}", "2025-10-01T08:00:00+00:00", float(i)) for i in range(4)]
    hw, fb, _ = calibrate_conformal_half_width(small, cutoff, alpha=0.20, min_games=10)
    assert hw is None and fb == "insufficient_calibration_sample"

    # k > n edge case: n=3, alpha=0.2 -> k = ceil(4 * 0.8) = 4 > 3
    tiny = [_rec(f"g{i}", "2025-10-01T08:00:00+00:00", float(i)) for i in range(3)]
    hw, fb, meta = calibrate_conformal_half_width(tiny, cutoff, alpha=0.20, min_games=1)
    assert hw is None and fb == "k_exceeds_n" and meta["order_index_k"] == 4


def test_finite_sample_order_statistic_and_endpoint_equality_and_bounds():
    cutoff = "2025-10-05T00:00:00+00:00"
    # n=9 -> k = ceil(10 * 0.8) = 8 -> 8th smallest in 1..9 is 8.0
    pool = [_rec(f"g{i}", "2025-10-01T08:00:00+00:00", float(i)) for i in range(1, 10)]
    hw, fb, meta = calibrate_conformal_half_width(pool, cutoff, alpha=0.20, min_games=5)
    assert fb is None and meta["order_index_k"] == 8 and hw == pytest.approx(8.0)

    # Endpoint equality: y == lower and y == upper are covered with zero penalty
    scores = winkler_score([140.0, 180.0], [140.0, 140.0], [180.0, 180.0], alpha=0.20)
    assert np.allclose(scores, [40.0, 40.0])

    # Zero-width interval valid when center == y, penalized when missed
    assert make_interval(150.0, 0.0, floor=0.0) == [150.0, 150.0]
    assert winkler_score([150.0, 151.0], [150.0, 150.0], [150.0, 150.0], alpha=0.20).tolist() == [0.0, 10.0]

    # Inverted bounds and negative half-width rejected
    with pytest.raises(ValueError):
        make_interval(150.0, -1.0)
    with pytest.raises(ValueError):
        winkler_score([150.0], [160.0], [150.0], alpha=0.20)


def test_removing_target_final_does_not_change_pregame_prediction():
    games = pd.read_parquet("data/asia/KBL.parquet").sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    # Pick a target game in 2025-26 and blank its score to simulate pregame unknown outcome
    season = "2025-26"
    idx = games.index[games["sezon"] == season][10]
    x_full = build_features(games)
    p_full, s_full, e_full, info_full = asia_fit_fold(games, x_full, season, select=True)

    masked = games.copy()
    masked.loc[idx, ["ev_skor", "dep_skor"]] = np.nan
    x_masked = build_features(masked)
    p_masked, s_masked, e_masked, info_masked = asia_fit_fold(masked, x_masked, season, select=True)

    pos = list(games.index[games["sezon"] == season]).index(idx)
    assert info_full["selected"] == info_masked["selected"]
    assert np.isclose(p_full[info_full["selected"]][pos], p_masked[info_masked["selected"]][pos])
    assert np.isclose(s_full[0][pos], s_masked[0][pos])
    assert np.isclose(s_full[1][pos], s_masked[1][pos])
    assert e_full == e_masked


def test_missing_or_corrupt_archive_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_kbl_archive(tmp_path / "does_not_exist.parquet")
    bad = pd.DataFrame([dict(mac_id="x", lig="KBL", sezon="2025-26", tarih_utc=pd.Timestamp("2025-10-05T08:00:00Z"),
                             ev="A", dep="B", ev_skor=80, dep_skor=80)])
    bad_path = tmp_path / "KBL_bad.parquet"
    bad.to_parquet(bad_path)
    with pytest.raises(ValueError):
        load_kbl_archive(bad_path)


def test_exchange_output_passes_shared_validator_and_preserves_invariance():
    sample_records = [
        dict(
            event_id=f"KBL_TEST_{i}",
            season="2025-26",
            match_date=f"2025-10-{10 + i:02d}",
            kickoff_utc=f"2025-10-{10 + i:02d}T08:00:00+00:00",
            cutoff_utc=f"2025-10-{10 + i:02d}T00:00:00+00:00",
            probabilities=[0.62, 0.38],
            selected=False,
            expected_home=82.0,
            expected_away=78.0,
            margin=4.0,
            total=160.0,
            actual_home=85,
            actual_away=79,
            actual_margin=6.0,
            actual_total=164.0,
            ref_total_80=[140.0, 180.0],
            ref_margin_80=[-10.0, 18.0],
            cand_total_80=[142.0, 178.0],
            cand_margin_80=[-9.0, 17.0],
            ref_model_id="KBL-prod/test/ref",
            cand_model_id="KBL-prod/test/ref+split_conformal_80",
        )
        for i in range(4)
    ]
    preds, finals = build_exchange_rows(sample_records)
    assert len(preds) == 8 and len(finals) == 4
    for i in range(0, len(preds), 2):
        assert_centers_and_probs_identical(preds[i], preds[i + 1])
    audited = verify_delivery(preds, finals, require_finals=True)
    assert audited["panels"][0]["scored_fixtures"] == 4
    assert audited["panels"][0]["pending_finals"] == 0

    # Deterministic rerun produces identical JSON
    preds2, finals2 = build_exchange_rows(sample_records)
    assert json.dumps(preds, sort_keys=True) == json.dumps(preds2, sort_keys=True)
    assert json.dumps(finals, sort_keys=True) == json.dumps(finals2, sort_keys=True)

    # Summary + decision gate structure check
    summary = summarize_intervals(sample_records, replicates=200, seed=1)
    assert summary["total_80"]["candidate"]["mean_width"] < summary["total_80"]["reference"]["mean_width"]
    gate_res = evaluate_decision_gate(summary, dict(
        min_matched_finals=100, min_distinct_utc_days=20, winkler_ci95_upper_lt_zero=True,
        narrower_total_width=True, min_observed_coverage=0.77, max_coverage_drop_vs_reference=0.03,
    ))
    assert gate_res["verdict"] == "bulgu_kararsiz"
    assert gate_res["games_still_needed_for_min_sample"] == 96
