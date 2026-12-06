from datetime import date, timedelta

import pandas as pd
import pytest

from bbtahmin.football.model import GoalModel
from bbtahmin.independent_evaluation import evaluate
from test_forecast_exchange import final, row


POLICY = {"frozen_at_utc": "2026-11-28T00:00:00Z", "confidence_thresholds": {"football": {"FR1": .6}}}
BASELINE = {"data_cutoff_utc": "2026-12-05T15:56:57Z",
            "sports": {"football": {"leagues": {"FR1": {"model": {"n": 24}}}}}}


def forecast(variant="reference", **changes):
    return row(variant, **{
        "recorded_at_utc": "2026-11-29T12:00:00Z",
        "training_cutoff_utc": "2026-11-29T00:00:00Z",
        "latest_training_available_utc": "2026-11-28T20:00:00Z",
        "source_version": "source-v1", "input_snapshot_id": "data-v1",
        "policy_id": "policy-v1", "code_version": "code-v1",
        **changes,
    })


def run(predictions, finals=(), as_of="2026-12-01T00:00:00Z"):
    return evaluate(predictions, finals, POLICY, as_of, BASELINE)


def test_first_reference_freeze_and_deterministic_rerun():
    first = [forecast(), forecast("candidate", probabilities=[.15, .7, .15])]
    rerun = [forecast(v, cutoff_utc="2026-11-29T13:00:00Z", recorded_at_utc="2026-11-29T13:00:00Z")
             for v in ("reference", "candidate")]
    report = run(rerun + first, [final(score=[1, 1])])
    assert report == run(first + rerun, [final(score=[1, 1])])
    panel, = report["panels"]
    assert panel["fixtures"][0]["repeat_forecasts"] == 1
    assert panel["all_matched"]["cells"] == dict(fixed=1, broken=0, both_correct=0, both_wrong=0)
    assert panel["candidate_threshold"]["net_additional_correct"] == 1
    assert panel["halves"]["later"]["all_matched"]["changes"]["accuracy"]["delta"] == 1
    assert report["fixed_weights"][0]["scopes"]["all_matched"]["candidate"]["accuracy"] == 1


def test_missing_candidate_reference_fallback_and_missing_or_late_final():
    pred = [forecast(candidate_missing_reason="source unavailable")]
    assert run(pred)["panels"][0]["counts"]["missing_final"] == 1
    assert run(pred, [final()], as_of="2026-11-30T20:00:00Z")["panels"][0]["counts"]["late_final"] == 1
    panel, = run(pred, [final()])["panels"]
    assert panel["missing_candidate_ids"] == ["fixture-1"]
    assert panel["reference_fallback"]["cells"]["both_correct"] == 1
    assert panel["reference_fallback"]["net_additional_correct"] == 0


def test_reusing_provider_identity_across_dates_is_rejected():
    other = forecast(event_id="fixture-2", match_date="2026-12-01",
                     kickoff_utc="2026-12-01T18:00:00Z", cutoff_utc="2026-11-30T13:00:00Z",
                     recorded_at_utc="2026-11-30T13:00:00Z")
    with pytest.raises(ValueError, match="Provider ID maps to multiple"):
        run([forecast(), forecast("candidate"), other])


@pytest.mark.parametrize(("changes", "error"), [
    ({"latest_training_available_utc": "2026-11-29T00:00:00Z"}, "exclusive training cutoff"),
    ({"training_cutoff_utc": "2026-11-30T00:00:00Z"}, "after the forecast"),
    ({"input_snapshot_id": "different-data"}, "Pair differs in input_snapshot_id"),
    ({"recorded_at_utc": "2026-11-30T20:30:00Z"}, "must match cutoff"),
])
def test_chronology_and_shared_input(changes, error):
    with pytest.raises(ValueError, match=error):
        run([forecast(), forecast("candidate", **changes)])


def test_date_only_archive_rejects_training_on_cutoff_day():
    archive = dict(cutoff_kind="hypothetical_archive", kickoff_utc=None, provider_event_id=None,
                   latest_training_available_utc=None, latest_training_match_date="2026-11-29")
    with pytest.raises(ValueError, match="Date-only training"):
        run([forecast(**archive), forecast("candidate", **archive)])


def test_real_replay_probability_cannot_change_when_post_cutoff_score_changes():
    cutoff = date(2026, 11, 29)
    history = pd.DataFrame([
        dict(league="FR1", status="final", date=(cutoff + timedelta(days=i)).isoformat(),
             home="team a" if i % 2 else "team b", away="team b" if i % 2 else "team a",
             home_goals=2, away_goals=1)
        for i in range(-120, 2)
    ])

    def predict(frame):
        return GoalModel(frame, "FR1", cutoff).predict("team a", "team b")["probabilities"]

    original = predict(history)
    history.loc[history.date >= cutoff.isoformat(), "away_goals"] = 15
    assert original == predict(history)
    history.loc[history.date < cutoff.isoformat(), "away_goals"] = 3
    assert original != predict(history)


def evidence(**changes):
    return dict(dict(feature="prior_shots_on_target", competition="cup", team_id="club-a",
                     provider="test-feed", provider_team_id="id-a", source_version="test-v1",
                     source_event_id="prior-game", event_utc="2026-11-27T18:00:00Z",
                     first_seen_utc="2026-11-28T11:00:00Z"), **changes)


@pytest.mark.parametrize("seen", ["2026-11-29T12:00:00Z", "2026-11-29T12:00:01Z"])
def test_backfilled_schedule_fact_is_unavailable_at_freeze(seen):
    fact = evidence(feature="cross_competition_rest", first_seen_utc=seen)
    with pytest.raises(ValueError, match="observed before forecast"):
        run([forecast(v, feature_evidence=fact) for v in ("reference", "candidate")])


def test_provider_team_alias_can_cross_competitions_but_cannot_switch_clubs():
    facts = [evidence(), evidence(competition="league", source_event_id="second-game")]
    predictions = [forecast(v, feature_evidence=facts) for v in ("reference", "candidate")]
    assert run(predictions)["panels"][0]["counts"]["missing_final"] == 1
    facts[1]["team_id"] = "another-club"
    with pytest.raises(ValueError, match="team identity conflict"):
        run(predictions)


def test_feature_snapshot_must_agree_between_roles():
    with pytest.raises(ValueError, match="Pair differs in feature_evidence"):
        run([forecast(feature_evidence=evidence()), forecast("candidate")])


def test_timestamped_argentina_replay_at_kickoff_fails():
    common = dict(sport="basketball", league="ARG_LNB", event_id="midnight-game",
                  cutoff_kind="hypothetical_archive", kickoff_utc="2026-11-30T00:00:00Z",
                  cutoff_utc="2026-11-30T00:00:00Z", lead_days=0,
                  class_labels=["home", "away"], probabilities=[.5, .5])
    with pytest.raises(ValueError, match="precede kickoff"):
        run([forecast(v, **common) for v in ("reference", "candidate")])
