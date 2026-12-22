"""Read-only match-day replay of the preregistered ABA venue pairs."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

DAY = "2026-12-20"
ANCHOR = datetime.fromisoformat("2026-12-17T04:55:28Z")
CET = timezone(timedelta(hours=1))
DIGEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
IDS = {
    "ABA_2026_111": ("CZV", "FMP", "18", "17"),
    "ABA_2026_116": ("MEG", "PAR", "33", "22"),
    "ABA_2026_117": ("VIE", "DUB", "101", "95"),
    "ABA_2026_118": ("ZAD", "CLU", "3", "100"),
}
PREVIOUSLY_SCORED = {"ABA_2026_111"}
PRIOR_DIGEST = "48ce2d0925e1f05f623a6194b71f26ade76efadf39d864a0c3d3846e43069dc3"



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
    clock = one(r'<div class="col-sm-6 dateAndVenue_container">\s*Sunday, (20\.12\.2026 \d\d:\d\d) CET', post)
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


def run(manifest, load, captured, prior_bytes):
    if hashlib.sha256(prior_bytes).hexdigest() != PRIOR_DIGEST:
        raise ValueError("Previous exact checkpoint mismatch")
    prior = json.loads(prior_bytes)
    content = dict(manifest)
    claimed = content.pop("payload_sha256")
    data = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if claimed != DIGEST or hashlib.sha256(data.encode()).hexdigest() != DIGEST:
        raise ValueError("Changed preregistered census")
    subset = [r for r in content["rows"] if r["league"] == "ABA" and r["scheduled_tip_utc"].startswith(DAY)]
    if sorted(r["event_id"] for r in subset) != sorted(IDS):
        raise ValueError("Not the complete ABA match-day slice")
    rows = []
    for row in sorted(subset, key=lambda x: x["event_id"]):
        raw = load(row["event_id"].split("_")[-1])
        score, quarters = final(row, raw.decode())
        capture = captured(row["event_id"].split("_")[-1])
        capture_dt = datetime.fromisoformat(capture)
        if capture_dt <= datetime.fromisoformat(row["scheduled_tip_utc"]):
            raise ValueError("Capture is not after scheduled tip")
        rows.append(dict(row, score=score, quarters_home_away=quarters, captured_utc=capture,
                         source_sha256=hashlib.sha256(raw).hexdigest()))
    new = [r for r in rows if r["event_id"] not in PREVIOUSLY_SCORED]
    old = next(r for r in rows if r["event_id"] == prior["row"]["event_id"])
    if old["event_id"] not in PREVIOUSLY_SCORED or list(old["score"]) != prior["row"]["score"]:
        raise ValueError("Previously settled game changed")
    added = {arm: metrics(new, arm + "_home") for arm in ("reference", "candidate")}
    epoch = {arm: extend(prior["model"][arm]["epoch"], add) for arm, add in added.items()}
    return dict(research_only=True, exact_actual_tip_not_asserted=True, date=DAY, manifest_sha256=DIGEST,
                rows=rows, previously_scored=sorted(PREVIOUSLY_SCORED),
                earlier_report_sha256=PRIOR_DIGEST, new_rows=added, epoch=epoch)


def extend(previous, added):
    n = previous["n"] + added["n"]
    correct = previous["correct"] + added["correct"]
    return dict(n=n, correct=correct, accuracy=correct/n, **{
        k: (previous[k]*previous["n"] + added[k]*added["n"])/n for k in ("brier", "log_loss")
    })


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("capture_dir", type=Path)
    p.add_argument("prior_report", type=Path)
    a = p.parse_args()
    print(json.dumps(run(json.loads(a.manifest.read_bytes()),
                         lambda n: (a.capture_dir / f"{n}.html").read_bytes(),
                         lambda n: (a.capture_dir / f"{n}.utc").read_text(encoding="utf-8").strip(),
                         a.prior_report.read_bytes()),
                     indent=2, sort_keys=True, allow_nan=False))
