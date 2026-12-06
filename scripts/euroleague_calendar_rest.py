"""Offline audit of observable club workload; separate archive outcomes from prediction inputs."""

import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.optimize import minimize_scalar

from scripts.calendar_rest_sources import ALIAS, BASE
from bbtahmin.runtime_history import load as euro_games

POLICY = "el-cross-calendar-rest-v1"
PR110 = "90d791aa01238c97519177dbcc66b54d6e33fd5e"
ONE = timedelta(days=1)
# Club identity is used only for that club's actual participant rows in the same season.
COLLECT = {
    "IST": "TBF BSL / Türkiye Kupası",
    "ULK": "TBF BSL / Türkiye Kupası",
    "BES": "TBF BSL / Türkiye Kupası",
    "PAR": "ABA / KLS / KSS kupası",
    "RED": "ABA / KLS / KSS kupası",
    "DUB": "ABA / club senior fixtures / eligibility",
    "BAR": "ACB / Copa / Supercopa",
    "BAS": "ACB / Copa / Supercopa",
    "MAD": "ACB / Copa / Supercopa",
    "PAM": "ACB / Copa / Supercopa",
    "ASV": "LNB / FFBB / Leaders Cup",
    "MCO": "LNB / FFBB / Leaders Cup",
    "PRS": "LNB / FFBB / Leaders Cup",
    "MIL": "LBA / Coppa / Supercoppa",
    "VIR": "LBA / Coppa / Supercoppa",
    "BER": "BBL / Pokal",
    "MUN": "BBL / Pokal",
    "HTA": "Israeli league / State Cup / League Cup",
    "TEL": "Israeli league / State Cup / League Cup",
    "PAN": "GBL / HBF Cup / Super Cup",
    "OLY": "GBL / HBF Cup / Super Cup",
    "ZAL": "LKL / KMT",
}
CUP_REPORT = (
    "https://lige.kss.rs/mega-pobedila-partizan-i-igrace-za-trofej-protiv-zvezde/"
)


def cup_facts():
    result = []
    for day, opp, pts, url in [
        ("2026-02-19", "FMP", [95, 90], "https://lige.kss.rs/?p=59465"),
        ("2026-02-20", "MEGA", [58, 80], CUP_REPORT),
    ]:
        result.append(
            dict(
                id="KSS-" + day + "-PAR",
                league="SRB_CUP",
                season="2025-26",
                home="ABA_PAR",
                away=opp,
                home_name="Partizan",
                away_name=opp,
                score=pts,
                url=url,
                at=day,
                precision="day",
                capture="2026-12-05T19:23:27Z",
                publication_local_date=day,
                corroborating_url="https://partizan.basketball/vesti/aktuelno/4144",
                first_git_publication=None,
            )
        )
    return result


def utc_range(row):
    if row["precision"] == "timestamp":
        day = pd.Timestamp(row["at"]).tz_convert("UTC").date()
        return day, day
    zone = "Europe/Istanbul" if row["league"] == "TR_BSL" else "Europe/Belgrade"
    day = date.fromisoformat(row["at"][:10])
    # Stored midnight is a date label, not a verified kickoff.
    first = pd.Timestamp(day).tz_localize(zone)
    last = pd.Timestamp(day + ONE).tz_localize(zone) - pd.Timedelta(microseconds=1)
    return first.tz_convert("UTC").date(), last.tz_convert("UTC").date()


def calendar_index(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["league"], r["season"], r["at"][:10], r["home"], r["away"])].append(r)
    index = defaultdict(list)
    conflicts = []
    for key, versions in groups.items():
        if len({tuple(r["score"]) for r in versions}) != 1:
            conflicts.append(key)
            continue
        r = min(versions, key=lambda v: pd.Timestamp(v["capture"])).copy()
        r["source_ids"] = sorted(set(v["id"] for v in versions))
        r["earliest_day"], r["latest_day"] = utc_range(r)
        r["capture_stamp"] = pd.Timestamp(r["capture"])
        for side in ("home", "away"):
            if r[side] in ALIAS:
                index[(ALIAS[r[side]], r["season"])].append(r)
    return index, conflicts


