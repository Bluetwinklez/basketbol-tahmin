"""Normalize one privately saved TFF match capture for the read-only lineup audit."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

if __package__:
    from .audit_football_lineup_cutoff import fixture_info, utc
else:
    from audit_football_lineup_cutoff import fixture_info, utc

MAX_BYTES = 5_000_000
PLAYER_ID = re.compile(r"[1-9][0-9]{0,11}")


class MatchFields(HTMLParser):
    """Collect only source fields used for match identity and official rosters."""

    def __init__(self):
        super().__init__()
        self.fields = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        key = attrs.get("id", "")
        if tag in ("span", "a") and key and re.search(r"_(dtMacBilgisi|grdTakim[12])_", key):
            if key in self.fields:
                raise ValueError("Duplicate official match field")
            self.active = (tag, key)
            self.fields[key] = (attrs.get("href", ""), [])

    def handle_endtag(self, tag):
        if self.active and tag == self.active[0]:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.fields[self.active[1]][1].append(data)

    def label(self, suffix):
        matches = [parts for key, (_, parts) in self.fields.items() if key.endswith(suffix)]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous match field: {suffix}")
        return " ".join("".join(matches[0]).split())

    def roster(self, side, section):
        pattern = re.compile(rf"_grdTakim{side}_rpt{section}_ctl(\d+)_lnkOyuncu$")
        rows = {}
        for key, (href, parts) in self.fields.items():
            hit = pattern.search(key)
            if not hit:
                continue
            slot = int(hit.group(1))
            url = urlsplit(href)
            query = parse_qs(url.query, keep_blank_values=True, strict_parsing=True)
            ident = query.get("kisiId", [])
            if (slot in rows or not "".join(parts).strip() or url.scheme or url.netloc
                    or url.path.lower() not in ("default.aspx", "/default.aspx") or url.fragment
                    or set(query) != {"pageId", "kisiId"} or query["pageId"] != ["30"]
                    or len(ident) != 1 or not PLAYER_ID.fullmatch(ident[0])):
                raise ValueError("Ambiguous or invalid TFF roster player link")
            rows[slot] = ident[0]
        if sorted(rows) != list(range(1, len(rows) + 1)):
            raise ValueError("Unexpected roster slot sequence")
        players = [rows[slot] for slot in sorted(rows)]
        if len(set(players)) != len(players):
            raise ValueError("Duplicate player in official roster")
        return players


def normalize(fixture, raw, effective_url, http_status, captured):
    enrolled, cutoff = fixture_info(fixture)
    capture = utc(captured)
    if not enrolled <= capture <= cutoff:
        raise ValueError("Capture outside preregistered T−30 window")
    parsed = urlsplit(effective_url)
    args = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True)
    if (fixture["league"] != "TR1" or http_status != 200 or effective_url != fixture["source_url"]
            or parsed.path.lower() != "/default.aspx"
            or {key.lower(): value for key, value in args.items()}
               != {"macid": [fixture["fixture_id"]], "pageid": ["29"]}
            or len(args) != 2 or not PLAYER_ID.fullmatch(fixture["fixture_id"])):
        raise ValueError("Match response does not match the preregistered official TFF URL")
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("Empty or oversized source response")
    parser = MatchFields()
    parser.feed(raw.decode("windows-1254"))
    parser.close()
    if ("Süper Lig" not in parser.label("_dtMacBilgisi_lblOrganizasyonAdi")
            or parser.label("_dtMacBilgisi_lblKod") != fixture["tff_match_code"]
            or parser.label("_dtMacBilgisi_lnkTakim1") != fixture["home"]
            or parser.label("_dtMacBilgisi_lnkTakim2") != fixture["away"]):
        raise ValueError("Official match code, league or ordered teams do not match")
    displayed = datetime.strptime(parser.label("_dtMacBilgisi_lblTarih"), "%d.%m.%Y - %H:%M")
    if displayed.replace(tzinfo=ZoneInfo("Europe/Istanbul")) != utc(fixture["kickoff_utc"]):
        raise ValueError("Official kickoff does not match preregistered kickoff")
    if parser.label("_dtMacBilgisi_lblTakim1Skor") or parser.label("_dtMacBilgisi_Label12"):
        raise ValueError("Response is not a scoreless pregame page")
    starts, benches = [], []
    for side in (1, 2):
        if (parser.label(f"_grdTakim{side}_rptKadrolar_ctl00_Label1") != "İlk 11"
                or parser.label(f"_grdTakim{side}_rptYedekler_ctl00_Label2") != "Yedekler"):
            raise ValueError("Missing official starting or bench headings")
        starters = parser.roster(side, "Kadrolar")
        if len(starters) != 11:
            raise ValueError("Exactly 11 official starters required per side")
        starts.append(starters)
        benches.append(parser.roster(side, "Yedekler"))
    all_players = [p for group in starts + benches for p in group]
    if len(set(all_players)) != len(all_players):
        raise ValueError("Starting and bench rosters overlap")
    keys = ("league", "fixture_id", "home", "away", "kickoff_utc", "source_url")
    return {**{k: fixture[k] for k in keys}, "capture_utc": captured, "state": "confirmed_pregame",
            "home_starters": starts[0], "away_starters": starts[1],
            "snapshot_sha256": sha256(raw).hexdigest()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("fixture", "html", "output"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    cli.add_argument("--effective-url", required=True)
    cli.add_argument("--http-status", type=int, required=True)
    cli.add_argument("--captured-at", required=True)
    args = cli.parse_args()
    if utc(args.captured_at) > datetime.now(timezone.utc):
        cli.error("The observation cannot be in the future")
    with args.html.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    fixture = json.loads(args.fixture.read_text(encoding="utf8"))
    response = normalize(fixture, raw, args.effective_url, args.http_status, args.captured_at)
    with args.output.open("x", encoding="utf8") as stream:
        json.dump([response], stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
