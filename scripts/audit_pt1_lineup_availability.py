"""Measure lineup availability without treating in-game rosters as early evidence."""
import argparse
import json
from datetime import datetime, timedelta
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path

BASE = "68ba0d2f1e034e54824446ff395daaa7cf8aebdf"
LEAGUE_PATH = "/match/20262027/ligaportugalbetclic/15/9"
PROVIDER = "https://site.api.espn.com/apis/site/v2/sports/soccer/por.1/summary?event="
FIXTURES = {
    "401885358": ("PT1_7930b1b975f15e91485e220c", "2026-12-22T20:45:00+00:00",
                  {"home": "2250", "away": "12216"}),
    "401885363": ("PT1_c0f29609b2bea724601355cd", "2026-12-22T18:45:00+00:00",
                  {"home": "2994", "away": "21607"}),
}


class LeagueMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.formation_tab = False
        self.roster_elements = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href") == f"{LEAGUE_PATH}?tab=match_formations":
            self.formation_tab = True
        if "team_squad_item_name" in a.get("class", "").split():
            self.roster_elements += 1


def inspect(body, event_id, observed):
    header = body["header"]
    match, = header["competitions"]
    fid, scheduled, teams = FIXTURES[event_id]
    tip = datetime.fromisoformat(scheduled)
    if (header["id"] != event_id or match["id"] != event_id or header["league"]["slug"] != "por.1"
            or datetime.fromisoformat(match["date"]) != tip or observed.utcoffset() != timedelta(0)
            or len(match["competitors"]) != 2
            or {r["homeAway"]: r["team"]["id"] for r in match["competitors"]} != teams):
        raise ValueError("Unexpected ordered fixture or timestamp")
    selected = {side: [] for side in teams}
    rosters = body.get("rosters") or []
    if rosters and (len(rosters) != 2
                    or {r["homeAway"]: r["team"]["id"] for r in rosters} != teams):
        raise ValueError("Ordered roster identity mismatch")
    for r in rosters:
        ids = [str(p["athlete"]["id"]) for p in r.get("roster", []) if p.get("starter") is True]
        if any(not v.isdecimal() for v in ids) or len(ids) != len(set(ids)) or len(ids) > 11:
            raise ValueError("Invalid roster identity")
        selected[r["homeAway"]] = ids
    if set(selected["home"]) & set(selected["away"]):
        raise ValueError("Duplicated player across opponents")
    status = match["status"]["type"]
    lead = (tip - observed).total_seconds()
    both = all(len(v) == 11 for v in selected.values())
    return dict(event_id=fid, espn_id=event_id, status=status["state"],
                scheduled_utc=scheduled, observed_utc=observed.isoformat(), lead_seconds=int(lead),
                starter_counts={k: len(v) for k, v in selected.items()},
                eligible_t_minus_30=bool(both and status["state"] == "pre"
                                          and status["completed"] is False and lead >= 1800))


def run(path):
    def load(name, ext):
        raw = (path / f"{name}.{ext}").read_bytes()
        at = datetime.fromisoformat((path / f"{name}.utc").read_text(encoding="utf8").strip())
        return raw, at, sha256(raw).hexdigest()

    readings = []
    for name, event_id in [("sporting-early", "401885358"), ("sporting", "401885358"),
                           ("braga", "401885363")]:
        raw, at, digest = load(name, "json")
        readings.append(dict(inspect(json.loads(raw), event_id, at), url=PROVIDER + event_id, sha256=digest))
    official = []
    for name, suffix in [("league", ""), ("formations", "?tab=match_formations")]:
        raw, at, digest = load(name, "html")
        parser = LeagueMarkup()
        parser.feed(raw.decode("utf8"))
        official.append(dict(url=f"https://www.ligaportugal.pt{LEAGUE_PATH}{suffix}",
                             observed_utc=at.isoformat(), sha256=digest,
                             formation_link_present=parser.formation_tab,
                             roster_name_elements=parser.roster_elements,
                             lineup_eligible_from_markup=False))
    return dict(base=BASE, research_only=True, espn=readings, official_visible_html=official)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    print(json.dumps(run(p.parse_args().capture), indent=2, sort_keys=True))
