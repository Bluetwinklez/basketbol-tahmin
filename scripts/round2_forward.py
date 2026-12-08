"""Record simultaneous research choices before kickoff, then link separate verified finals."""

import argparse
from collections import Counter, defaultdict
import math
from pathlib import Path
import subprocess
from bbtahmin.football.daily import digest

import numpy as np
import pandas as pd

from bbtahmin import live_scorecard
from bbtahmin.football.data import load
from bbtahmin.football.fixture_confirmation import read_settlement_evidence
from scripts.audit_live_baseline import rows
from scripts.live_scorecard import read_ledgers
from scripts.round2_sources import (
    SOURCES,
    calendar_snapshot,
    now,
    read,
    shot_snapshot,
    write,
)

BETA = (0.11260362805836695, 0.11851629023923799, -0.1324246936411784)
DC_LEAGUES = {"EN1", "EN2", "DE1", "ES1", "IT1", "FR1", "NL1", "PT1", "TR1"}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def top_two(probabilities):
    picks = sorted(range(3), key=probabilities.__getitem__, reverse=True)[:2]
    return "".join("1X2"[i] for i in sorted(picks))


def double_chance(p, home, away):
    x = BETA[0] + BETA[1] * (home + away - 2.5) + BETA[2] * abs(home - away)
    q = [p[0], p[1] * math.exp(x), p[2]]
    return [v / sum(q) for v in q]


def shoot_history(snapshot, history, league, team, cutoff):
    games = history[
        (history.league == league)
        & (history.status == "final")
        & (history.date < cutoff.date().isoformat())
        & ((history.home == team) | (history.away == team))
    ]
    ids = list(games.sort_values(["date", "event_id"]).event_id.tail(8))
    shots = snapshot.get("games", {})
    supported = [k for k in ids if k in shots]
    values = [
        (shots[k][3] - shots[k][4]) * (1 if shots[k][1] == team else -1)
        for k in supported
    ]
    return dict(
        events=supported,
        prior=len(ids),
        n=len(values),
        signal=sum(values) / (8 + len(values)) if len(values) >= 4 else None,
    )


def record(out, item):
    key = item["event_id"]
    if Path(key).name != key or "/" in key or "\\" in key:
        raise ValueError("invalid event id")
    path = out / "predictions" / f"{key}.json"
    if path.exists() or now() >= pd.Timestamp(item["kickoff"]):
        return
    item["frozen_utc"] = now().isoformat()
    if pd.Timestamp(item["frozen_utc"]) < pd.Timestamp(item["kickoff"]):
        write(path, item)


def freeze(repo, out, cache, revision, history, book):
    checks = {}
    shot_data = {}
    today = now().date()
    start = today.year if today.month >= 7 else today.year - 1
    season = f"{start}-{str(start + 1)[2:]}"
    for league in SOURCES:
        name, data, errors = shot_snapshot(out, league, history, season, cache)
        shot_data[league] = name, data
        checks[league] = dict(
            snapshot=name, matched=len(data.get("games", {})), errors=errors
        )
    cal_name, cal = calendar_snapshot(repo, out, revision)
    checks["calendar"] = dict(snapshot=cal_name, observed_games=len(cal))
    basketball, _, records, report, _ = read_ledgers(repo)
    originals = {}
    for rec in records:
        if (
            digest({k: v for k, v in rec.items() if k != "payload_sha256"})
            != rec["payload_sha256"]
        ):
            raise ValueError("Invalid issued football hash")
        originals[rec["fixture"]["event_id"], rec["recorded_at_utc"]] = rec
    checks["football"] = {"issued_at": report["checked_at_utc"]}
    for item in report["forecasts"]:
        f, pred = item["fixture"], item["prediction"]
        if (
            f["league"] not in DC_LEAGUES
            or item["status"] != "pending"
            or item.get("fixture_review")
            or not f.get("independent_fixture")
            or not f.get("verified_start_utc")
            or pd.Timestamp(f["verified_start_utc"]) <= now()
            or pred["model"] != "football-opponent-v1"
        ):
            continue
        orig = originals.get((f["event_id"], item["recorded_at_utc"]))
        if not orig or orig["prediction"] != pred or orig["fixture"] != f:
            raise ValueError("Issued football prediction mismatch")
        p = [pred["probabilities"][k] for k in ("home", "draw", "away")]
        means = [pred["expected_home_goals"], pred["expected_away_goals"]]
        q = double_chance(p, *means)
        row = dict(
            event_id=f["event_id"],
            league=f["league"],
            home=f["home"],
            away=f["away"],
            kickoff=f["verified_start_utc"],
            policy="dc109-forward-v1",
            source_revision=revision,
            source=f["independent_fixture"],
            model=pred["model"],
            expected_goals=means,
            reference=p,
            candidate=q,
            picks=[top_two(p), top_two(q), "1X"],
            training_cutoff=pred["training_cutoff_exclusive"],
            reference_at=item["recorded_at_utc"],
        )
        if f["league"] in shot_data:
            name, data = shot_data[f["league"]]
            row["shot_snapshot"] = name
            row["shots"] = [
                shoot_history(data, history, f["league"], f[k], now())
                for k in ("home", "away")
            ]
        record(out, row)

    by_hash = {
        (r["payload_sha256"], i["fixture"]["event_id"]): i
        for r in basketball
        for i in r["forecasts"]
        if i["fixture"]["league"] in ("E", "KBL")
    }
    for r in book:
        if (
            r["league"] not in ("E", "KBL")
            or r["status"] != "pending"
            or pd.Timestamp(r["known_kickoff_utc"]) <= now()
        ):
            continue
        item = by_hash[r["forecast_sha256"], r["event_id"]]
        f = item["fixture"]
        original = pd.Timestamp(r["frozen_at_utc"])
        earlier = [
            m
            for m in book
            if m["league"] == r["league"]
            and m["status"] == "scored"
            and m["first_final_observed_utc"]
            and pd.Timestamp(m["first_final_observed_utc"]) < original
        ]
        home_wins = sum(
            int(m["final_score"].split("-")[0]) > int(m["final_score"].split("-")[1])
            for m in earlier
        )
        p = item["prediction"]["ev_kazanir"]
        row = dict(
            event_id=r["event_id"],
            league=r["league"],
            home=f["home"],
            away=f["away"],
            kickoff=r["known_kickoff_utc"],
            policy="winner-monitor-v1",
            source_revision=revision,
            source=f["source_url"],
            forecast_sha256=r["forecast_sha256"],
            original_freeze=r["frozen_at_utc"],
            model_home=p,
            rate_home=(1 + home_wins) / (2 + len(earlier)),
            earlier_finals=len(earlier),
        )
        if r["league"] == "E":
            row.update(
                calendar_snapshot=cal_name,
                calendar_home=p,
                calendar_beta=0,
                coverage="partial_calendar_no_fitted_coefficient",
                observed_external=[
                    [k for k, v in cal.items() if f[s] in v["clubs"]]
                    for s in ("home", "away")
                ],
            )
        record(out, row)
    return checks


