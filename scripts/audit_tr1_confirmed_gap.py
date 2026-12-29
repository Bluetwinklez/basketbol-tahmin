"""Read-only coverage preview for three TR1 finals already seen at the pinned cutoff."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import isclose, log
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from bbtahmin.football.daily import digest
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, settlement_finals

ZONE = ZoneInfo("Europe/Istanbul")
LABELS = ("home", "draw", "away")
OFFICIAL = {
    "401888218": ("317921", "İSTANBUL BAŞAKŞEHİR FK", "ERZURUMSPOR FK", "tff-board.html"),
    "401888362": ("317923", "GENÇLERBİRLİĞİ", "ARCA ÇORUM FK", "tff-board.html"),
    "401888364": ("317915", "ARCA ÇORUM FK", "AMED SPORTİF FAALİYETLER", "tff15.html"),
}

def tff_result(html, match_id, home, away):
    board = BeautifulSoup(html, "html.parser")
    matches = []
    for tr in board.find_all("tr"):
        a = tr.find("a", href=re.compile(rf"pageId=29&macId={match_id}$"))
        if not a:
            continue
        cells = [x.get_text(" ", strip=True) for x in tr.find_all("td", recursive=False)]
        if len(cells) != 5:
            continue
        matches.append(cells)
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous adult TFF match")
    start, h, score, a, _ = matches[0]
    if (h, a) != (home, away):
        raise ValueError("TFF ordered team mismatch")
    published = re.fullmatch(r"(\d+)\s*-\s*(\d+)", score)
    if not published:
        raise ValueError("TFF result not available")
    return datetime.strptime(start, "%d.%m.%Y %H:%M").replace(tzinfo=ZONE), tuple(map(int, published.groups()))


def eligible(row, observation, cutoff):
    """Strict identity and historical chronology; no pending-by-score-only joins."""
    f = row["fixture"]
    key = f.get("independent_fixture") or {}
    if (not observation or row["status"] != "pending" or row.get("fixture_review")
            or not f.get("verified_start_utc")):
        return False
    freeze, start, seen = map(datetime.fromisoformat, (
        row["recorded_at_utc"], f["verified_start_utc"], observation["captured_at"]))
    return (freeze < start < seen <= cutoff and datetime.fromisoformat(observation["start_utc"]) == start
            and all(observation[k] == f[k] for k in ("event_id", "league", "home", "away"))
            and all(str(key.get(k)) == str(observation[k])
                    for k in ("provider_event_id", "provider_home_id", "provider_away_id")))


def verified_row(row, frozen, observed, league_result):
    raw = dict(frozen)
    checksum = raw.pop("payload_sha256")
    if frozen["spec"] != "football-prospective-v1" or digest(raw) != checksum or any(
        raw[k] != row[k] for k in ("fixture", "prediction", "recorded_at_utc")
    ):
        raise ValueError("Original forecast is not the pinned ledger entry")
    start, score = league_result
    if (score != (observed["home_score"], observed["away_score"])
            or start != datetime.fromisoformat(observed["start_utc"])):
        raise ValueError("TFF does not corroborate the archived exact result")
    p = raw["prediction"]["probabilities"]
    if set(p) != set(LABELS) or any(not 0 <= v <= 1 for v in p.values()) or not isclose(sum(p.values()), 1):
        raise ValueError("Invalid frozen probabilities")
    actual = "draw" if score[0] == score[1] else ("home" if score[0] > score[1] else "away")
    pick = max(LABELS, key=p.__getitem__)
    return dict(event_id=observed["event_id"], provider_id=observed["provider_event_id"], score=score,
                forecast_sha256=checksum, known_at=observed["captured_at"], actual=actual, pick=pick,
                correct=actual == pick, brier=sum((p[k]-(k == actual))**2 for k in LABELS),
                log_loss=-log(max(p[actual],1e-15)))


def final_matches(obs, payload, captured):
    e, = payload["header"]["competitions"]
    status = e["status"]["type"]
    sides = {c["homeAway"]: c for c in e["competitors"]}
    return (e["id"] == obs["provider_event_id"] and len(e["competitors"]) == 2
            and set(sides) == {"home", "away"} and status["completed"] is True
            and status["name"] == "STATUS_FULL_TIME"
            and datetime.fromisoformat(e["date"]) == datetime.fromisoformat(obs["start_utc"])
            and captured > datetime.fromisoformat(obs["captured_at"])
            and all(str(sides[s]["id"]) == str(obs[f"provider_{s}_id"])
                    and int(sides[s]["score"]) == obs[f"{s}_score"] for s in ("home", "away")))


def report_totals(ref, extra):
    before_n = ref["n"]
    before_right = round(ref["accuracy"] * before_n)
    if not isclose(before_right, ref["accuracy"] * before_n):
        raise ValueError("Cannot reconstruct published correct count")
    base = {k: ref[k] for k in ("accuracy", "brier", "log_loss", "n")}
    base["correct"] = before_right
    n = before_n + len(extra)
    correct = before_right + sum(r["correct"] for r in extra)
    return dict(published=base, coverage_only_preview=dict(n=n, correct=correct, accuracy=correct/n, **{
        k: (ref[k]*before_n+sum(r[k] for r in extra))/n for k in ("brier", "log_loss")
    }))


def run(root, sources, revision):
    ledger = root / "data/football_ledger"
    report_file = ledger / "latest.json"
    evidence = root / "data/football_fixture_checks/settlement_finals.json"
    card_file = root / "docs/kanit/live_scorecard/scorecard.json"
    daily = json.loads(report_file.read_bytes())
    cutoff = datetime.fromisoformat(daily["checked_at_utc"])
    card = json.loads(card_file.read_bytes())["sports"]["football"]
    if datetime.fromisoformat(card["cutoff_utc"]) != cutoff:
        raise ValueError("Published cutoffs do not agree")
    results = {(o["league"], str(o["provider_event_id"])): o for o in settlement_finals(
        read_settlement_evidence(evidence), now=cutoff)}
    missing = []
    for row in daily["forecasts"]:
        f = row["fixture"]
        key = str((f.get("independent_fixture") or {}).get("provider_event_id"))
        observed = results.get((f["league"], key))
        if eligible(row, observed, cutoff):
            missing.append((key, row, observed))
    if sorted(k for k, _, _ in missing) != sorted(OFFICIAL):
        raise ValueError("The exact pending census changed")
    extra = []
    for key, row, obs in sorted(missing):
        official_id, home, away, filename = OFFICIAL[key]
        html = (sources / filename).read_bytes()
        capture_name = "tff.utc" if filename == "tff-board.html" else "tff15.utc"
        capture_at = datetime.fromisoformat((sources / capture_name).read_text(encoding="utf8").strip())
        if capture_at <= datetime.fromisoformat(obs["captured_at"]):
            raise ValueError("Expected independent later TFF corroboration")
        raw = json.loads((ledger/"forecasts"/(obs["event_id"]+".json")).read_bytes())
        x = verified_row(row, raw, obs, tff_result(html, official_id, home, away))
        espn = (sources / f"{key}.json").read_bytes()
        espn_at = datetime.fromisoformat((sources / f"{key}.utc").read_text(encoding="utf8").strip())
        if not final_matches(obs, json.loads(espn), espn_at):
            raise ValueError("Fresh broadcaster final conflicts with the archived result")
        extra.append(dict(x, espn_body_sha256=sha256(espn).hexdigest(), espn_captured_at=espn_at.isoformat(),
                          tff_body_sha256=sha256(html).hexdigest(), tff_captured_at=capture_at.isoformat(),
                          tff_url=f"https://www.tff.org/Default.aspx?macID={official_id}&pageID=29"))
    return dict(base=revision, cutoff_utc=cutoff.isoformat(), retrospective_coverage_only=True,
                original_input_sha256={f.name: sha256(f.read_bytes()).hexdigest()
                                       for f in (report_file, evidence, card_file)},
                rows=extra, tr1=report_totals(card["leagues"]["TR1"]["model"], extra),
                football=report_totals(card["total"]["model"], extra))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("sources", type=Path)
    ap.add_argument("revision")
    args = ap.parse_args()
    print(json.dumps(run(args.root,args.sources,args.revision),sort_keys=True,indent=2,allow_nan=False))
