import pandas as pd
import pytest

from scripts.audit_football_stack_equal_inputs import classify


def inputs():
    base = dict(recorded_at_utc="2026-12-24T06:00:00Z", archive_sha256="normalized")
    pair = dict(recorded_at_utc="2026-12-24T07:00:00Z", kickoff_utc="2026-12-26T12:00:00Z",
                hashes=dict(code_sha256="code", archive_sha256="raw"))
    return pair, base


def check(pair, base, now="2026-12-24T08:00:00Z"):
    return classify(pair, base, "normalized", "raw", "code", pd.Timestamp(now))


def test_same_archive_only():
    pair, base = inputs()
    assert check(pair, base) == "matched_archive"
    base["archive_sha256"] = "other"
    assert check(pair, base) == "base_archive_unverified"
    pair["hashes"]["archive_sha256"] = "other"
    assert check(pair, base) == "candidate_archive_unverified"
    pair["hashes"]["code_sha256"] = "other"
    assert check(pair, base) == "candidate_code_unverified"


def test_strict_time_gate():
    pair, base = inputs()
    assert check(pair, base, pair["kickoff_utc"]) == "kickoff_passed"
    with pytest.raises(ValueError, match="future"):
        check(pair, base, "2026-12-24T06:59:59Z")
    pair["kickoff_utc"] = None
    assert check(pair, base) == "no_exact_kickoff"
