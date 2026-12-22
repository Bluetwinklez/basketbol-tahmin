"""Check the ten preregistered Dec 21 NBA pairs against saved public evidence."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import log
from pathlib import Path
import re

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PRIOR = "809e10af269c47dcc415d8fc1c26ff568028b48be3956c82fee82bf73e0050c2"
SLATE = {str(401910159 + i): str(410 + i) for i in range(10)}
# Ledger codes with non-identical publisher codes: validate both stable IDs.
ALIASES = {
    "CHO": ("CHA", "CHA", 1610612766, "30"),
    "NYK": ("NYK", "NY", 1610612752, "18"),
    "BRK": ("BKN", "BKN", 1610612751, "17"),
    "PHO": ("PHX", "PHX", 1610612756, "21"),
    "NOP": ("NOP", "NO", 1610612740, "3"),
    "SAS": ("SAS", "SA", 1610612759, "24"),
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
    sides = {row["homeAway"]: row for row in event["competitors"]}
    if len(event["competitors"]) != 2 or set(sides) != {"home", "away"}:
        raise ValueError("ESPN ordered sides mismatch")
    expected = {}
    for side in ("home", "away"):
        code = pair[side]
        espn_team = sides[side]["team"]
        nba_team = header[side + "Team"]
        nba_code, espn_code, nba_team_id, espn_team_id = ALIASES.get(
            code, (code, code, nba_team["teamId"], str(espn_team["id"]))
        )
        if (nba_team["teamId"] != nba_team_id or str(espn_team["id"]) != espn_team_id
                or espn_team["abbreviation"] != espn_code):
            raise ValueError("Publisher team identity mismatch")
        expected[side] = nba_code
    score = official_score(header, expected)
    if [int(sides[side]["score"]) for side in ("home", "away")] != score:
        raise ValueError("ESPN final score mismatch")
    first, last = espn["plays"][0], espn["plays"][-1]
    espn_times = [first["wallclock"], last["wallclock"]]
    if (first["type"]["text"] != "Jumpball" or first["period"]["number"] != 1
            or last["type"]["text"] != "End Game" or last["period"]["number"] != header["period"]
            or [last["homeScore"], last["awayScore"]] != score
            or not scheduled <= utc(espn_times[0]) < utc(espn_times[1]) <= utc(captured)):
        raise ValueError("ESPN exact play clock or score mismatch")
    times = nba_action_times(actions["actions"], header["period"], score)
    result = dict(nba_actions_with_exact_utc=sum(bool(a.get("timeActual")) for a in actions["actions"]),
                  score=score, periods=header["period"], espn_actual_utc=espn_times,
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
    for event_id, number in SLATE.items():
        nba_id = f"0022600{number}"
        suffix = event_id[-3:]
        nba_html = (folder / f"official-{number}.html").read_bytes()
        espn_bytes = (folder / f"espn-{suffix}.json").read_bytes()
        payload = re.search(rb'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', nba_html)
        nba = json.loads(payload[1])["props"]["pageProps"]
        captured = (folder / f"official-{number}.utc").read_text(encoding="utf8").strip()
        espn_captured = (folder / f"espn-{suffix}.utc").read_text(encoding="utf8").strip()
        result = reviewed(rows[event_id], nba, json.loads(espn_bytes), nba_id,
                          min((captured, espn_captured), key=utc))
        result.update(rows[event_id], nba_source=f"https://www.nba.com/game/{nba_id}/play-by-play",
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
        old = prior["epoch"][arm]
        total = old["n"] + now["n"]
        if not now["n"]:
            progress[arm] = old.copy()
            continue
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
