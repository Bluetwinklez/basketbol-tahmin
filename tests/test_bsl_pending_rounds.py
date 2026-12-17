import json

import pandas as pd
import pytest

from scripts.audit_bsl_pending_rounds import fixture_agrees, tbf_results


def official_fact():
    return dict(week=11, date="2026-12-12", local_time="20:30",
                home="Galatasaray MCT Technic", away="Anadolu Efes", home_score=63, away_score=84,
                url="https://tbf.org.tr/haber/turkiye-sigorta-basketbol-super-ligi-nde-11-hafta-heyecani-yasaniyor-2026-12-12")


def test_federation_identity_requires_exact_home_away_and_clock(tmp_path):
    p = tmp_path / "tbf-results.json"
    p.write_text(json.dumps([official_fact()]), encoding="utf-8")
    assert tbf_results(p) == {(11, "TR_BSL_10", "TR_BSL_1", pd.Timestamp("2026-12-12T17:30:00Z")): (63, 84)}
    fixture = dict(event_id="TR_BSL_BID2026_1518201", league="TR_BSL",
                   home="TR_BSL_10", away="TR_BSL_1", start_utc="2026-12-12T17:30:00+00:00")
    assert fixture_agrees(fixture, dict(fixture, start_utc="2026-12-12T20:30:00+03:00"))
    assert not fixture_agrees(fixture, dict(fixture, start_utc="2026-12-12T17:31:00Z"))
    assert not fixture_agrees(fixture, dict(fixture, home=fixture["away"], away=fixture["home"]))
    assert not fixture_agrees(fixture, dict(fixture, event_id="wrong"))


def test_federation_disallows_ambiguous_duplicate_or_wrong_source(tmp_path):
    p = tmp_path / "tbf-results.json"
    fact = official_fact()
    p.write_text(json.dumps([fact, dict(fact, home_score=70)]), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        tbf_results(p)
    p.write_text(json.dumps([dict(fact, url=fact["url"].replace("tbf.org.tr", "tbf.org.tr.example.com"))]),
                 encoding="utf-8")
    with pytest.raises(ValueError, match="link"):
        tbf_results(p)


def test_korfez_and_trabzon_use_distinct_reviewed_club_ids(tmp_path):
    p = tmp_path / "tbf-results.json"
    fact = dict(official_fact(), home="Biotekno Körfez Basket", away="Trabzonspor")
    p.write_text(json.dumps([fact]), encoding="utf-8")
    assert tbf_results(p) == {
        (11, "TR_BSL_86", "TR_BSL_93", pd.Timestamp("2026-12-12T17:30:00Z")): (63, 84)
    }
