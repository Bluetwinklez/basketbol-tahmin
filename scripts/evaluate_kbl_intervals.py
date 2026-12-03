"""Evaluate a KBL split-conformal 80% score interval against the production path.

Replays KBL's exact ``asia_model.fit_fold(..., select=True)`` production path
with fixed win probabilities, expected team scores, total/margin centers, and
selection flags. Only the 80% total and margin interval bounds vary between
``reference`` (production normal ``Z80 * sigma``) and ``candidate`` (symmetric
split-conformal finite-sample order statistic ``k = ceil((n + 1) * 0.8)`` on
strictly prior OOS absolute residuals).

Emits canonical ``forecast-exchange-prediction-v1`` and
``forecast-exchange-final-v1`` UTF-8 JSONL files verifiable with
``python -m scripts.verify_forecast_exchange --require-finals``, plus a compact
JSON summary report and provenance manifest.
"""
import argparse
import hashlib
import importlib.metadata
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import SPEC as ASIA_SPEC
from bbtahmin.asia_model import fit_fold as asia_fit_fold
from bbtahmin.asia_model import load as load_asia
from bbtahmin.ozellik import build_features
from bbtahmin.prospective import prediction_fingerprint
from bbtahmin.quality import timestamp

DEFAULT_PROTOCOL = Path("docs/kanit/improvement/kbl_interval_protocol.json")
DEFAULT_ARCHIVE = Path("data/asia/KBL.parquet")
KBL_SOURCE_URL = "https://www.kbl.or.kr/"
Z80 = float(norm.ppf(0.9))


def load_protocol(path=DEFAULT_PROTOCOL):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Protocol file not found: {path}")
    protocol = json.loads(path.read_text(encoding="utf-8"))
    if protocol.get("spec") != "kbl-interval-research-protocol-v1":
        raise ValueError("Unsupported KBL interval protocol spec")
    return protocol, hashlib.sha256(path.read_bytes()).hexdigest()


def calibrate_conformal_half_width(prior_records, target_cutoff_utc, *, alpha=0.20, min_games=50):
    """Compute symmetric split-conformal half-width from strictly earlier OOS residuals.

    Rules:
    - Exclude records missing timezone-aware time evidence (counted explicitly).
    - Keep only records strictly before ``target_cutoff_utc`` (UTC day withheld).
    - Deduplicate by ``event_id`` so re-forecasts of one fixture count once.
    - Return explicit fallback codes when pool is empty, smaller than
      ``min_games``, or ``k = ceil((n + 1) * (1 - alpha)) > n``.
    """
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must lie strictly in (0, 1)")
    cutoff = timestamp(target_cutoff_utc)
    seen = set()
    residuals = []
    missing_time = 0
    duplicates_ignored = 0
    not_prior_ignored = 0

    for rec in prior_records:
        raw_time = rec.get("kickoff_utc")
        if not raw_time:
            missing_time += 1
            continue
        try:
            rec_time = timestamp(raw_time)
        except ValueError:
            missing_time += 1
            continue
        if rec_time >= cutoff:
            not_prior_ignored += 1
            continue
        eid = rec.get("event_id")
        if eid in seen:
            duplicates_ignored += 1
            continue
        seen.add(eid)
        val = float(rec["abs_residual"])
        if not math.isfinite(val) or val < 0.0:
            raise ValueError(f"Invalid nonnegative absolute residual: {val}")
        residuals.append(val)

    n = len(residuals)
    meta = dict(
        pool_n=n,
        missing_time_excluded=missing_time,
        duplicates_ignored=duplicates_ignored,
        not_prior_ignored=not_prior_ignored,
    )
    if n == 0:
        reason = "missing_time_evidence" if missing_time > 0 and not_prior_ignored == 0 else "empty_pool"
        return None, reason, meta
    if n < min_games:
        return None, "insufficient_calibration_sample", meta
    k = math.ceil((n + 1) * (1.0 - alpha))
    if k > n:
        return None, "k_exceeds_n", dict(meta, order_index_k=k)
    residuals.sort()
    return float(residuals[k - 1]), None, dict(meta, order_index_k=k)


def make_interval(center, half_width, *, floor=None):
    """Build an ordered symmetric interval; reject negative half-width or NaN."""
    c, hw = float(center), float(half_width)
    if not (math.isfinite(c) and math.isfinite(hw)) or hw < 0.0:
        raise ValueError("Finite center and nonnegative half-width required")
    lo = c - hw
    hi = c + hw
    if floor is not None:
        lo = max(float(floor), lo)
        hi = max(lo, hi)
    if lo > hi:
        raise ValueError("Inverted interval bounds")
    return [lo, hi]