def side_state(team, season, cutoff, previous, index, snapshot_only):
    day = cutoff.date()
    seen = [
        r
        for r in index.get((team, season), [])
        if r["latest_day"] < day and (not snapshot_only or r["capture_stamp"] < cutoff)
    ]
    # Rest in elapsed UTC calendar days. Earliest/latest possible last date respect imprecise local times.
    if previous is None:
        return dict(
            team=team,
            prior_el=None,
            complete=False,
            source_needed=COLLECT.get(team, "club calendar"),
        )
    prior = previous.date()
    low = max([prior] + [r["earliest_day"] for r in seen])
    high = max([prior] + [r["latest_day"] for r in seen])
    latest = max(
        seen, key=lambda r: (r["latest_day"], r["earliest_day"], r["id"]), default=None
    )
    return dict(
        team=team,
        prior_el=prior.isoformat(),
        latest_external=latest["id"] if latest else None,
        latest_external_source=latest["url"] if latest else None,
        latest_external_capture=latest["capture"] if latest else None,
        external_latest_utc_days=[
            latest["earliest_day"].isoformat(),
            latest["latest_day"].isoformat(),
        ]
        if latest
        else None,
        observed_rest_min=(day - high).days,
        observed_rest_max=(day - low).days,
        el_rest=(day - prior).days,
        # Without full competition inventory exact last eligible day is provable if already yesterday.
        complete=low == day - ONE,
        source_needed=COLLECT.get(team, "club calendar"),
    )


def compare_sides(h, a):
    if h["prior_el"] is None or a["prior_el"] is None:
        return dict(
            full_pair=False, with_external_pair=False, changed=False, reversed=False
        )
    base = h["el_rest"] - a["el_rest"]
    lo = h["observed_rest_min"] - a["observed_rest_max"]
    hi = h["observed_rest_max"] - a["observed_rest_min"]
    available = bool(h["latest_external"] and a["latest_external"])
    return dict(
        full_pair=h["complete"] and a["complete"],
        with_external_pair=available,
        league_gap=base,
        observed_gap_low=lo,
        observed_gap_high=hi,
        # Descriptive partial-source result, defined only if both sides have external observations.
        changed=available and not lo <= base <= hi,
        reversed=available and ((base < 0 and lo > 0) or (base > 0 and hi < 0)),
    )


def corrected(p, signal, beta):
    if signal is None or beta == 0 or signal == 0:
        return p
    return float(expit(logit(p) + beta * np.clip(signal, -7, 7)))


def feature(r):
    return r["observed_gap_low"] - r["league_gap"] if r["full_pair"] else None


def fit_beta(rows):
    x = np.clip(np.array([feature(r) for r in rows], float), -7, 7)
    offset = logit(np.array([r["p"] for r in rows]))
    y = np.array([r["home_won"] for r in rows])

    def loss(b):
        z = offset + b * x
        return float(np.mean(np.logaddexp(0, z) - y * z) + 0.005 * b * b)

    best = minimize_scalar(loss, bounds=(0, 0.4), method="bounded").x
    return float(min((0.0, best, 0.4), key=loss))


def matches(frame):
    histories = defaultdict(list)
    meta = {}
    for r in frame.sort_values("tarih_utc").itertuples():
        if r.ev_skor <= 0 or r.dep_skor <= 0 or r.ev_skor == r.dep_skor:
            continue
        for t in (r.ev, r.dep):
            histories[t].append(r.tarih_utc)
        meta[r.mac_id] = r
    return histories, meta


def previous_games(times, cutoff):
    return next((t for t in reversed(times) if t < cutoff), None)


def clock(t):
    return t.isoformat() if t is not None else None


def write_lines(path, items):
    with path.open("w", encoding="utf8", newline="\n") as f:
        for row in items:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=f)


def stats(rows, field="p", selected=False):
    part = [r for r in rows if not selected or max(r[field], 1 - r[field]) >= 0.65]
    if not part:
        return dict(n=0, correct=None, log_loss=None, brier=None)
    p = np.array([r[field] for r in part])
    y = np.array([r["home_won"] for r in part])
    return dict(
        n=len(y),
        correct=int(((p >= 0.5) == y).sum()),
        log_loss=float(-np.log(np.clip(np.where(y, p, 1 - p), 1e-15, 1)).mean()),
        brier=float(np.mean((p - y) ** 2)),
    )


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def coverage(rows):
    return dict(
        targets=len(rows),
        both_exact=sum(r["full_pair"] for r in rows),
        one_missing=sum(
            r["home_state"]["complete"] != r["away_state"]["complete"] for r in rows
        ),
        both_missing=sum(
            not (r["home_state"]["complete"] or r["away_state"]["complete"])
            for r in rows
        ),
        one_observed_external=sum(
            bool(r["home_state"].get("latest_external"))
            != bool(r["away_state"].get("latest_external"))
            for r in rows
        ),
        neither_observed_external=sum(
            not (
                r["home_state"].get("latest_external")
                or r["away_state"].get("latest_external")
            )
            for r in rows
        ),
        both_observed_external=sum(r["with_external_pair"] for r in rows),
        changed_observed=sum(r["changed"] for r in rows),
        reversed_observed=sum(r["reversed"] for r in rows),
    )


