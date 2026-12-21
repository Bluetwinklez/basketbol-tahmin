"""Read-only match-day replay of the preregistered ABA venue pairs."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

DAY = "2026-12-21"
ANCHOR = datetime.fromisoformat("2026-12-17T04:55:28Z")
CET = timezone(timedelta(hours=1))
DIGEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
EVENT = "ABA_2026_120"
IDS = {EVENT: ("ILI", "SCD", "92", "74")}
PRIOR_DIGEST = "845dedf881ae2650ad7bcd2a303e3d41691a30e0ada04352822368a8b2f76de5"
BASE = "7f0151da952cdf27a327ee2f05e3a3d1cbfca246"
LEDGER = "data/basketball_ledger/check_20261221T160253693310Z.json"


def one(pattern, text):
    rows = re.findall(pattern, text, re.DOTALL)
    if len(rows) != 1:
        raise ValueError("Missing or ambiguous match field")
    return rows[0]


def final(pair, body):
    home, away, home_id, away_id = IDS[pair["event_id"]]
    url = one(r'<link rel="canonical" href="([^"]+)"', body)
    post = one(r'<!-- POST MATCH -->(.*?)<!-- END OF POST MATCH -->', body)
    if (url != pair["fixture_source"] or (pair["home"], pair["away"]) != (f"ABA_{home}", f"ABA_{away}")
            or "Season 2026/27" not in post):
        raise ValueError("Official fixture identity mismatch")
    team_ids = tuple(re.findall(r'<span class="club"><a href="/team/(\d+)/26/1/0/', post))
    if team_ids != (home_id, away_id):
        raise ValueError("Official ordered clubs do not match")
    clock = one(r'<div class="col-sm-6 dateAndVenue_container">\s*Monday, (21\.12\.2026 \d\d:\d\d) CET', post)
    tip = datetime.strptime(clock, "%d.%m.%Y %H:%M").replace(tzinfo=CET)
    if (tip != datetime.fromisoformat(pair["scheduled_tip_utc"])
            or datetime.fromisoformat(pair["reference_frozen_at"]) > ANCHOR
            or ANCHOR >= tip.replace(hour=0, minute=0)):
        raise ValueError("Chronology or official scheduled time mismatch")
    score = tuple(map(int, one(r'<td class="gameScore">\s*(\d+)\s*:\s*(\d+)\s*</td>', post)))
    table = one(r'<table id="match_cetrtine_rezultat"[^>]*>(.*?)</table>', post)
    quarters = [tuple(map(int, q)) for q in re.findall(r'<td>\s*(\d+)\s*:\s*(\d+)\s*</td>', table)]
    tables = re.findall(r'<table id="playbyplay-res"[^>]*>(.*?)</table>', body, re.DOTALL)
    complete = [t for t in tables if "game finished" in t]
    if len(complete) != 1:
        raise ValueError("Missing or ambiguous terminal play-by-play table")
    play = complete[0]
    terminal = one(r'game finished</td></tr><tr><td></td><td></td><td>end of 4\. quarter</td></tr>(.*)', play)
    last = re.search(r'<td class="td-rezultat">\s*(\d+)\s*:\s*(\d+)\s*</td>', terminal)
    if (len(quarters) != 4 or re.findall(r'<strong>([^<]+)</strong>', table) != ["Q1","Q2","Q3","Q4"]
            or not last or tuple(map(int, last.groups())) != score
            or tuple(map(sum, zip(*quarters, strict=True))) != score
            or min(score) <= 0 or score[0] == score[1]):
        raise ValueError("Official score streams do not agree")
    return score, quarters


def metrics(rows, key):
    ps = [(r[key], r["score"][0] > r["score"][1]) for r in rows]
    n = len(ps)
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p, _ in ps):
        raise ValueError("Invalid frozen probability")
    correct = sum((p >= .5) == y for p, y in ps)
    return dict(n=n, correct=correct, accuracy=correct/n, brier=sum((p-y)**2 for p,y in ps)/n,
                log_loss=-sum(math.log(max(p if y else 1-p, 1e-15)) for p,y in ps)/n)


def exact_ledger_status(batches, row):
    matches = [
        g for batch in batches if batch["forecast_sha256"] == row["reference_sha256"]
        for g in batch["games"] if g["event_id"] == row["event_id"]
    ]
    if (len(matches) != 1 or any(matches[0][k] != row[k] for k in ("home", "away"))
            or matches[0]["status"] != "pending"):
        raise ValueError("Exact pending ledger identity not established")
    return "pending"


def extend(previous, current):
    if previous["n"] != 31 or current["n"] != 1:
        raise ValueError("Unexpected checkpoint population")
    return {
        "n": 32, "correct": previous["correct"] + current["correct"],
        **{k: (31 * previous[k] + current[k]) / 32 for k in ("brier", "log_loss")},
    }


def run(manifest, raw, capture, prior_bytes, ledger_bytes):
    if hashlib.sha256(prior_bytes).hexdigest() != PRIOR_DIGEST:
        raise ValueError("Previous exact checkpoint mismatch")
    prior = json.loads(prior_bytes)
    content = dict(manifest)
    claimed = content.pop("payload_sha256")
    data = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if claimed != DIGEST or hashlib.sha256(data.encode()).hexdigest() != DIGEST:
        raise ValueError("Changed preregistered census")
    subset = [r for r in content["rows"] if r["league"] == "ABA" and r["scheduled_tip_utc"].startswith(DAY)]
    if [r["event_id"] for r in subset] != [EVENT]:
        raise ValueError("Not the complete ABA match-day slice")
    pair, = subset
    ledger_status = exact_ledger_status(json.loads(ledger_bytes)["settlements"], pair)
    score, quarters = final(pair, raw.decode())
    tip = datetime.fromisoformat(pair["scheduled_tip_utc"])
    capture_time = datetime.fromisoformat(capture)
    if capture_time.utcoffset() != timedelta(0) or capture_time <= tip:
        raise ValueError("Capture is not after scheduled tip")
    row = dict(pair, score=score, quarters_home_away=quarters, captured_utc=capture,
               source_sha256=hashlib.sha256(raw).hexdigest())
    arms = ("reference", "candidate")
    added = {arm: metrics([row], arm + "_home") for arm in arms}
    return dict(
        research_only=True, main=BASE, main_status=ledger_status, n_registered=len(content["rows"]),
        exact_actual_tip_and_end_not_asserted=True, date=DAY, manifest_sha256=DIGEST,
        match=row, single=added, earlier_report_sha256=PRIOR_DIGEST,
        ledger_sha256=hashlib.sha256(ledger_bytes).hexdigest(),
        epoch={arm: extend(prior["epoch"][arm], added[arm]) for arm in arms},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("capture_dir", type=Path)
    args = parser.parse_args()
    f = args.capture_dir
    print(json.dumps(run(json.loads((f / "pairs.json").read_bytes()), (f / "120.html").read_bytes(),
                         (f / "120.utc").read_text(encoding="utf-8").strip(),
                         (f / "prior.json").read_bytes(), (args.repo / LEDGER).read_bytes()),
                     indent=2, sort_keys=True, allow_nan=False))
