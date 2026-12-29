"""Settle only the previously frozen two-game 1X2 research benchmark."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
from html import unescape
import json
import math
from pathlib import Path
import re

MANIFEST = "6d19f775e48685c6d6ed318a805b7030f76947acecacaa2f69bf097f0034c9e9"
PUBLISHED = datetime.fromisoformat("2026-12-22T13:50:48Z")
BASE = "0b6db1f049432a82ce529a53afb8119c38c7645a"
CLASSES = ("home", "draw", "away")
FIXTURES = {
    "401885363": ("SC Braga", "Académico", "2994", "21607", 4),
    "401885358": ("Sporting CP", "Estoril Praia", "2250", "12216", 9),
}


def league_score(page, home, away):
    titles = re.findall(r"<title>([^<]+)</title>", page)
    if [unescape(s).strip() for s in titles] != [f"Liga Portugal - {home} - {away}"]:
        raise ValueError("Official match title mismatch")
    if 'class="container-date"><span>ter. 22 dez ' not in page:
        raise ValueError("Official match date missing")
    scores = re.findall(r'<div class="match-item-row-score finished">\s*'
                        r'<div class="match-item-[0-9]+">\s*(\d+)\s*-\s*(\d+)\s*</div>', page)
    if len(scores) != 1:
        raise ValueError("Official score is not uniquely final")
    return [int(v) for v in scores[0]]


def exact_final(payload, fixture, official):
    event_id = fixture["espn_id"]
    h, a, hid, aid, _ = FIXTURES[event_id]
    header = payload["header"]
    match, = header["competitions"]
    status = match["status"]["type"]
    sides = {c["homeAway"]: c for c in match["competitors"]}
    if (header["id"] != event_id or header["league"]["slug"] != "por.1"
            or match["id"] != event_id or status["name"] != "STATUS_FULL_TIME"
            or status["completed"] is not True or status["state"] != "post"
            or datetime.fromisoformat(match["date"]) != datetime.fromisoformat(fixture["scheduled_tip_utc"])
            or len(match["competitors"]) != 2 or set(sides) != {"home", "away"}
            or (sides["home"]["team"]["id"], sides["away"]["team"]["id"]) != (hid, aid)):
        raise ValueError("ESPN fixture is not the exact regulation final")
    score = [int(sides[s]["score"]) for s in ("home", "away")]
    if min(score) < 0 or score != league_score(official, h, a):
        raise ValueError("Final score disagreement")
    return score


def metrics(rows, arm):
    correct, brier, logloss = 0, 0., 0.
    for r in rows:
        p = r[arm]
        if set(p) != set(CLASSES) or not math.isclose(sum(p.values()), 1., abs_tol=1e-12) or any(
                not math.isfinite(v) or not 0 <= v <= 1 for v in p.values()):
            raise ValueError("Invalid preregistered probabilities")
        actual = r["outcome"]
        correct += max(CLASSES, key=p.__getitem__) == actual
        brier += sum((p[k] - (k == actual))**2 for k in CLASSES)
        logloss -= math.log(max(p[actual], 1e-15))
    return dict(n=len(rows), correct=correct, accuracy=correct/len(rows),
                brier=brier/len(rows), log_loss=logloss/len(rows))


def replay(path):
    def capture(name, ext):
        raw = (path / f"{name}.{ext}").read_bytes()
        at = datetime.fromisoformat((path / f"{name}.utc").read_text(encoding="utf-8").strip())
        if at.utcoffset() != timedelta(0):
            raise ValueError("Expected UTC external capture")
        return raw, at

    raw = (path / "frozen.json").read_bytes()
    if sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("Wrong published benchmark bytes")
    prior = json.loads(raw)
    rows = prior["fixtures"]
    if len(rows) != 2 or {r["espn_id"] for r in rows} != set(FIXTURES):
        raise ValueError("Not the complete predeclared cohort")
    source_time = datetime.fromisoformat(prior["capture_utc"])
    for f in rows:
        eid = f["espn_id"]
        espn, eat = capture(f"final-espn-{eid}", "json")
        official, oat = capture(f"final-league-{eid}", "html")
        tip = datetime.fromisoformat(f["scheduled_tip_utc"])
        if not datetime.fromisoformat(f["reference_frozen_at_utc"]) < source_time < PUBLISHED < tip < min(eat, oat):
            raise ValueError("Capture chronology fails")
        score = exact_final(json.loads(espn), f, official.decode("utf-8"))
        f.update(score=score, outcome="home" if score[0] > score[1] else "away" if score[1] > score[0] else "draw",
                 league_url=f"https://www.ligaportugal.pt/match/20262027/ligaportugalbetclic/15/{FIXTURES[eid][-1]}",
                 league_captured_at=oat.isoformat(), league_sha256=sha256(official).hexdigest(),
                 espn_url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/por.1/summary?event={eid}",
                 espn_captured_at=eat.isoformat(), espn_sha256=sha256(espn).hexdigest())

    return dict(base=BASE, research_only=True, distinct_information_horizons=True, frozen_sha256=MANIFEST,
                frozen_published_at=PUBLISHED.isoformat(), frozen_source_captured_at=source_time.isoformat(),
                rows=rows, reference=metrics(rows, "reference_probabilities"),
                published_source_benchmark=metrics(rows, "research_probabilities"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    print(json.dumps(replay(parser.parse_args().capture), indent=2, sort_keys=True, allow_nan=False))
