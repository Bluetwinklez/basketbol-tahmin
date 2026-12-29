import copy
import hashlib

import pytest

from bbtahmin.prospective import canonical
from scripts.audit_fec_dec23_reported_finals import SOURCE, exact_pair, metrics


@pytest.fixture
def sample():
    event = "FEC_F135873"
    start = "2026-12-23T15:00:00+00:00"
    recorded = "2026-12-16T17:33:51+00:00"
    pair = dict(event_id=event, league="FEC", home="FEC_1", away="FEC_2", reference_home=.3,
                candidate_home=.35, reference_frozen_at=recorded, scheduled_tip_utc=start)
    item = dict(fixture=dict(event_id=event, league="FEC", home="FEC_1", away="FEC_2", start_utc=start),
                prediction=dict(ev_kazanir=.3))
    record = dict(forecasts=[item], recorded_at_utc=recorded)
    record["payload_sha256"] = hashlib.sha256(canonical(record)).hexdigest()
    pair["reference_sha256"] = record["payload_sha256"]
    latest = dict(mac_id=event, lig="FEC", sezon="2026-27", ev="FEC_1", dep="FEC_2",
                  source_url=SOURCE, tarih_utc="2026-12-23T13:00:00+00:00",
                  captured_at_utc="2026-12-23T14:23:54+00:00", status="unverified")
    obs = (60, 82, "federation", "https://example.com/recap")
    return pair, record, item, latest, obs


def test_clock_change_not_actual_tip_or_settlement(sample):
    row = exact_pair(*sample)
    assert row["schedule_change_minutes"] == -120
    assert not row["native_settled"]
    assert not row["terminal_verified"]
    assert not row["source_actual_start_verified"]


@pytest.mark.parametrize("case", ["team", "hash", "event", "date", "status", "late", "score", "evidence"])
def test_reject_bad_receipt(sample, case):
    pair, record, item, latest, obs = copy.deepcopy(sample)
    if case == "team":
        latest["ev"] = "FEC_2"
    elif case == "hash":
        record["payload_sha256"] = "bad"
    elif case == "event":
        pair["event_id"] = "FEC_F135999"
    elif case == "date":
        latest["tarih_utc"] = "2026-12-16T12:00:00+00:00"
    elif case == "status":
        latest["status"] = "final"
    elif case == "late":
        latest["captured_at_utc"] = "2026-12-24T00:00:00+00:00"
    elif case == "score":
        obs = (82, 82, "federation", "https://example.com")
    else:
        obs = (60, 82, "unknown", "https://example.com")
    with pytest.raises(ValueError):
        exact_pair(pair, record, item, latest, obs)


def test_paired_metrics_include_both_reported_results():
    rows = [dict(reference_home=.7, candidate_home=.8, reported_score=[70, 62]),
            dict(reference_home=.6, candidate_home=.55, reported_score=[60, 70])]
    ref, candidate = metrics(rows, "reference_home"), metrics(rows, "candidate_home")
    assert ref["n"] == candidate["n"] == 2
    assert ref["correct"] == candidate["correct"] == 1
    assert candidate["brier"] < ref["brier"]