def settle(repo, predictions, history, book):
    evidence = read_settlement_evidence(
        repo / "data/football_fixture_checks/settlement_finals.json"
    )
    aliases, visible, accepted = live_scorecard._football_evidence(evidence, now())
    official = {r.event_id: r for r in history[history.status == "final"].itertuples()}
    basket = {r["event_id"]: r for r in book if r["league"] in ("E", "KBL")}
    finals, review = {}, {}
    for k, row in predictions.items():
        start = pd.Timestamp(row["kickoff"])
        if start >= now():
            continue
        if row["league"] in DC_LEAGUES:
            g = official.get(k)
            if g is None:
                continue
            identity = row["source"]["provider_event_id"]
            provider = (row["league"], str(identity))
            if (row["home"], row["away"], row["league"]) != (
                g.home,
                g.away,
                g.league,
            ) or aliases.get((row["league"], k), set()) != {provider}:
                review[k] = "unverified final identity"
                continue
            score = [int(g.home_goals), int(g.away_goals)]
            known, reason = live_scorecard._football_observation(
                row,
                dict(actual_home=score[0], actual_away=score[1]),
                start,
                {provider},
                aliases.get((row["league"], k), set()),
                visible,
                accepted,
            )
            url = g.source_url
            if reason or known is None:
                review[k] = reason or "awaiting independent final"
                continue
        else:
            b = basket.get(k)
            if not b or b["status"] != "scored" or not b["first_final_observed_utc"]:
                continue
            if (
                b["forecast_sha256"] != row["forecast_sha256"]
                or pd.Timestamp(b["known_kickoff_utc"]) != start
            ):
                review[k] = "fixture changed"
                continue
            known = pd.Timestamp(b["first_final_observed_utc"])
            score = list(map(int, b["final_score"].split("-")))
            url = row["source"]
        if pd.Timestamp(row["frozen_utc"]) < start < known <= now():
            finals[k] = dict(score=score, known_utc=known.isoformat(), source=url)
    return finals, review


