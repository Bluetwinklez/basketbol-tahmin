"""Freeze a statistical comparator on the full Dec 26 England slate, never publish to production."""

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from bbtahmin.football.daily import digest

BASE = "03dc8c3848649097898a5d827d3e0f7364685f9a"
DAY = "2026-12-26"
LEAGUES = {"EN1": "eng.1", "EN2": "eng.2"}
CLASSES = ("home", "draw", "away")
PROVIDER = "100"
ENDPOINT = "https://site.api.espn.com/apis/site/v2/sports/soccer/{}/scoreboard?dates=20261226"


def instant(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() != timedelta(0):
        raise ValueError("Expected a UTC clock")
    return result


def decimal_weights(odds):
    if not isinstance(odds, str) or not re.fullmatch(r"[+-][0-9]+", odds):
        raise ValueError("Invalid American price")
    value = int(odds)
    if abs(value) < 100:
        raise ValueError("Invalid American price")
    return 100 / (100 + value) if value > 0 else -value / (100 - value)


def normalized(values):
    total = sum(values)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("Invalid probability sum")
    return dict(zip(CLASSES, (v / total for v in values), strict=True))


def probabilities(competition):
    matches = [o for o in competition.get("odds", []) if o.get("provider", {}).get("id") == PROVIDER]
    if len(matches) != 1 or matches[0]["provider"].get("name") != "DraftKings":
        raise ValueError("Absent or ambiguous provider")
    row = matches[0]
    matrix = row["moneyline"]
    if matrix.get("displayName") != "Moneyline" or not all(k in matrix for k in CLASSES):
        raise ValueError("Not a complete three-way market")
    captured = {side: matrix[side]["close"]["odds"] for side in CLASSES}
    cross = row.get("drawOdds", {}).get("moneyLine")
    if type(cross) is not int or int(captured["draw"]) != cross:
        raise ValueError("Draw field mismatch")
    # 'close' is the provider field name, not proof of final closing odds.
    return normalized([decimal_weights(captured[k]) for k in CLASSES])


def pair(reference, event, slug, observed):
    f = reference["fixture"]
    source = f["independent_fixture"]
    if reference["status"] != "pending" or reference.get("fixture_review"):
        raise ValueError("Not an eligible pending reference")
    if LEAGUES.get(f["league"]) != slug or f["date"] != DAY:
        raise ValueError("Incorrect reference league or day")
    candidates = event["competitions"]
    if len(candidates) != 1:
        raise ValueError("Ambiguous competition")
    c = candidates[0]
    event_id = source["provider_event_id"]
    kickoff = instant(f["verified_start_utc"])
    if (event["id"] != event_id or c["id"] != event_id
            or instant(event["date"]) != kickoff or instant(c["date"]) != kickoff
            or instant(source["start_utc"]) != kickoff):
        raise ValueError("Fixture or kickoff mismatch")
    status = c["status"]["type"]
    if (status["state"], status["name"], status["completed"]) != ("pre", "STATUS_SCHEDULED", False):
        raise ValueError("Not a pregame observation")
    teams = c["competitors"]
    if len(teams) != 2 or {x["homeAway"] for x in teams} != {"home", "away"}:
        raise ValueError("Invalid competitors")
    for t in teams:
        side = t["homeAway"]
        if t["id"] != source[f"provider_{side}_id"] or t["team"]["id"] != t["id"]:
            raise ValueError("Ordered team ID mismatch")
    if not instant(reference["recorded_at_utc"]) < observed < kickoff:
        raise ValueError("Invalid observation timing")
    base = reference["prediction"]["probabilities"]
    if (set(base) != set(CLASSES) or any(type(v) not in (int, float) or not 0 < v < 1 for v in base.values())
            or not math.isclose(sum(base.values()), 1, abs_tol=1e-8)):
        raise ValueError("Invalid reference probabilities")
    market = probabilities(c)
    # Existing scorecard weight, fixed independently of this slate; not tuned here.
    blend = normalized([base[k] ** .1 * market[k] ** .9 for k in CLASSES])
    return dict(event_id=f["event_id"], provider_event_id=event_id, league=f["league"],
                start_utc=kickoff.isoformat(), reference_recorded_at_utc=reference["recorded_at_utc"],
                observed_at_utc=observed.isoformat(), provider_id=PROVIDER,
                home=f["home_name"], away=f["away_name"], reference=base, market=market, fixed_blend=blend)


def run(root, captures):
    raw = (root / "data/football_ledger/latest.json").read_bytes()
    rows = [r for r in json.loads(raw)["forecasts"]
            if r["fixture"]["league"] in LEAGUES and r["fixture"]["date"] == DAY]
    expected = Counter({"EN1": 7, "EN2": 12})
    if Counter(r["fixture"]["league"] for r in rows) != expected:
        raise ValueError("Unexpected slate size")
    sources, pairs = {}, []
    for league, slug in LEAGUES.items():
        body = (captures / f"{slug}.json").read_bytes()
        observed = instant((captures / f"{slug}.utc").read_text(encoding="utf8").strip())
        data = json.loads(body)
        if len(data["leagues"]) != 1 or data["leagues"][0]["slug"] != slug:
            raise ValueError("Unexpected source competition")
        events = data["events"]
        ids = [r["fixture"]["independent_fixture"]["provider_event_id"]
               for r in rows if r["fixture"]["league"] == league]
        if len(set(ids)) != expected[league] or len(events) != len(ids) or set(ids) != {e["id"] for e in events}:
            raise ValueError("Incomplete, extra or duplicate slate")
        lookup = {e["id"]: e for e in events}
        for r in rows:
            if r["fixture"]["league"] != league:
                continue
            path = root / "data/football_ledger/forecasts" / (r["fixture"]["event_id"] + ".json")
            frozen = json.loads(path.read_bytes())
            checksum = frozen.pop("payload_sha256")
            if digest(frozen) != checksum or any(frozen[k] != r[k] for k in ("fixture", "recorded_at_utc", "prediction")):
                raise ValueError("Reference checksum or report disagreement")
            result = pair(r, lookup[r["fixture"]["independent_fixture"]["provider_event_id"]], slug, observed)
            pairs.append(dict(result, reference_payload_sha256=checksum))
        sources[league] = dict(url=ENDPOINT.format(slug), observed_at_utc=observed.isoformat(),
                               sha256=hashlib.sha256(body).hexdigest())
    times = [instant(s["observed_at_utc"]) for s in sources.values()]
    if max(times) - min(times) > timedelta(minutes=5):
        raise ValueError("Slate captures too far apart")
    def picks(row, field):
        return max(CLASSES, key=row[field].__getitem__)

    return dict(base_commit=BASE, status="pregame_research_only", scored=0, coverage=dict(expected),
                source_evidence=sources, ledger_sha256=hashlib.sha256(raw).hexdigest(),
                market_changed_picks=sum(picks(r, "reference") != picks(r, "market") for r in pairs),
                blend_changed_picks=sum(picks(r, "reference") != picks(r, "fixed_blend") for r in pairs),
                pairs=sorted(pairs, key=lambda r: (r["start_utc"], r["provider_event_id"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("captures", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.captures), indent=2, allow_nan=False, sort_keys=True))
