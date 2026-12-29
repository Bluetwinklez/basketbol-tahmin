"""Score the complete December 22 EuroLeague slice of frozen venue pairs."""
import argparse
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

DAY = "2026-12-22"
CODES = tuple(range(181, 186))
DIGEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
ANCHOR = datetime.fromisoformat("2026-12-17T04:55:24Z")


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def official_final(pair, game, plays):
    teams = (pair["home"], pair["away"])
    published_teams = (game["local"]["club"]["code"], game["road"]["club"]["code"])
    feed_teams = (plays["CodeTeamA"].strip(), plays["CodeTeamB"].strip())
    if (game["identifier"] != pair["event_id"]
            or "E2026_" + str(game["gameCode"]) != pair["event_id"]
            or game["season"]["code"] != "E2026" or game["round"] != 19
            or teams != published_teams or teams != feed_teams
            or game["played"] is not True or plays["Live"] is not False
            or datetime.fromisoformat(game["utcDate"]) != datetime.fromisoformat(pair["scheduled_tip_utc"])
            or not game["localDate"].startswith(DAY + "T")):
        raise ValueError("Official identity, date, or final status mismatch")
    if (datetime.fromisoformat(pair["reference_frozen_at"]) > ANCHOR
            or ANCHOR >= datetime.fromisoformat(DAY + "T00:00:00+03:00")):
        raise ValueError("Missing pregame day-bound chronology")
    h, a = sides = (game["local"], game["road"])
    scores = [h["score"], a["score"]]
    quarters = [[s["partials"][f"partials{i}"] for i in range(1, 5)] for s in sides]
    if (plays["ActualQuarter"] != 4 or plays["ExtraTime"]
            or any(s["partials"]["extraPeriods"] for s in sides)
            or any(type(p) is not int or p < 0 for q in quarters for p in q)
            or scores != [sum(q) for q in quarters]
            or min(scores) <= 0 or scores[0] == scores[1]):
        raise ValueError("Invalid regulation total")
    q4 = plays["ForthQuarter"]
    last = [e for e in q4 if e["POINTS_A"] is not None and e["POINTS_B"] is not None]
    if (plays["FirstQuarter"][0]["PLAYTYPE"] != "BP" or not q4
            or q4[-1]["PLAYTYPE"] != "EG" or not last
            or [last[-1]["POINTS_A"], last[-1]["POINTS_B"]] != scores):
        raise ValueError("Play-by-play is not an agreeing final")
    return scores, quarters


def metrics(rows, key):
    ps = [(r[key], int(r["score"][0] > r["score"][1])) for r in rows]
    n = len(ps)
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p, _ in ps):
        raise ValueError("Invalid frozen probability")
    correct = sum((p >= .5) == y for p, y in ps)
    return dict(n=n, correct=correct, accuracy=correct / n,
                brier=sum((p-y)**2 for p,y in ps)/n,
                log_loss=-sum(math.log(max(p if y else 1-p, 1e-15)) for p,y in ps)/n)


def run(manifest, games, load_plays):
    content = dict(manifest)
    if content.pop("payload_sha256") != DIGEST or digest(content) != DIGEST:
        raise ValueError("Changed preregistered census")
    subset = [r for r in content["rows"] if r["league"] == "E" and r["scheduled_tip_utc"].startswith(DAY)]
    if sorted(r["event_id"] for r in subset) != [f"E2026_{n}" for n in CODES]:
        raise ValueError("Not the complete predeclared EuroLeague matchday slice")
    out = []
    for row in sorted(subset, key=lambda x: x["event_id"]):
        n = int(row["event_id"].split("_")[1])
        official = [g for g in games if g["gameCode"] == n]
        if len(official) != 1:
            raise ValueError("Ambiguous official game code")
        score, quarters = official_final(row, official[0], load_plays(n))
        out.append(dict(row, score=score, quarters=quarters,
                        plays_url=f"https://live.euroleague.net/api/PlaybyPlay?gamecode={n}&seasoncode=E2026"))
    return dict(spec="euroleague-venue-pair-date-bound-v1", pair_manifest_sha256=DIGEST,
                anchor_utc=ANCHOR.isoformat(), date=DAY, chronology="official local day only, not actual tip",
                research_only=True, rows=out, reference=metrics(out, "reference_home"),
                candidate=metrics(out, "candidate_home"))


BASE = "a98bfcd4f39ca2c8030055121c114f49ed04758c"
PRIOR = "4c435e06b3d850bcc6e167137bd0d71f003e39e239c32e74b5982fbc8d1b91b7"
LEDGER = "data/basketball_ledger/check_20261222T223915686091Z.json"


def require_settlement(ledger, row):
    found = [g for b in ledger["settlements"] if b["forecast_sha256"] == row["reference_sha256"]
             for g in b["games"] if g["event_id"] == row["event_id"]]
    if (len(found) != 1 or found[0]["status"] != "final"
            or [found[0]["actual_home"], found[0]["actual_away"]] != row["score"]
            or any(found[0][s] != row[s] for s in ("home", "away"))):
        raise ValueError("Missing or conflicting frozen production settlement")
    return found[0]["captured_at"]


def extend(prior, added):
    if prior["n"] != 35 or added["n"] != 5:
        raise ValueError("Unexpected cohort coverage")
    return dict(n=40, correct=prior["correct"] + added["correct"],
                **{k: (35 * prior[k] + 5 * added[k]) / 40 for k in ("brier", "log_loss")})


def replay(root, path):
    def capture(name):
        raw = (path / f"{name}.json").read_bytes()
        at = (path / f"{name}.utc").read_text(encoding="utf-8").strip()
        if datetime.fromisoformat(at).utcoffset() is None:
            raise ValueError("Capture without timezone")
        return json.loads(raw), dict(sha256=hashlib.sha256(raw).hexdigest(), captured_utc=at)

    board, board_meta = capture("euro")
    plays = {n: capture(f"p{n}") for n in CODES}
    p = run(json.loads((path / "pairs.json").read_bytes()), board["data"], lambda n: plays[n][0])
    ledger_body = (root / LEDGER).read_bytes()
    ledger = json.loads(ledger_body)
    prior_body = (path / "prior.json").read_bytes()
    if hashlib.sha256(prior_body).hexdigest() != PRIOR:
        raise ValueError("Wrong prior research report")
    prior = json.loads(prior_body)
    for row, n in zip(p["rows"], CODES, strict=True):
        when = require_settlement(ledger, row)
        p_at = datetime.fromisoformat(plays[n][1]["captured_utc"])
        b_at = datetime.fromisoformat(board_meta["captured_utc"])
        if not datetime.fromisoformat(row["scheduled_tip_utc"]) < datetime.fromisoformat(when) <= min(p_at, b_at):
            raise ValueError("No valid capture chronology")
        row.update(plays[n][1], production_already_scored_at=when)
    return dict(p, main=BASE, prior_sha256=PRIOR, n_registered=114,
                ledger_sha256=hashlib.sha256(ledger_body).hexdigest(), board=board_meta,
                epoch={a: extend(prior["epoch"][a], p[a]) for a in ("reference", "candidate")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("official_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.repo, args.official_dir), indent=2, sort_keys=True, allow_nan=False))