def report(predictions, finals):
    result = {}
    for league in sorted(DC_LEAGUES | {"E", "KBL"}):
        group = [r for r in predictions.values() if r["league"] == league]
        measured = [r for r in group if r["event_id"] in finals]
        table = Counter()
        picks = [Counter(), Counter(), Counter()]
        day_hits = defaultdict(list)
        for r in measured:
            h, a = finals[r["event_id"]]["score"]
            if league in DC_LEAGUES:
                y = "1" if h > a else "2" if h < a else "X"
                outcome = "1X2".index(y)
                for label in ("reference", "candidate"):
                    probs = r[label]
                    table[label + "_1x2_log_loss_sum"] -= math.log(
                        max(1e-15, probs[outcome])
                    )
                    table[label + "_1x2_brier_sum"] += sum(
                        (prob - (i == outcome)) ** 2 for i, prob in enumerate(probs)
                    )
                hits = [int(y in pick) for pick in r["picks"]]
                for i, pick in enumerate(r["picks"]):
                    picks[i][pick] += 1
                table["always_1X"] += hits[2]
            else:
                hits = [
                    int((r[s] >= 0.5) == (h > a)) for s in ("rate_home", "model_home")
                ]
                y = int(h > a)
                for label, p in (
                    ("reference", r["rate_home"]),
                    ("candidate", r["model_home"]),
                ):
                    table[label + "_brier_sum"] += (p - y) ** 2
                    table[label + "_log_loss_sum"] -= math.log(
                        max(1e-15, p if y else 1 - p)
                    )
                confidence = max(r["model_home"], 1 - r["model_home"])
                for label, inside in (
                    ("65plus", confidence >= 0.65),
                    ("60to70", 0.6 <= confidence < 0.7),
                ):
                    if inside:
                        table[label + "_matches"] += 1
                        table[label + "_correct"] += hits[1]
            table["reference_correct"] += hits[0]
            table["candidate_correct"] += hits[1]
            table["fixed"] += hits[1] > hits[0]
            table["broken"] += hits[1] < hits[0]
            day_hits[pd.Timestamp(r["kickoff"]).date().isoformat()].append(hits)
        panel = dict(
            frozen=len(group),
            matched=len(measured),
            days=len(day_hits),
            counts=dict(table),
        )
        if league in DC_LEAGUES:
            panel["review_ready"] = False
            for metric in ("1x2_log_loss", "1x2_brier"):
                panel["candidate_minus_reference_" + metric] = (
                    (
                        table["candidate_" + metric + "_sum"]
                        - table["reference_" + metric + "_sum"]
                    )
                    / len(measured)
                    if measured
                    else None
                )
            panel["pick_distribution"] = picks
            if league in SOURCES:
                panel["both_shot_histories"] = sum(
                    all(s["signal"] is not None for s in r["shots"]) for r in group
                )
            if day_hits:
                # Resample UTC match days together, keeping both comparisons paired.
                rng = np.random.default_rng(20261205)
                blocks = [np.asarray(day_hits[d]) for d in sorted(day_hits)]
                sums = np.asarray([b.sum(axis=0) for b in blocks])
                sizes = np.asarray([len(b) for b in blocks])
                samples = rng.integers(len(blocks), size=(2000, len(blocks)))
                averages = (
                    sums[samples].sum(axis=1) / sizes[samples].sum(axis=1)[:, None]
                )
                panel["candidate_minus_ref_ci95"] = np.quantile(
                    averages[:, 1] - averages[:, 0], [0.025, 0.975]
                ).tolist()
                panel["candidate_minus_1X_ci95"] = np.quantile(
                    averages[:, 1] - averages[:, 2], [0.025, 0.975]
                ).tolist()
                panel["review_ready"] = (
                    len(measured) >= 100
                    and len(blocks) >= 20
                    and min(
                        panel["candidate_minus_ref_ci95"][0],
                        panel["candidate_minus_1X_ci95"][0],
                    )
                    > 0
                )
        if league not in DC_LEAGUES:
            panel["review_ready"] = len(measured) >= 100 and len(day_hits) >= 20
            for metric in ("brier", "log_loss"):
                panel["candidate_minus_reference_" + metric] = (
                    (
                        table["candidate_" + metric + "_sum"]
                        - table["reference_" + metric + "_sum"]
                    )
                    / len(measured)
                    if measured
                    else None
                )
        if league == "E":
            panel["calendar_fallback"] = len(group)
        result[league] = panel
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "out", "cache"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    repo, out = args.repo.resolve(), args.out.resolve()
    if git(repo, "status", "--porcelain", "--", "data", "docs/kanit/prospective"):
        raise ValueError("Source ledger must match its Git revision")
    revision = git(repo, "rev-parse", "HEAD")
    history = load(repo / "data/football")
    book = list(rows(repo))
    checks = freeze(repo, out, args.cache, revision, history, book)
    predictions = {p.stem: read(p, {}) for p in (out / "predictions").glob("*.json")}
    finals, review = settle(repo, predictions, history, book)
    for k, final in list(finals.items()):
        path = out / "finals" / (k + ".json")
        old = read(path, None)
        if old is None:
            write(path, final)
        elif old != final:
            review[k] = "previously observed final changed"
            del finals[k]
    for path in (out / "finals").glob("*.json"):
        if path.stem not in finals:
            review.setdefault(path.stem, "previously scored final now unavailable")
    output = dict(
        as_of=now().isoformat(),
        source_revision=revision,
        leagues=report(predictions, finals),
        review=review,
    )
    from scripts.round2_calendar import observe

    output["calendar_coverage"] = observe(
        repo, out, predictions, checks["calendar"]["snapshot"], revision
    )
    write(out / "sources-latest.json", checks)
    write(out / "summary.json", output)
    print({k: (v["frozen"], v["matched"]) for k, v in output["leagues"].items()})


if __name__ == "__main__":
    main()