def winkler_score(y, lower, upper, alpha=0.20):
    """Proper Winkler / Gneiting-Raftery interval score (lower is better).

    Endpoints are inclusive: ``lower <= y <= upper`` incurs zero miss penalty.
    """
    y = np.asarray(y, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    if not (np.isfinite(y).all() and np.isfinite(lo).all() and np.isfinite(hi).all()):
        raise ValueError("Finite y, lower, and upper required")
    if (hi < lo).any():
        raise ValueError("Interval upper bound must be >= lower bound")
    return (hi - lo) + (2.0 / alpha) * np.maximum(lo - y, 0.0) + (2.0 / alpha) * np.maximum(y - hi, 0.0)


def day_block_paired_ci(days, ref_values, cand_values, *, replicates=2000, seed=20261129):
    """Match-day block bootstrap 95% CI for ``candidate - reference``."""
    days = np.asarray(days)
    delta = np.asarray(cand_values, dtype=float) - np.asarray(ref_values, dtype=float)
    unique = sorted(set(days))
    if not unique:
        return dict(delta=None, day_block_95_interval=None, day_blocks=0)
    sums = np.array([delta[days == d].sum() for d in unique], dtype=float)
    counts = np.array([(days == d).sum() for d in unique], dtype=float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(unique), size=(replicates, len(unique)))
    samples = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    lo, hi = np.quantile(samples, [0.025, 0.975])
    return dict(delta=float(delta.mean()), day_block_95_interval=[float(lo), float(hi)], day_blocks=len(unique))


def assert_centers_and_probs_identical(ref_row, cand_row):
    """Explicit invariant: reference and candidate share identical centers & win probs."""
    for field in ("probabilities", "selected", "expected_home", "expected_away", "cutoff_utc", "kickoff_utc", "event_id"):
        if ref_row[field] != cand_row[field]:
            raise AssertionError(f"Center/probability invariance violated on {field}: {ref_row[field]} != {cand_row[field]}")
    if ref_row["model_id"] == cand_row["model_id"]:
        raise AssertionError("Reference and candidate must have distinct model_id values")


def load_kbl_archive(archive_path=DEFAULT_ARCHIVE):
    """Load KBL archive with strict source validation (missing/stale/corrupt fail loudly)."""
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        raise FileNotFoundError(f"KBL archive missing: {archive_path}")
    raw = pd.read_parquet(archive_path).sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    if raw.empty:
        raise ValueError("KBL archive is empty")
    if set(raw["lig"]) != {"KBL"}:
        raise ValueError("Mixed or non-KBL records found in KBL archive")
    if raw["mac_id"].duplicated().any():
        raise ValueError("Duplicate mac_id in KBL archive")
    nonpositive = (raw["ev_skor"] <= 0) | (raw["dep_skor"] <= 0)
    tied = raw["ev_skor"] == raw["dep_skor"]
    missing = raw[["ev_skor", "dep_skor", "tarih_utc"]].isna().any(axis=1)
    if (nonpositive | tied | missing).any():
        raise ValueError("Invalid nonpositive, tied, or missing KBL score rows")
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    audit = dict(
        archive_path=archive_path.as_posix(),
        archive_sha256=digest,
        total_rows=int(len(raw)),
        earliest_kickoff_utc=raw["tarih_utc"].min().isoformat(),
        latest_kickoff_utc=raw["tarih_utc"].max().isoformat(),
        overtime_column_present="uzatma" in raw.columns,
        score_definition="Overtime-inclusive final scores (positive non-tied integers).",
    )
    return raw, audit


def _quality_gate(games, row, cal_gap):
    cutoff = row.tarih_utc.floor("D")
    recent = games.loc[(games["tarih_utc"] < cutoff) & (games["tarih_utc"] >= cutoff - pd.Timedelta(days=400))]
    counts = [int(((recent["ev"] == t) | (recent["dep"] == t)).sum()) for t in (row.ev, row.dep)]
    ages = [
        None if recent.loc[(recent["ev"] == t) | (recent["dep"] == t)].empty else
        (cutoff - recent.loc[(recent["ev"] == t) | (recent["dep"] == t), "tarih_utc"].max()).days
        for t in (row.ev, row.dep)
    ]
    return bool(min(counts) >= 5 and all(a is not None and a <= 60 for a in ages) and cal_gap == 1)


def replay_kbl_seasons(games, seasons, selection_threshold=0.65):
    """Replay exact KBL production ``asia_model.fit_fold(select=True)`` per season."""
    features = build_features(games)
    by_season = {}
    fold_meta = {}
    for season in seasons:
        target_mask = games["sezon"].eq(season)
        prior_mask = games["sezon"].lt(season)
        if not target_mask.any() or not prior_mask.any():
            raise ValueError(f"Missing prior or target season data for KBL {season}")
        if games.loc[prior_mask, "tarih_utc"].max() >= games.loc[target_mask, "tarih_utc"].min():
            raise ValueError(f"Chronological overlap in KBL {season}")
        probs, scores, errors, info = asia_fit_fold(games, features, season, select=True)
        selected_learner = info["selected"]
        sub = games.loc[target_mask].reset_index(drop=True)
        rows = []
        for i, g in enumerate(sub.itertuples()):
            margin = float(scores[0][i])
            total = max(0.0, float(scores[1][i] + errors[1]["bias"]))
            margin = float(np.clip(margin, -total, total))
            p_home = float(probs[selected_learner][i])
            kickoff = g.tarih_utc
            cutoff = kickoff.floor("D")
            if cutoff >= kickoff:
                raise ValueError(f"UTC day-start cutoff is not strictly before kickoff for {g.mac_id}")
            gate = _quality_gate(games, g, info["calibration_season_gap"])
            selected = bool(gate and max(p_home, 1.0 - p_home) >= selection_threshold and (p_home - 0.5) * margin >= 0.0)
            sm = float(errors[0]["sigma"])
            st = float(errors[1]["sigma"])
            rows.append(dict(
                event_id=str(g.mac_id),
                season=season,
                match_date=kickoff.strftime("%Y-%m-%d"),
                kickoff_utc=kickoff.isoformat(),
                cutoff_utc=cutoff.isoformat(),
                p_home=p_home,
                probabilities=[p_home, 1.0 - p_home],
                selected=selected,
                expected_home=(total + margin) / 2.0,
                expected_away=(total - margin) / 2.0,
                margin=margin,
                total=total,
                actual_home=int(g.ev_skor),
                actual_away=int(g.dep_skor),
                actual_margin=float(g.ev_skor - g.dep_skor),
                actual_total=float(g.ev_skor + g.dep_skor),
                ref_total_80=make_interval(total, Z80 * st, floor=0.0),
                ref_margin_80=make_interval(margin, Z80 * sm),
                sm=sm,
                st=st,
                learner=selected_learner,
                ref_model_id=f"KBL-prod/{ASIA_SPEC}/{selected_learner}",
                cand_model_id=f"KBL-prod/{ASIA_SPEC}/{selected_learner}+split_conformal_80",
            ))
        by_season[season] = rows
        fold_meta[season] = dict(
            previous_season=info["previous_season"],
            selected_learner=selected_learner,
            extended_features=info["extended_features"],
            sigma_margin=float(errors[0]["sigma"]),
            sigma_total=float(errors[1]["sigma"]),
            bias_total=float(errors[1]["bias"]),
            games=len(rows),
            distinct_utc_days=len({r["match_date"] for r in rows}),
        )
    return by_season, fold_meta


def summarize_intervals(records, *, alpha=0.20, replicates=2000, seed=20261129):
    """Compute full interval metrics and day-block paired CIs for total and margin."""
    if not records:
        return dict(games=0, distinct_utc_days=0, total_80=None, margin_80=None)
    days = [r["match_date"] for r in records]

    def _block(actual_key, pred_key, ref_iv_key, cand_iv_key):
        y = np.array([r[actual_key] for r in records], dtype=float)
        pred = np.array([r[pred_key] for r in records], dtype=float)
        r_lo = np.array([r[ref_iv_key][0] for r in records], dtype=float)
        r_hi = np.array([r[ref_iv_key][1] for r in records], dtype=float)
        c_lo = np.array([r[cand_iv_key][0] for r in records], dtype=float)
        c_hi = np.array([r[cand_iv_key][1] for r in records], dtype=float)

        r_cov = ((y >= r_lo) & (y <= r_hi)).astype(float)
        c_cov = ((y >= c_lo) & (y <= c_hi)).astype(float)
        r_low_miss = (y < r_lo).astype(float)
        r_hi_miss = (y > r_hi).astype(float)
        c_low_miss = (y < c_lo).astype(float)
        c_hi_miss = (y > c_hi).astype(float)
        r_w = r_hi - r_lo
        c_w = c_hi - c_lo
        r_is = winkler_score(y, r_lo, r_hi, alpha=alpha)
        c_is = winkler_score(y, c_lo, c_hi, alpha=alpha)

        return dict(
            mae=float(np.mean(np.abs(y - pred))),
            nominal_coverage=1.0 - alpha,
            reference=dict(
                observed_coverage=float(r_cov.mean()),
                lower_miss_rate=float(r_low_miss.mean()),
                upper_miss_rate=float(r_hi_miss.mean()),
                mean_width=float(r_w.mean()),
                winkler_score=float(r_is.mean()),
            ),
            candidate=dict(
                observed_coverage=float(c_cov.mean()),
                lower_miss_rate=float(c_low_miss.mean()),
                upper_miss_rate=float(c_hi_miss.mean()),
                mean_width=float(c_w.mean()),
                winkler_score=float(c_is.mean()),
            ),
            paired_candidate_minus_reference=dict(
                winkler_score=day_block_paired_ci(days, r_is, c_is, replicates=replicates, seed=seed),
                mean_width=day_block_paired_ci(days, r_w, c_w, replicates=replicates, seed=seed),
                observed_coverage=day_block_paired_ci(days, r_cov, c_cov, replicates=replicates, seed=seed),
                lower_miss_rate=day_block_paired_ci(days, r_low_miss, c_low_miss, replicates=replicates, seed=seed),
                upper_miss_rate=day_block_paired_ci(days, r_hi_miss, c_hi_miss, replicates=replicates, seed=seed),
            ),
        )

    return dict(
        games=len(records),
        distinct_utc_days=len(set(days)),
        total_80=_block("actual_total", "total", "ref_total_80", "cand_total_80"),
        margin_80=_block("actual_margin", "margin", "ref_margin_80", "cand_margin_80"),
    )


def summarize_with_halves(records, *, alpha=0.20, replicates=2000, seed=20261129):
    days = sorted({r["match_date"] for r in records})
    boundary = days[len(days) // 2] if len(days) >= 2 else None
    earlier = [r for r in records if boundary is not None and r["match_date"] < boundary]
    later = [r for r in records if boundary is not None and r["match_date"] >= boundary]
    return dict(
        all=summarize_intervals(records, alpha=alpha, replicates=replicates, seed=seed),
        earlier=summarize_intervals(earlier, alpha=alpha, replicates=replicates, seed=seed),
        later=summarize_intervals(later, alpha=alpha, replicates=replicates, seed=seed),
        second_period_start=boundary,
    )


def evaluate_decision_gate(summary_all, gate):
    """Apply pre-registered KBL research decision gate on total 80% interval."""
    n = summary_all["games"]
    days = summary_all["distinct_utc_days"]
    tot = summary_all["total_80"]
    mrg = summary_all["margin_80"]
    w_ci = tot["paired_candidate_minus_reference"]["winkler_score"]["day_block_95_interval"]
    width_delta = tot["paired_candidate_minus_reference"]["mean_width"]["delta"]
    cov_c = tot["candidate"]["observed_coverage"]
    cov_r = tot["reference"]["observed_coverage"]
    m_ci = mrg["paired_candidate_minus_reference"]["winkler_score"]["day_block_95_interval"]

    checks = dict(
        min_matched_finals=n >= gate["min_matched_finals"],
        min_distinct_utc_days=days >= gate["min_distinct_utc_days"],
        winkler_ci95_upper_lt_zero=bool(w_ci is not None and w_ci[1] < 0.0),
        narrower_total_width=bool(width_delta is not None and width_delta < 0.0),
        min_observed_coverage=cov_c >= gate["min_observed_coverage"],
        max_coverage_drop_vs_reference=(cov_r - cov_c) <= gate["max_coverage_drop_vs_reference"],
        margin_not_significantly_worse=bool(m_ci is None or m_ci[0] <= 0.0),
    )
    if all(checks.values()):
        verdict = "ileri_test_adayi_var"
    elif w_ci is not None and w_ci[0] > 0.0:
        verdict = "mevcut_aralik_daha_iyi"
    else:
        verdict = "bulgu_kararsiz"
    return dict(
        verdict=verdict,
        checks=checks,
        games_still_needed_for_min_sample=max(0, gate["min_matched_finals"] - n),
        days_still_needed_for_min_sample=max(0, gate["min_distinct_utc_days"] - days),
    )


def build_exchange_rows(records, experiment="kbl_split_conformal_80"):
    """Emit canonical forecast-exchange prediction and final JSONL rows."""
    predictions = []
    finals = []
    seen_finals = set()
    for r in records:
        base = dict(
            spec="forecast-exchange-prediction-v1",
            sport="basketball",
            league="KBL",
            season=r["season"],
            event_id=r["event_id"],
            provider_event_id=None,
            match_date=r["match_date"],
            kickoff_utc=r["kickoff_utc"],
            cutoff_kind="hypothetical_archive",
            experiment=experiment,
            period=r["season"],
            lead_days=0,
            cutoff_utc=r["cutoff_utc"],
            class_labels=["home", "away"],
            probabilities=r["probabilities"],
            selected=bool(r["selected"]),
            expected_home=round(float(r["expected_home"]), 6),
            expected_away=round(float(r["expected_away"]), 6),
            nominal_coverage=0.8,
        )
        ref_row = dict(
            base,
            variant="reference",
            model_id=r["ref_model_id"],
            total_interval_80=[round(float(x), 6) for x in r["ref_total_80"]],
            margin_interval_80=[round(float(x), 6) for x in r["ref_margin_80"]],
        )
        cand_row = dict(
            base,
            variant="candidate",
            model_id=r["cand_model_id"],
            total_interval_80=[round(float(x), 6) for x in r["cand_total_80"]],
            margin_interval_80=[round(float(x), 6) for x in r["cand_margin_80"]],
        )
        assert_centers_and_probs_identical(ref_row, cand_row)
        predictions.append(ref_row)
        predictions.append(cand_row)

        if r["event_id"] not in seen_finals:
            seen_finals.add(r["event_id"])
            finals.append(dict(
                spec="forecast-exchange-final-v1",
                sport="basketball",
                league="KBL",
                season=r["season"],
                event_id=r["event_id"],
                provider_event_id=None,
                match_date=r["match_date"],
                kickoff_utc=r["kickoff_utc"],
                cutoff_kind="hypothetical_archive",
                first_final_observed_utc=None,
                score=[int(r["actual_home"]), int(r["actual_away"])],
                source=KBL_SOURCE_URL,
            ))
    return predictions, finals


def evaluate(protocol_path=DEFAULT_PROTOCOL, archive_path=DEFAULT_ARCHIVE):
    protocol, protocol_sha = load_protocol(protocol_path)
    games, audit = load_kbl_archive(archive_path)
    warmup = tuple(protocol["warmup_oos_seasons"])
    targets = tuple(protocol["target_seasons"])
    all_seasons = warmup + targets
    alpha = float(protocol["alpha"])
    min_games = int(protocol["min_calibration_games"])
    replicates = int(protocol["bootstrap_replicates"])
    seed = int(protocol["bootstrap_seed"])

    by_season, fold_meta = replay_kbl_seasons(
        games, all_seasons, selection_threshold=float(protocol["selection_threshold"])
    )

    try:
        git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        git_sha = None

    season_reports = {}
    all_target_records = []
    completed_records = []

    for season in targets:
        prior_rows = [r for ps in all_seasons if ps < season for r in by_season[ps]]
        cur_rows = by_season[season]
        first_cutoff = min(r["cutoff_utc"] for r in cur_rows)

        total_pool = [dict(event_id=r["event_id"], kickoff_utc=r["kickoff_utc"], abs_residual=abs(r["actual_total"] - r["total"])) for r in prior_rows]
        margin_pool = [dict(event_id=r["event_id"], kickoff_utc=r["kickoff_utc"], abs_residual=abs(r["actual_margin"] - r["margin"])) for r in prior_rows]

        qt, fb_total, meta_total = calibrate_conformal_half_width(total_pool, first_cutoff, alpha=alpha, min_games=min_games)
        qm, fb_margin, meta_margin = calibrate_conformal_half_width(margin_pool, first_cutoff, alpha=alpha, min_games=min_games)

        fallback_counts = Counter()
        season_records = []
        for r in cur_rows:
            if fb_total is not None:
                cand_tot = list(r["ref_total_80"])
                fallback_counts[f"total:{fb_total}"] += 1
            else:
                cand_tot = make_interval(r["total"], qt, floor=0.0)
            if fb_margin is not None:
                cand_mrg = list(r["ref_margin_80"])
                fallback_counts[f"margin:{fb_margin}"] += 1
            else:
                cand_mrg = make_interval(r["margin"], qm)
            rec = dict(
                r,
                cand_total_80=cand_tot,
                cand_margin_80=cand_mrg,
                fallback_total=fb_total,
                fallback_margin=fb_margin,
            )
            season_records.append(rec)

        candidate_only = [r for r in season_records if r["fallback_total"] is None and r["fallback_margin"] is None]
        primary = summarize_with_halves(season_records, alpha=alpha, replicates=replicates, seed=seed)
        secondary = summarize_intervals(candidate_only, alpha=alpha, replicates=replicates, seed=seed)
        season_reports[season] = dict(
            fold_meta=fold_meta[season],
            cutoff_range_utc=[min(r["cutoff_utc"] for r in season_records), max(r["cutoff_utc"] for r in season_records)],
            kickoff_range_utc=[min(r["kickoff_utc"] for r in season_records), max(r["kickoff_utc"] for r in season_records)],
            calibration=dict(
                total_half_width=qt,
                margin_half_width=qm,
                total_fallback_reason=fb_total,
                margin_fallback_reason=fb_margin,
                total_pool_meta=meta_total,
                margin_pool_meta=meta_margin,
            ),
            fallback_counts=dict(fallback_counts),
            excluded_from_candidate_only=len(season_records) - len(candidate_only),
            primary_all_pairs=primary,
            secondary_candidate_only=secondary,
            decision=evaluate_decision_gate(primary["all"], protocol["decision_gate"]),
        )
        all_target_records.extend(season_records)
        if season != "2026-27":
            completed_records.extend(season_records)

    # Re-verify archive hash did not change during run
    if hashlib.sha256(Path(archive_path).read_bytes()).hexdigest() != audit["archive_sha256"]:
        raise ValueError("KBL archive changed during evaluation")

    predictions, finals = build_exchange_rows(all_target_records)
    completed_primary = summarize_with_halves(completed_records, alpha=alpha, replicates=replicates, seed=seed)
    completed_cand_only = summarize_intervals(
        [r for r in completed_records if r["fallback_total"] is None and r["fallback_margin"] is None],
        alpha=alpha, replicates=replicates, seed=seed,
    )
    all_primary = summarize_with_halves(all_target_records, alpha=alpha, replicates=replicates, seed=seed)

    report = dict(
        spec="kbl-interval-research-report-v1",
        evidence_kind=protocol["evidence_kind"],
        base_git_sha=protocol["base_git_sha"],
        head_git_sha=git_sha,
        prediction_code_sha256=prediction_fingerprint(),
        protocol_sha256=protocol_sha,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        runtime=dict(
            python=sys.version.split()[0],
            packages={p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scipy", "scikit-learn")},
        ),
        archive_audit=audit,
        protocol=protocol,
        seasons=season_reports,
        completed_2024_2026=dict(
            primary_all_pairs=completed_primary,
            secondary_candidate_only=completed_cand_only,
            decision=evaluate_decision_gate(completed_primary["all"], protocol["decision_gate"]),
        ),
        pooled_2024_2027=dict(
            primary_all_pairs=all_primary,
            decision=evaluate_decision_gate(all_primary["all"], protocol["decision_gate"]),
        ),
        exchange_counts=dict(prediction_rows=len(predictions), final_rows=len(finals)),
        limitations=(
            "Completed KBL seasons 2024-25 and 2025-26 were previously inspected in repository research; "
            "results are labeled exploratory_retrospective. Archive cutoffs use hypothetical UTC day starts "
            "(lead_days=0); true historical publication timestamps are unverified. Production defaults and "
            "active shadow cohorts were not modified."
        ),
    )
    return report, predictions, finals


def _write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--output", type=Path, required=True, help="JSON summary output path")
    parser.add_argument("--predictions", type=Path, required=True, help="Forecast-exchange predictions JSONL path")
    parser.add_argument("--finals", type=Path, required=True, help="Forecast-exchange finals JSONL path")
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        report, predictions, finals = evaluate(args.protocol, args.archive)
    pred_sha = _write_jsonl(args.predictions, predictions)
    fin_sha = _write_jsonl(args.finals, finals)
    report["output_artifacts"] = dict(
        predictions_path=args.predictions.as_posix(),
        predictions_sha256=pred_sha,
        predictions_rows=len(predictions),
        finals_path=args.finals.as_posix(),
        finals_sha256=fin_sha,
        finals_rows=len(finals),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
