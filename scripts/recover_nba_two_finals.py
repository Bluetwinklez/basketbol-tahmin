"""Offline exact-ID settlement for two already frozen Dec 16 NBA fixtures."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from bbtahmin.daily import record_path
from bbtahmin.prospective import settle
from bbtahmin.quality import timestamp
from bbtahmin.veri.nba_schedule import parse_espn

GAMES = {"401910121": ("0022600372", "cle-vs-orl"), "401910123": ("0022600374", "sas-vs-tor")}
ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261216"


def merge(final, page, official_id, url, fixture, freeze, captured):
    game, header = page["game"], page["blueprintReport"]["game_header"]
    if any(g["gameId"] != official_id or g["gameStatus"] != 3 for g in (game, header)):
        raise ValueError("Official NBA ID or final status mismatch")
    for side in ("home", "away"):
        team = game[f"{side}Team"]
        if (team["teamTricode"] != final[side] or final[side] != fixture[side]
                or team["score"] != final[f"{side}_score"]):
            raise ValueError("NBA/ESPN/frozen ordered teams or score disagree")
    scheduled = timestamp(game["gameTimeUTC"])
    if not scheduled == timestamp(final["start_utc"]) == timestamp(fixture["start_utc"]):
        raise ValueError("NBA/ESPN/frozen scheduled clocks disagree")
    actual = timestamp(header["actualStartTimeUTC"])
    end = timestamp(header["actualEndTimeUTC"])
    if not timestamp(freeze) < scheduled <= actual < end <= timestamp(captured):
        raise ValueError("Official actual start/end sequence is not pregame-safe")
    return dict(final, start_utc=actual.isoformat(), source_url=url,
                official_id=official_id, actual_end_utc=end.isoformat(),
                scheduled_tip_utc=scheduled.isoformat())


def run(root, evidence, captured):
    def digest(raw):
        return hashlib.sha256(raw).hexdigest()

    captured = timestamp(captured).isoformat()
    espn = (evidence / "espn.json").read_bytes()
    _, finals = parse_espn(json.loads(espn), captured, ESPN)
    finals = {r["event_id"]: r for r in finals}
    results, inputs, batches = [], {ESPN: digest(espn)}, []
    for event_id, (official_id, pair) in GAMES.items():
        url = f"https://www.nba.com/game/{pair}-{official_id}/box-score"
        raw = (evidence / f"{pair}-{official_id}.html").read_bytes()
        inputs[url] = digest(raw)
        embedded = re.findall(rb'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>', raw, re.S)
        if len(embedded) != 1:
            raise ValueError("Expected one embedded NBA game payload")
        page = json.loads(embedded[0])["props"]["pageProps"]
        path = record_path(root / "data/basketball_ledger", {"league": "NBA", "event_id": event_id})
        record = json.loads(path.read_bytes())
        item, = record["forecasts"]
        fixture = item["fixture"]
        if (fixture["league"], fixture["event_id"]) != ("NBA", event_id):
            raise ValueError("Frozen fixture ID mismatch")
        verified = merge(finals[event_id], page, official_id, url,
                         fixture, record["recorded_at_utc"], captured)
        check = settle(record, [verified], now=captured)
        batches.append(dict(record=path.relative_to(root).as_posix(), **check))
        results.append(verified)
    return dict(spec="daily-research-v1", checked_at_utc=captured, settlements=batches,
                sources={"NBA": {"status": "two independently corroborated finals", "sha256": inputs}},
                official_results=results,
                note="Settlement only; old primary ledger forecasts, not the unrecorded #166 experiment.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd())
    cli.add_argument("--evidence", type=Path, required=True)
    cli.add_argument("--captured", required=True)
    args = cli.parse_args()
    print(json.dumps(run(args.root, args.evidence, args.captured), indent=2, allow_nan=False))