def run(inputs, prior, out):
    out.mkdir(parents=True, exist_ok=True)
    base_files = [
        Path("data/maclar.parquet"),
        Path("data/recent/E.parquet"),
        Path("data/asia/KBL.parquet"),
        inputs / "calendar.json",
        inputs / "history-files.json",
        prior / "E.csv",
        prior / "KBL.csv",
        prior / "frozen.jsonl",
    ]
    hashes = {p.name: digest(p) for p in base_files}
    snapshot = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    raw = (
        json.loads((inputs / "calendar.json").read_text(encoding="utf8")) + cup_facts()
    )
    index, conflicts = calendar_index(raw)
    write_lines(out / "source-facts.jsonl", raw)
    histories, meta = matches(euro_games().query("lig=='E'"))
    reference = pd.read_csv(prior / "E.csv", float_precision="round_trip")
    rows = []
    for g in reference.itertuples():
        fact = meta[g.event_id]
        t = fact.tarih_utc
        cut = t.normalize()
        if (g.home, g.away, g.day, g.y) != (
            fact.ev,
            fact.dep,
            t.date().isoformat(),
            int(fact.ev_skor > fact.dep_skor),
        ):
            raise ValueError(f"Archive identity mismatch {g.event_id}")
        states = []
        for team in (g.home, g.away):
            last = previous_games(histories[team], cut)
            states.append(side_state(team, g.season, cut, last, index, False))
        h, a = states
        rows.append(
            dict(
                event_id=g.event_id,
                league="E",
                season=g.season,
                day=g.day,
                kickoff_utc=clock(t),
                cutoff_utc=clock(cut),
                home=g.home,
                away=g.away,
                p=g.p,
                model=g.model,
                margin=g.margin,
                home_state=h,
                away_state=a,
                **compare_sides(h, a),
                home_won=bool(g.y),
                score=[int(fact.ev_skor), int(fact.dep_skor)],
                source=fact.kaynak,
            )
        )
    phases = [("2022-23", "2023-24", "2024-25"), ("2025-26",), ("2026-27",)]
    splits = [
        [r for r in rows if r["full_pair"] and r["season"] in seasons]
        for seasons in phases
    ]
    viable = (
        len(splits[0]) >= 30
        and sum(feature(r) != 0 for r in splits[0]) >= 10
        and all(len(s) >= 10 and len({r["day"] for r in s}) >= 2 for s in splits[1:])
    )
    beta = fit_beta(splits[0]) if viable else 0.0
    preds, finals = [], []
    summaries = {}
    for r in rows:
        r["candidate_p"] = corrected(r["p"], feature(r), beta)
        r["reason"] = (
            "insufficient_period_coverage"
            if not viable
            else "incomplete_club_calendar"
            if not r["full_pair"]
            else "eligible"
        )
        identity = dict(
            sport="basketball",
            league="E",
            season=r["season"],
            event_id=r["event_id"],
            match_date=r["day"],
            kickoff_utc=r["kickoff_utc"],
            provider_event_id=None,
            cutoff_kind="hypothetical_archive",
        )
        for name, prob, model in [
            ("reference", r["p"], r["model"]),
            ("candidate", r["candidate_p"], POLICY),
        ]:
            preds.append(
                dict(
                    **identity,
                    spec="forecast-exchange-prediction-v1",
                    period=r["season"],
                    experiment=POLICY,
                    lead_days=0,
                    cutoff_utc=r["cutoff_utc"],
                    training_cutoff_utc=r["cutoff_utc"],
                    variant=name,
                    source_version=BASE,
                    input_snapshot_id=snapshot,
                    code_version=PR110
                    if name == "reference"
                    else digest(Path(__file__)),
                    policy_id=POLICY,
                    model_id=model,
                    class_labels=["home", "away"],
                    probabilities=[prob, 1 - prob],
                    selected=max(prob, 1 - prob) >= 0.65,
                    latest_training_available_utc=None,
                )
            )
        finals.append(
            dict(
                **identity,
                spec="forecast-exchange-final-v1",
                score=r["score"],
                source=r["source"],
                first_final_observed_utc=None,
            )
        )
    for season in sorted({r["season"] for r in rows}):
        group = [r for r in rows if r["season"] == season]
        band = [r for r in group if 0.60 <= max(r["p"], 1 - r["p"]) < 0.70]
        summaries[season] = dict(
            **coverage(group),
            reference=stats(group),
            candidate=stats(group, "candidate_p"),
            matched=stats([r for r in group if r["full_pair"]], "candidate_p"),
            threshold65=stats(group, "candidate_p", True),
            band60_70=stats(band),
        )
    kframe = pd.read_parquet("data/asia/KBL.parquet")
    frozen = frozen_audit(
        prior,
        index,
        {r["event_id"]: r for r in rows},
        meta,
        {g.mac_id: g for g in kframe.itertuples()},
    )
    for r in frozen:
        if r["league"] == "E":
            audit = [
                s
                for s in (r["home_state"], r["away_state"])
                if s.get("external_latest_utc_days")
                and s["external_latest_utc_days"][0] > s["prior_el"]
            ]
            r["sides_with_newer_external_known"] = len(audit)
    collection = []
    for r in rows:
        for side in ("home", "away"):
            s = r[side + "_state"]
            if not s["complete"]:
                collection.append(
                    dict(
                        event_id=r["event_id"],
                        season=r["season"],
                        team=r[side],
                        side=side,
                        from_last_el=s["prior_el"],
                        until_exclusive=r["cutoff_utc"],
                        source=s["source_needed"],
                        fields=[
                            "competition",
                            "canonical_club_id",
                            "provider_event_id",
                            "played_at_with_zone",
                            "final_status",
                            "final_score",
                            "first_observed_at_utc",
                            "source_url",
                            "window_completeness",
                        ],
                    )
                )
    write_lines(out / "missing-calendar.jsonl", collection)
    write_lines(out / "rest-per-game.jsonl", rows)
    write_lines(out / "predictions.jsonl", preds)
    write_lines(out / "finals.jsonl", finals)
    write_lines(out / "frozen-diagnostics.jsonl", frozen)
    total = coverage(rows)
    summary = dict(
        base=BASE,
        prior=PR110,
        policy=POLICY,
        snapshot=snapshot,
        input_sha256=hashes,
        beta=beta,
        fitted=viable,
        complete_by_phase=[len(s) for s in splits],
        by_season=summaries,
        total=total,
        conflicts=conflicts,
        teams=COLLECT,
        selection65_all=stats(rows, "candidate_p", True),
        full_fallback=stats(rows, "candidate_p"),
        frozen=summarize_frozen(frozen),
        leave_team_and_month_out_net_correct={
            "team": {
                t: net_without(rows, "team", t)
                for t in sorted({r[side] for side in ("home", "away") for r in rows})
            },
            "month": {
                m: net_without(rows, "month", m)
                for m in sorted({r["day"][:7] for r in rows})
            },
        },
    )
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(
        json.dumps(
            {k: summary[k] for k in ("complete_by_phase", "beta", "total", "frozen")},
            ensure_ascii=False,
        )
    )


