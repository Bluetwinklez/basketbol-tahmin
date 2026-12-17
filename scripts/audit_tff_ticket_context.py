"""Audit one pregame TFF spectator restriction without changing predictions."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

ISTANBUL = ZoneInfo("Europe/Istanbul")
UTC = ZoneInfo("UTC")
EVENT = "TR1_ac98f0971c2fafc0ba228e81"
BLOCKS = {102, 103, 104, 121, 122, 123, 124, 132, 133, 134, 203, 204, 205, 206,
          228, 229, 230, 231, 240, 241, 242, 243}
SCOPE = "prior_attendee_ticket_block_not_stadium_closure"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clock(value):
    dt = datetime.fromisoformat(value)
    require(dt.utcoffset() is not None, "timezone required")
    return dt.astimezone(UTC)


def audit(decision_bytes, fixture_bytes, ledger, decision_at, fixture_at):
    captured = max(clock(decision_at), clock(fixture_at))
    decision_doc = BeautifulSoup(decision_bytes.decode("cp1254"), "html.parser")
    decision = " ".join(decision_doc.get_text(" ", strip=True).split())
    require("PFDK Kararları - 10.12.2026" in decision, "unexpected decision")
    heading = "3- AMED SPORTİF FAALİYETLER Kulübünün"
    section, separator, _ = decision.partition(heading)[2].partition("4- İSTANBUL BAŞAKŞEHİR")
    require(section and separator and "05.12.2026" in section and "CORENDON ALANYASPOR" in section,
            "wrong incident, team or decision section")
    m = re.search(r"DOĞU ÜST TRİBÜN (.*?)numaralı bloklarda yer alan seyircilerin "
                  r"elektronik bilet kapsamındaki kartlarının bloke edilmesi suretiyle bir sonraki "
                  r"ev sahibi kulüp olduğu müsabakaya girişlerinin engellenmesine", section)
    require(m, "not a verified next-home ticket restriction")
    codes = [int(code) for code in re.findall(r"\b\d{3}\b", m[1])]
    require(len(codes) == len(BLOCKS) and set(codes) == BLOCKS, "unexpected ticket-section codes")

    fixture = BeautifulSoup(fixture_bytes.decode("cp1254"), "html.parser")

    def field(suffix):
        values = fixture.select(f'[id$="_dtMacBilgisi_{suffix}"]')
        require(len(values) == 1, "missing or ambiguous fixture field")
        return values[0].get_text(" ", strip=True)

    require((field("lnkTakim1"), field("lnkTakim2"), field("lblKod"))
            == ("AMED SPORTİF FAALİYETLER", "GÖZTEPE A.Ş.", "1139"), "wrong fixture identity")
    require(field("lblTakim1Skor") == "" and field("Label12") == "", "fixture has a score")
    start = datetime.strptime(field("lblTarih"), "%d.%m.%Y - %H:%M").replace(tzinfo=ISTANBUL).astimezone(UTC)
    require(datetime(2026, 12, 11, tzinfo=ISTANBUL) < captured < start, "capture is not pregame")
    rows = [r for r in ledger["forecasts"] if r["fixture"]["event_id"] == EVENT]
    require(len(rows) == 1 and rows[0]["status"] == "pending", "missing or scored ledger fixture")
    row = rows[0]
    f = row["fixture"]
    require((f["league"], f["home"], f["away"]) == ("TR1", "amed", "goztepe")
            and clock(f["verified_start_utc"]) == start, "ledger fixture mismatch")
    freeze = clock(row["recorded_at_utc"])
    require(freeze < start, "ledger freeze is not pregame")
    return dict(event_id=EVENT, tff_match_id=317922, kickoff=start.isoformat(),
                recorded_at_utc=freeze.isoformat(), captured_at_utc=captured.isoformat(),
                capture_precedes_freeze=captured < freeze, context=SCOPE, section_count=len(codes),
                attendance_delta=None, forecast_delta=None,
                decision_sha256=sha256(decision_bytes).hexdigest(), fixture_sha256=sha256(fixture_bytes).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot", type=Path)
    args = cli.parse_args()
    p = args.snapshot
    print(json.dumps(audit((p / "pfdk.html").read_bytes(), (p / "fixture.html").read_bytes(),
                           json.loads((p / "ledger.json").read_bytes()),
                           (p / "pfdk.time").read_text(encoding="utf8").strip(), (p / "fixture.time").read_text(encoding="utf8").strip()),
                     sort_keys=True))
