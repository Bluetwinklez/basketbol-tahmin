"""Check the four preregistered Dec 19 NBA pairs against saved public evidence."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import log
from pathlib import Path
import re

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PRIOR = "0c29766f1648e1592f70a0dda6e1865c95d69355781895403bdc70bc58e7dcad"
SLATE = {
    "401910145": "por-vs-cha-0022600396",
    "401910146": "orl-vs-atl-0022600397",
    "401910147": "chi-vs-dal-0022600398",
    "401910148": "lal-vs-den-0022600399",
}


def utc(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() is None:
        raise ValueError("Timestamp offset required")
    return stamp


def seconds(value):
    return utc(value).replace(microsecond=0)


def nba_action_times(actions, period, score):
    """Use explicit NBA actual timestamps, not rounded wall-time labels."""
    if not actions or any(not row.get("timeActual") for row in (actions[0], actions[-1])):
        return None
    first, last = actions[0], actions[-1]
    tips = [a for a in actions if a.get("actionType", "").lower() == "jumpball" and a["period"] == 1]
    if ((first["actionType"], first["subType"], first["period"], first["clock"])
            != ("period", "start", 1, "PT12M00.00S")
            or (last["actionType"], last["subType"], last["period"], last["clock"])
            != ("game", "end", period, "PT00M00.00S")
            or [int(last["scoreHome"]), int(last["scoreAway"])] != score
            or not tips or not tips[0].get("timeActual")):
        raise ValueError("Official action markers do not establish tip and terminal score")
    start, tip, end = (utc(row["timeActual"]) for row in (first, tips[0], last))
    if not start <= tip < end or seconds(first["timeActual"]) != seconds(tips[0]["timeActual"]):
        raise ValueError("Ambiguous tip or end chronology")
    return tips[0]["timeActual"], last["timeActual"]


def official_score(header, expected):
    end = header["period"]
    if (header["gameStatus"] != 3 or header["gameClock"] != "PT00M00.00S"
            or end < 4 or header["gameStatusText"] != ("Final" if end == 4 else "Final/OT")):
        raise ValueError("Nonterminal NBA header")
    points = []
    for side in ("home", "away"):
        team = header[side + "Team"]
        if team["teamTricode"] != expected[side]:
            raise ValueError("Official team mismatch")
        periods = team["periods"]
        if [p["period"] for p in periods] != list(range(1, end + 1)):
            raise ValueError("Noncontiguous periods")
        values = [p["score"] for p in periods]
        if any(type(n) is not int or n < 0 for n in values) or sum(values) != team["score"]:
            raise ValueError("Inconsistent period scoring")
        points.append(values)
    if any(sum(points[0][:p]) != sum(points[1][:p]) for p in range(4, end)):
        raise ValueError("Overtime requires a tie before each extra period")
    final = [sum(values) for values in points]
    if min(final) <= 0 or len(set(final)) != 2:
        raise ValueError("Invalid final score")
    return final


def reviewed(pair, nba, espn, nba_id, captured):
    header, actions = nba["game"], nba["playByPlay"]
    event = espn["header"]["competitions"][0]
    status = event["status"]["type"]
    published = utc("2026-12-17T04:55:24+00:00")
    scheduled = utc(pair["scheduled_tip_utc"])
    if (header["gameId"] != nba_id or actions["gameId"] != nba_id
            or str(event["id"]) != pair["event_id"] or status["completed"] is not True
            or status["name"] != "STATUS_FINAL"
            or utc(header["gameTimeUTC"]) != scheduled or utc(event["date"]) != scheduled
            or not utc(pair["reference_frozen_at"]) < published < scheduled):
        raise ValueError("Cross-source identity, terminal status or publication mismatch")
    expected = dict(pair)
    # The ledger uses CHO; these publishers use CHA. Require both stable Charlotte IDs.
    if (nba_id, pair["event_id"], pair["home"]) == ("0022600396", "401910145", "CHO"):
        if header["homeTeam"]["teamId"] != 1610612766 or not any(
            c["homeAway"] == "home" and str(c["team"]["id"]) == "30" for c in event["competitors"]
        ):
            raise ValueError("Charlotte alias does not match both publisher identities")
        expected["home"] = "CHA"
    score = official_score(header, expected)
    sides = {row["homeAway"]: row for row in event["competitors"]}
    if len(event["competitors"]) != 2 or set(sides) != {"home", "away"} or any(
        sides[side]["team"]["abbreviation"] != expected[side] or int(sides[side]["score"]) != value
        for side, value in zip(("home", "away"), score, strict=True)
    ):
        raise ValueError("ESPN score or team mismatch")
    first, last = espn["plays"][0], espn["plays"][-1]
    espn_times = [first["wallclock"], last["wallclock"]]
    if (first["type"]["text"] != "Jumpball" or first["period"]["number"] != 1
            or last["type"]["text"] != "End Game" or last["period"]["number"] != header["period"]
            or [last["homeScore"], last["awayScore"]] != score
            or not scheduled <= utc(espn_times[0]) < utc(espn_times[1]) <= utc(captured)):
        raise ValueError("ESPN exact play clock or score mismatch")
    times = nba_action_times(actions["actions"], header["period"], score)
    result = dict(score=score, periods=header["period"], espn_actual_utc=espn_times,
                  nba_action_actual_utc=times, status="withheld_nba_exact_clock")
    if times is not None:
        if (tuple(map(seconds, times)) != tuple(map(seconds, espn_times))
                or not scheduled <= utc(times[0]) < utc(times[1]) <= utc(captured)):
            raise ValueError("Official exact clocks do not corroborate ESPN")
        result.update(status="paired", actual_home_won=score[0] > score[1])
    return result


def run(folder, manifest_path, prior_path, ledger_path):
    manifest = json.loads(manifest_path.read_bytes())
    checksum = manifest.pop("payload_sha256")
    if checksum != MANIFEST or sha256(json.dumps(
            manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest() != MANIFEST:
        raise ValueError("Unexpected frozen pair manifest")
    rows = {row["event_id"]: row for row in manifest["rows"] if row["league"] == "NBA"}
    prior_body = prior_path.read_bytes()
    prior = json.loads(prior_body)
    if (sha256(prior_body).hexdigest() != PRIOR or prior["manifest_sha256"] != MANIFEST
            or set(SLATE) & {r["event_id"] for r in prior["rows"]}):
        raise ValueError("Prior progress conflict")
    ledger_body = ledger_path.read_bytes()
    ledger = json.loads(ledger_body)
    receipt = []
    for event_id, slug in SLATE.items():
        nba_html = (folder / f"{slug}.play-by-play.html").read_bytes()
        espn_bytes = (folder / f"{event_id}.json").read_bytes()
        payload = re.search(rb'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', nba_html)
        nba = json.loads(payload[1])["props"]["pageProps"]
        captured = (folder / f"{slug}.play-by-play.utc").read_text(encoding="utf8").strip()
        espn_captured = (folder / f"{event_id}.utc").read_text(encoding="utf8").strip()
        result = reviewed(rows[event_id], nba, json.loads(espn_bytes), slug.rsplit("-", 1)[-1],
                          min((captured, espn_captured), key=utc))
        result.update(rows[event_id], nba_source=f"https://www.nba.com/game/{slug}/play-by-play",
                      espn_source=f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={event_id}",
                      nba_capture_utc=captured, espn_capture_utc=espn_captured,
                      nba_sha256=sha256(nba_html).hexdigest(), espn_sha256=sha256(espn_bytes).hexdigest())
        checks = [game for batch in ledger["settlements"] if batch["forecast_sha256"] == result["reference_sha256"]
                  for game in batch["games"] if game["event_id"] == event_id]
        if len(checks) != 1 or checks[0]["status"] != "pending" or any(
            checks[0][side] != result[side] for side in ("home", "away")
        ):
            raise ValueError("Unexpected pinned ledger state or forecast identity")
        result["pinned_ledger_status"] = checks[0]["status"]
        receipt.append(result)
    scored = [row for row in receipt if row["status"] == "paired"]
    stats = {}
    for arm in ("reference", "candidate"):
        c, b, ll = 0, 0., 0.
        for row in scored:
            p, y = row[arm + "_home"], row["actual_home_won"]
            c += (p >= .5) == y
            b += (p - y) ** 2
            ll -= log(p if y else 1 - p)
        n = len(scored)
        stats[arm] = dict(n=n, correct=c, brier=b / n if n else None, log_loss=ll / n if n else None)
    progress = {}
    for arm, now in stats.items():
        old = prior["epoch_progress"][arm]
        total = old["n"] + now["n"]
        progress[arm] = dict(
            n=total, correct=old["correct"] + now["correct"],
            brier=(old["n"] * old["brier"] + now["n"] * (now["brier"] or 0)) / total,
            log_loss=(old["n"] * old["log_loss"] + now["n"] * (now["log_loss"] or 0)) / total,
        )
    return dict(
        manifest_sha256=MANIFEST, source_cohort=len(manifest["rows"]),
        prior_sha256=PRIOR, ledger_sha256=sha256(ledger_body).hexdigest(), research_only=True,
        rows=receipt, scored=len(scored), held=len(receipt)-len(scored), slate=stats, epoch_progress=progress,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("prior", type=Path)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.folder, args.manifest, args.prior, args.ledger), indent=2, allow_nan=False))
