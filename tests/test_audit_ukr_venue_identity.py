import pytest

from scripts.audit_ukr_venue_identity import diagnose


def row(event, home="UKR_a", away="UKR_b", tip="2026-12-20T13:00:00+00:00"):
    return dict(event_id=event, scheduled_tip_utc=tip, home=home, away=away)


def test_same_teams_and_tip_with_renumbering_are_not_scored():
    pair = row("UKR_2026_N78_UKR_a_UKR_b")
    changed = dict(row("unused"), number=76, score=[81, 76])
    wrong_teams = dict(row("unused", home="UKR_c"), number=78, score=[90, 61])
    found, = diagnose([pair], [wrong_teams, changed])
    assert found["state"] == "number_changed_do_not_score"
    assert found["export_candidate"]["score"] == [81, 76]
    assert not found["scored"]


def test_withdrawn_fixture_is_not_reused_or_scored():
    result, = diagnose([row("UKR_2026_N79_UKR_4657261_UKR_b", home="UKR_4657261")], [])
    assert result["state"] == "withdrawn_volyn" and not result["scored"]


def test_reject_ambiguous_same_teams_even_if_number_matches():
    pair = row("UKR_2026_N78_UKR_a_UKR_b")
    one = dict(row("unused"), number=78, score=[81, 76])
    with pytest.raises(ValueError, match="Ambiguous"):
        diagnose([pair], [one, dict(one, number=77)])
