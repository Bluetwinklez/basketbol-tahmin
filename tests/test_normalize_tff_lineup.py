from hashlib import sha256

import pytest

from scripts import audit_football_lineup_cutoff as audit
from scripts import normalize_tff_lineup as tff

URL = "https://www.tff.org/Default.aspx?macId=12345&pageId=29"
CAPTURE = "2026-12-13T15:30:00Z"
FIXTURE = dict(league="TR1", fixture_id="12345", home="Sentetik Çınar", away="Sentetik Göl",
               source_url=URL, enrolled_at_utc="2026-12-12T12:00:00Z",
               kickoff_utc="2026-12-13T16:00:00Z", tff_match_code="1133")


def source():
    fields = {
        "lblOrganizasyonAdi": "Trendyol Süper Lig",
        "lblKod": "1133", "lnkTakim1": "Sentetik Çınar", "lnkTakim2": "Sentetik Göl",
        "lblTarih": "13.12.2026 - 19:00", "lblTakim1Skor": "", "Label12": "",
    }
    parts = [f'<span id="p_dtMacBilgisi_{k}">{v}</span>' for k, v in fields.items()]
    for side in (1, 2):
        for group, heading, count, offset in (
            ("Kadrolar", "İlk 11", 11, 0), ("Yedekler", "Yedekler", 1, 20),
        ):
            prefix = f"p_grdTakim{side}_rpt{group}_ctl"
            label = "Label1" if group == "Kadrolar" else "Label2"
            parts.append(f'<span id="{prefix}00_{label}">{heading}</span>')
            for slot in range(1, count + 1):
                pid = side * 100 + slot + offset
                parts.append(
                    f'<a id="{prefix}{slot:02d}_lnkOyuncu" href="Default.aspx?pageId=30&amp;kisiId={pid}">'
                    f'Sentetik Oyuncu {slot}</a>'
                )
    return "".join(parts)


def test_round_trip_joins_audit_and_never_includes_bench(tmp_path):
    raw = source().encode("windows-1254")
    got = tff.normalize(FIXTURE, raw, URL, 200, CAPTURE)
    assert got["home_starters"] == [str(x) for x in range(101, 112)]
    assert got["away_starters"] == [str(x) for x in range(201, 212)]
    digest = sha256(raw).hexdigest()
    assert got["snapshot_sha256"] == digest
    (tmp_path / (digest + ".evidence")).write_bytes(raw)
    report = audit.audit([FIXTURE], [got], tmp_path, audit.utc(CAPTURE))
    assert report["by_league"]["TR1"] == dict(fixtures=1, available=1, missing=0, pending=0)


@pytest.mark.parametrize(("old", "new", "message"), [
    (">İlk 11</span>", ">Muhtemel 11</span>", "headings"),
    ("_ctl11_lnkOyuncu", "_ctl11_disabled", "Exactly 11"),
    ("kisiId=111", "kisiId=110", "Duplicate player"),
    ("kisiId=121", "kisiId=111", "overlap"),
    ("kisiId=211", "kisiId=111", "overlap"),
    ("kisiId=211", "kisiId=0", "player link"),
    ("Default.aspx?pageId=30", "https://evidence.invalid/Default.aspx?pageId=30", "player link"),
    ("13.12.2026 - 19:00", "13.12.2026 - 19:30", "kickoff"),
    (">1133</span>", ">1134</span>", "match code"),
    (">Sentetik Göl</span>", ">Sentetik Çınar</span>", "ordered teams"),
    ('lblTakim1Skor"></span>', 'lblTakim1Skor">0</span>', "scoreless pregame"),
])
def test_unusable_pages_never_create_observation(old, new, message):
    original = source()
    assert old in original
    with pytest.raises(ValueError, match=message):
        tff.normalize(FIXTURE, original.replace(old, new, 1).encode("windows-1254"), URL, 200, CAPTURE)


def test_never_uses_wrong_response_or_window():
    raw = source().encode("windows-1254")
    with pytest.raises(ValueError, match="official TFF URL"):
        tff.normalize(FIXTURE, raw, URL.replace("12345", "12346"), 200, CAPTURE)
    with pytest.raises(ValueError, match="official TFF URL"):
        tff.normalize(FIXTURE, raw, URL, 403, CAPTURE)
    for stamp in ("2026-12-13T15:30:00.001Z", "2026-12-12T11:59:59Z"):
        with pytest.raises(ValueError, match="window"):
            tff.normalize(FIXTURE, raw, URL, 200, stamp)
