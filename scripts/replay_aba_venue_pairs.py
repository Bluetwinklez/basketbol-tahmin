"""Read-only match-day replay of the preregistered ABA venue pairs."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

DAY = "2026-12-18"
ANCHOR = datetime.fromisoformat("2026-12-17T04:55:28Z")
CET = timezone(timedelta(hours=1))
DIGEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
IDS = {"ABA_2026_114": ("BOR", "CIB", "43", "2"), "ABA_2026_119": ("BOS", "SPA", "1", "91")}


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
    clock = one(r'<div class="col-sm-6 dateAndVenue_container">\s*Friday, (18\.12\.2026 \d\d:\d\d) CET', post)
    tip = datetime.strptime(clock, "%d.%m.%Y %H:%M").replace(tzinfo=CET)
    if (tip != datetime.fromisoformat(pair["scheduled_tip_utc"])
            or datetime.fromisoformat(pair["reference_frozen_at"]) > ANCHOR
            or ANCHOR >= tip.replace(hour=0, minute=0)):
        raise ValueError("Chronology or official scheduled time mismatch")
    score = tuple(map(int, one(r'<td class="gameScore">\s*(\d+)\s*:\s*(\d+)\s*</td>', post)))
    table = one(r'<table id="match_cetrtine_rezultat"[^>]*>(.*?)</table>', post)
    quarters = [tuple(map(int, q)) for q in re.findall(r'<td>\s*(\d+)\s*:\s*(\d+)\s*</td>', table)]
    terminal = one(r'game finished</td><tr><td colspan="3">end of 4\. quarter</td>([^\n]*)', body)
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


def run(manifest, load):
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
        rows.append(dict(row, score=score, quarters_home_away=quarters, source_sha256=hashlib.sha256(raw).hexdigest()))
    return dict(research_only=True, exact_actual_tip_not_asserted=True, date=DAY, manifest_sha256=DIGEST,
                rows=rows, reference=metrics(rows,"reference_home"), candidate=metrics(rows,"candidate_home"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("capture_dir", type=Path)
    a = p.parse_args()
    print(json.dumps(run(json.loads(a.manifest.read_bytes()),
                         lambda n: (a.capture_dir / f"{n}.html").read_bytes()), indent=2, allow_nan=False))
