"""Compare frozen forecasts only after every fixed match is independently corroborated."""

import hashlib
import json
import math
import re
from urllib.parse import urlparse
from datetime import datetime
from pathlib import Path

CLASSES = ("home", "draw", "away")
HASHES = {
    "early": "c103b93d957ee6f9b9410ebc71d389e75f279a7a512c19da9aae6c27d0cd5e56",
    "market": "c2fec80ab341a6c618d96414ca6cc10d5e1b6ceb82215667da8cb15c62e8a9fa",
    "history": "79a6af427de6573f673dc6bb0d0e3608c48996aa1c888ada3c280974b5f4d5ce",
}
LEAGUES = {"EN1": "eng.1", "EN2": "eng.2"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    if expected and digest(path) != expected:
        raise ValueError(f"receipt hash mismatch: {path.name}")
    return json.loads(path.read_bytes())


def time(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timezone missing")
    return stamp


def event_map(board):
    out = {}
    for e in board["events"]:
        k = str(e["id"])
        if k in out:
            raise ValueError("duplicate event")
        out[k] = e
    return out


def identity(event):
    (c,) = event["competitions"]
    sides = {x["homeAway"]: x for x in c["competitors"]}
    if len(c["competitors"]) != 2 or set(sides) != {"home", "away"}:
        raise ValueError("invalid ordered teams")
    return (time(event["date"]), str(sides["home"]["id"]), str(sides["away"]["id"]))


def score(event):
    (c,) = event["competitions"]
    status = c["status"]["type"]
    if status["name"] != "STATUS_FULL_TIME" or status["completed"] is not True:
        return None
    sides = {x["homeAway"]: x for x in c["competitors"]}
    vals = tuple(int(sides[k]["score"]) for k in ("home", "away"))
    if any(x < 0 for x in vals):
        raise ValueError("negative score")
    return vals


def metrics(rows, field):
    n = len(rows)
    if not n:
        raise ValueError("empty cohort")
    correct, brier, loss = 0, 0.0, 0.0
    draws, draw_picks, draw_hits = 0, 0, 0
    for p in rows:
        prob = p[field]
        if (
            set(prob) != set(CLASSES)
            or any(not 0 <= x <= 1 for x in prob.values())
            or not math.isclose(sum(prob.values()), 1, abs_tol=1e-9)
        ):
            raise ValueError("invalid probability")
        actual = p["outcome"]
        pick = max(CLASSES, key=prob.__getitem__)
        correct += pick == actual
        draws += actual == "draw"
        draw_picks += pick == "draw"
        draw_hits += pick == actual == "draw"
        brier += sum((prob[c] - (c == actual)) ** 2 for c in CLASSES)
        loss -= math.log(max(1e-15, prob[actual]))
    return dict(
        n=n,
        correct=correct,
        accuracy=correct / n,
        brier=brier / n,
        log_loss=loss / n,
        draws=draws,
        draw_picks=draw_picks,
        draw_hits=draw_hits,
    )


def official_name(name):
    words = name.casefold().replace("&", "and").split()
    return " ".join(x for x in words if x not in {"fc", "afc"})


def check_official_row(source, record):
    official_id = re.escape(record["official_match_id"])
    hits = [line for line in source.splitlines() if re.match(rf"^{official_id} ", line)]
    if len(hits) != 1:
        raise ValueError("official FT evidence row mismatch")
    result = re.fullmatch(rf"{official_id} (.+?) (\d+)[–-](\d+) (.+?) FT", hits[0])
    if not result:
        raise ValueError("official FT evidence row mismatch")
    home, h, a, away = result.groups()
    if (int(h), int(a)) != tuple(record["score"]):
        raise ValueError("official FT evidence row mismatch")
    if (official_name(home), official_name(away)) != (
        official_name(record["home"]),
        official_name(record["away"]),
    ):
        raise ValueError("official ordered team mismatch")


def audit(
    early_file, market_file, history_file, original_dir, current_dir, official_file=None
):
    early, market, history = [
        read(p, HASHES[k])
        for p, k in [
            (early_file, "early"),
            (market_file, "market"),
            (history_file, "history"),
        ]
    ]

    def keyed(items):
        out = {x["event_id"]: x for x in items}
        if len(out) != len(items):
            raise ValueError("duplicate frozen IDs")
        return out

    left, right, later = (
        keyed(early["pairs"]),
        keyed(market["pairs"]),
        keyed(history["rows"]),
    )
    if len(left) != 19 or left.keys() != right.keys() or later.keys() != left.keys():
        raise ValueError("fixed cohort changed")
    if history["original_receipt_sha256"] != HASHES["early"]:
        raise ValueError("history receipt mismatch")
    original, current, captured = {}, {}, {}
    for league, slug in LEAGUES.items():
        original[league] = event_map(
            read(
                original_dir / f"{slug}.json",
                early["source_evidence"][league]["sha256"],
            )
        )
        current[league] = event_map(read(current_dir / f"{slug}.json"))
        captured[league] = time(
            (current_dir / f"{slug}.utc").read_text(encoding="utf8").strip()
        )
    independent = keyed(read(official_file)) if official_file else {}
    if independent.keys() - left.keys():
        raise ValueError("unexpected independent event")
    rows = []
    for k, p in left.items():
        q, h = right[k], later[k]
        if any(
            p[f] != q[f]
            for f in (
                "event_id",
                "league",
                "provider_event_id",
                "start_utc",
                "home",
                "away",
                "reference",
                "reference_payload_sha256",
            )
        ):
            raise ValueError("fixed forecast identity changed")
        if any(
            p[f] != h[f]
            for f in ("event_id", "league", "provider_event_id", "start_utc")
        ):
            raise ValueError("history identity changed")
        start = time(p["start_utc"])
        if any(
            time(x) >= start
            for x in (
                p["observed_at_utc"],
                q["observed_at_utc"],
                p["reference_recorded_at_utc"],
            )
        ):
            raise ValueError("late market or forecast")
        if h.get("later") is not None and (
            h["original"] != p["reference"] or time(h["later_recorded_at_utc"]) >= start
        ):
            raise ValueError("late or changed historical forecast")
        league, e = p["league"], p["provider_event_id"]
        before = original[league][e]
        now = current[league].get(e)
        if identity(before)[0] != start:
            raise ValueError("original kickoff mismatch")
        final = None
        status = "missing_provider"
        if now:
            if identity(now) != identity(before):
                raise ValueError("provider ordered identity mismatch")
            final = score(now)
            status = "provider_final_unconfirmed" if final is not None else "pending"
        if final is not None and captured[league] <= start:
            raise ValueError("final capture predates start")
        if k in independent:
            o = independent[k]
            if (o["home"], o["away"], o["start_utc"]) != (
                p["home"],
                p["away"],
                p["start_utc"],
            ):
                raise ValueError("independent ordered identity mismatch")
            if (
                urlparse(o["url"]).hostname
                not in {"www.efl.com", "www.premierleague.com"}
                or not o["url"].startswith("https://")
                or time(o["observed_at_utc"]) <= start
                or o["status"] != "FT"
            ):
                raise ValueError("invalid independent source evidence")
            evidence = current_dir / Path(o["evidence_file"]).name
            if digest(evidence) != o["sha256"]:
                raise ValueError("independent evidence hash mismatch")
            source = evidence.read_text(encoding="utf8")
            check_official_row(source, o)
            if final is None or final != tuple(o["score"]):
                raise ValueError("independent final mismatch")
            status = "verified"
        row = dict(
            event_id=k,
            league=league,
            provider_event_id=e,
            start_utc=p["start_utc"],
            home=p["home"],
            away=p["away"],
            status=status,
            final=final,
        )
        if status == "verified":
            row.update(
                outcome="home"
                if final[0] > final[1]
                else "away"
                if final[0] < final[1]
                else "draw",
                reference=p["reference"],
                early_market=p["market"],
                early_blend=p["fixed_blend"],
                later_market=q["market"],
                later_blend=q["fixed_blend"],
                later_history=h.get("later"),
            )
        rows.append(row)
    ready = all(x["status"] == "verified" for x in rows)
    result = {
        "complete": ready,
        "counts": {
            k: sum(x["status"] == k for x in rows)
            for k in (
                "verified",
                "provider_final_unconfirmed",
                "pending",
                "missing_provider",
            )
        },
        "rows": rows,
        "metrics": None,
        "source_sha256": {
            slug: digest(current_dir / f"{slug}.json") for slug in LEAGUES.values()
        },
    }
    if ready:
        result["metrics"] = {}
        for scope in ("all", *LEAGUES):
            subset = [x for x in rows if scope == "all" or x["league"] == scope]
            result["metrics"][scope] = {
                f: metrics(subset, f)
                for f in (
                    "reference",
                    "early_market",
                    "early_blend",
                    "later_market",
                    "later_blend",
                )
            }
            same = [x for x in subset if x["later_history"] is not None]
            result["metrics"][scope]["history_same_cohort"] = {
                f: metrics(same, f) for f in ("reference", "later_history")
            }
    return result


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    for arg in ("early", "market", "history", "original_dir", "current_dir", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--official", type=Path)
    a = cli.parse_args()
    result = audit(
        a.early, a.market, a.history, a.original_dir, a.current_dir, a.official
    )
    a.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
    print(
        result["counts"],
        "metrics withheld" if not result["complete"] else "verified full cohort",
    )
