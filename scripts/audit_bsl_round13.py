"""Read-only round 13 BSL settlement and frozen component comparison."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd
from bbtahmin.prospective import settle, verify
from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.veri import turkey
from scripts.live_scorecard import load_inputs

MODELS = ("reference", "score", "logistic", "elo", "ensemble")
BASE = "020f787b098718e0b4f5400639729d777673b791"
LEAGUE = "TR_BSL"


def read(path):
    return json.loads(path.read_bytes())


def utc(value):
    return pd.Timestamp(value).tz_convert("UTC")


def tbf_key(row):
    return (
        row["home"],
        row["away"],
        pd.Timestamp(row["local_time"])
        .tz_localize("Europe/Istanbul")
        .tz_convert("UTC"),
    )


def fixture_key(row):
    return (row["home"], row["away"], utc(row["start_utc"]))


def probability_row(prediction, actual):
    values = {"reference": prediction["ev_kazanir"], **prediction["tum_modeller"]}
    if set(values) != set(MODELS) or any(
        not 0 < v < 1 or not math.isfinite(v) for v in values.values()
    ):
        raise ValueError("missing or invalid frozen component")
    return {"probabilities": values, "actual_home_win": actual}


def metrics(rows):
    result = {}
    if not rows:
        raise ValueError("empty cohort")
    for model in MODELS:
        pairs = [(p["probabilities"][model], p["actual_home_win"]) for p in rows]
        n = len(pairs)
        correct = sum((p >= 0.5) == bool(y) for p, y in pairs)
        result[model] = dict(
            n=n,
            correct=correct,
            accuracy=correct / n,
            brier=sum((p - y) ** 2 for p, y in pairs) / n,
            log_loss=-sum(math.log(p if y else 1 - p) for p, y in pairs) / n,
        )
    return result


def federation_matches(fed, board):
    if (
        fed["season"] != "2026-2027"
        or fed["round"] != 13
        or fed["source"] != "https://www.tbf.org.tr/ligler/bsl-2026-2027"
    ):
        raise ValueError("wrong federation competition")
    official = {tbf_key(x): x for x in fed["matches"]}
    if (
        len(official) != 8
        or len({x["tbf_id"] for x in official.values()}) != 8
        or len(board) != 8
        or set(official) != set(board)
    ):
        raise ValueError("round identity or coverage mismatch")
    return official


def replay(root, evidence):
    fed = read(evidence / "tbf.json")
    captured = max(
        utc(fed["captured_at"]),
        *(
            utc((evidence / f"{x}.utc").read_text(encoding="utf8").strip())
            for x in ("bein-r13", "standings")
        ),
    )
    board_captured = utc((evidence / "bein-r13.utc").read_text(encoding="utf8").strip())
    table_captured = utc(
        (evidence / "standings.utc").read_text(encoding="utf8").strip()
    )
    table = turkey.next_data(
        (evidence / "standings.html").read_text(encoding="utf8"), 2026
    )
    standing = turkey.standings_rows(table, 2026, table_captured.isoformat())
    if standing["round"] != 13:
        raise ValueError("wrong standings round")
    standings_map = {
        x["team_id"]: [x["played"], x["won"], x["lost"], x["point"]]
        for x in standing["tables"]["general"]
    }
    if len(standings_map) != 16 or standings_map != {
        x[0]: x[1:] for x in fed["standings"]
    }:
        raise ValueError("federation standings mismatch")
    raw = read(evidence / "bein-r13.json")["Data"]
    if any(x["stage"]["name"] != "Regular Season" or x["round"] != 13 for x in raw):
        raise ValueError("wrong publisher round")
    registry = read(root / "data/competitions/TR_BSL_fixture_ids.json")
    fixtures = turkey.fixtures(
        {"data": raw}, 2026, board_captured.isoformat(), registry
    )
    board = {
        (x["ev"], x["dep"], utc(x["tarih_utc"])): (x, r)
        for x, r in zip(fixtures, raw, strict=True)
    }
    official = federation_matches(fed, board)
    official_finals = {}
    for k, (fixture, row) in board.items():
        f = official[k]
        if (row["liteMatchStatus"] == "matchEnded") != (f["status"] == "MS"):
            raise ValueError("status disagrees with federation")
        if f["status"] == "MS":
            if [row["score"].get("homeScore"), row["score"].get("awayScore")] != f[
                "score"
            ]:
                raise ValueError("publisher score disagrees with federation")
            if k[2] >= min(board_captured, utc(fed["captured_at"])):
                raise ValueError("source capture precedes fixture")
            official_finals[fixture["mac_id"]] = f
    standings = turkey.recent_results(
        table, 2026, table_captured.isoformat(), include_local_today=True
    )
    finals = turkey.exact_finals(
        raw,
        fixtures,
        standings,
        captured.isoformat(),
        turkey.FIXTURE_API + "a=l&o=393&s=3986&r=13&st=0",
    )
    if {x["event_id"] for x in finals} != official_finals.keys():
        raise ValueError("three-source exact final coverage mismatch")
    records, checks, *_ = load_inputs(root)
    native, cutoff, _ = _basketball_games(records, checks)
    native_by_id = {g.event_id: g for g in native if g.league == LEAGUE}
    native_rows = [
        probability_row(g.prediction, int(g.outcome == 0))
        for g in native_by_id.values()
    ]
    rows = []
    for result in sorted(finals, key=lambda x: x["start_utc"]):
        candidates = []
        for record in records:
            for item in record["forecasts"]:
                f = item["fixture"]
                if f["league"] == LEAGUE and f["event_id"] == result["event_id"]:
                    verify(record)
                    if fixture_key(f) != fixture_key(result) or utc(
                        record["recorded_at_utc"]
                    ) >= utc(f["start_utc"]):
                        raise ValueError("frozen match identity or timestamp mismatch")
                    candidates.append((record, item))
        if not candidates:
            raise ValueError("missing original freeze")
        record, item = min(candidates, key=lambda t: utc(t[0]["recorded_at_utc"]))
        game = next(
            x
            for x in settle(record, [result], now=captured)["games"]
            if x["event_id"] == result["event_id"]
        )
        if game["status"] != "final":
            raise ValueError("native settlement rejected")
        y = int(result["home_score"] > result["away_score"])
        already = native_by_id.get(result["event_id"])
        if already and (
            already.final_score != (result["home_score"], result["away_score"])
            or already.frozen_at != utc(record["recorded_at_utc"])
        ):
            raise ValueError("existing native final changed")
        fact = official_finals[result["event_id"]]
        rows.append(
            dict(
                event_id=result["event_id"],
                tbf_id=fact["tbf_id"],
                start=result["start_utc"],
                home=result["home"],
                away=result["away"],
                score=fact["score"],
                frozen_at=record["recorded_at_utc"],
                forecast_sha256=record["payload_sha256"],
                already_native=already is not None,
                **probability_row(item["prediction"], y),
            )
        )
    additional = [x for x in rows if not x["already_native"]]
    before = metrics(native_rows)
    after = metrics(native_rows + additional)
    return dict(
        spec="bsl-round13-source-and-components-v1",
        base_commit=BASE,
        observed_at_utc=captured.isoformat(),
        card_cutoff=str(cutoff),
        fixtures=8,
        verified_finals=len(rows),
        pending=8 - len(rows),
        standings_matched=16,
        rows=rows,
        all_five=metrics(rows),
        new_coverage_only=metrics(additional),
        native_bsl=before,
        native_plus_missing_preview=after,
        all_native_basketball_count=len(native),
        live_card_changed=False,
        model_changed=False,
        comparison_retrospective_diagnostic_only=True,
        sources={
            x: hashlib.sha256((evidence / x).read_bytes()).hexdigest()
            for x in (
                "tbf.json",
                "bein-r13.json",
                "bein-r13.utc",
                "standings.html",
                "standings.utc",
            )
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("evidence", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(
            replay(a.root, a.evidence), indent=2, sort_keys=True, allow_nan=False
        )
        + "\n",
        encoding="utf8",
    )