def net_without(rows, kind, key):
    part = [
        r
        for r in rows
        if (
            key not in (r["home"], r["away"]) if kind == "team" else r["day"][:7] != key
        )
    ]
    return stats(part, "candidate_p")["correct"] - stats(part)["correct"]


def frozen_audit(prior, index, archive, el_meta, kbl_meta):
    original = [
        json.loads(l)
        for l in (prior / "frozen.jsonl").read_text(encoding="utf8").splitlines()
    ]
    rows = []
    for r in original:
        if r["league"] not in ("E", "KBL"):
            continue
        f, p = r["fixture"], r["prediction"]
        t = pd.Timestamp(f["start_utc"])
        frozen = pd.Timestamp(r["frozen_at"])
        cut = pd.Timestamp(p["data_quality"]["information_cutoff_utc"])
        states = []
        for team in (f["home"], f["away"]):
            age = p["data_quality"]["team_history"][team]["days_since_last"]
            last = (
                cut - pd.Timedelta(seconds=round(age * 86400))
                if age is not None
                else None
            )
            states.append(
                side_state(
                    team,
                    f"{t.year if t.month >= 7 else t.year - 1}-{str((t.year + 1) if t.month >= 7 else t.year)[2:]}",
                    cut,
                    last,
                    index if r["league"] == "E" else {},
                    True,
                )
            )
        h, a = states
        actual = (el_meta if r["league"] == "E" else kbl_meta).get(r["event_id"])
        identity_ok = actual is not None and (actual.ev, actual.dep) == (
            f["home"],
            f["away"],
        )
        final_ok = identity_ok and (actual.ev_skor, actual.dep_skor) == (
            r["actual_home"],
            r["actual_away"],
        )
        ot = getattr(actual, "uzatma", None)
        venue = getattr(actual, "tarafsiz_saha", None)
        # The first calendar capture must precede the model's input cutoff. Only score diagnostics live here.
        earlier = [
            i
            for i in original
            if i["league"] == r["league"] and pd.Timestamp(i["known_at"]) < frozen
        ]
        base = (1 + sum(j["actual_home"] > j["actual_away"] for j in earlier)) / (
            2 + len(earlier)
        )
        ap = archive.get(r["event_id"], {}).get("p")
        win = r["actual_home"] > r["actual_away"]
        prob = p["ev_kazanir"]
        rows.append(
            dict(
                event_id=r["event_id"],
                league=r["league"],
                home=f["home"],
                away=f["away"],
                home_name=f["home_name"],
                away_name=f["away_name"],
                source=f["source_url"],
                checksum=r["checksum"],
                freeze=clock(frozen),
                info_cutoff=clock(cut),
                start=clock(t),
                lead_hours=(t - frozen).total_seconds() / 3600,
                p=prob,
                favourite="home" if prob >= 0.5 else "away",
                expected_margin=p["fark"],
                home_state=h,
                away_state=a,
                **compare_sides(h, a),
                prior_rate=base,
                earlier_finals=len(earlier),
                model_right=(prob >= 0.5) == win,
                rate_right=(base >= 0.5) == win,
                known_at=r["known_at"],
                actual_margin=r["actual_home"] - r["actual_away"],
                actual_home=r["actual_home"],
                actual_away=r["actual_away"],
                source_issues=p["data_quality"]["issues"],
                archive_p=ap,
                archive_minus_frozen=None if ap is None else ap - prob,
                canonical_sides_match=identity_ok,
                archive_final_matches=bool(final_ok),
                archive_time_matches=bool(identity_ok and actual.tarih_utc == t),
                final_source=(
                    getattr(actual, "kaynak", None)
                    or getattr(actual, "source_url", None)
                )
                if identity_ok
                else None,
                neutral_site=None if pd.isna(venue) else bool(venue),
                actual_overtime=None if pd.isna(ot) else bool(ot),
            )
        )
    return rows


def summarize_frozen(rows):
    out = {}
    for league in ("E", "KBL"):
        group = [r for r in rows if r["league"] == league]
        band = [r for r in group if 0.6 <= max(r["p"], 1 - r["p"]) < 0.7]
        sel = [r for r in group if max(r["p"], 1 - r["p"]) >= 0.65]
        errors = sorted(
            (r for r in group if not r["model_right"]),
            key=lambda r: -max(r["p"], 1 - r["p"]),
        )[:5]
        out[league] = dict(
            n=len(group),
            model=sum(r["model_right"] for r in group),
            baseline=sum(r["rate_right"] for r in group),
            cells=dict(
                Counter(
                    ("both_correct" if r["rate_right"] else "model_only")
                    if r["model_right"]
                    else ("rate_only" if r["rate_right"] else "both_wrong")
                    for r in group
                )
            ),
            band=[sum(r["model_right"] for r in band), len(band)],
            selected65=[sum(r["model_right"] for r in sel), len(sel)],
            errors=[r["event_id"] for r in errors],
            observed_reversals=sum(r["reversed"] for r in group),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("inputs", "prior", "out"):
        parser.add_argument(field, type=Path)
    a = parser.parse_args()
    run(a.inputs, a.prior, a.out)
