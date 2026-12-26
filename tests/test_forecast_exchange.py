import json
import subprocess
import sys

import pytest

from bbtahmin.forecast_exchange import ARCHIVE, FINAL_SPEC, LIVE, PREDICTION_SPEC, verify_delivery
from scripts.verify_forecast_exchange import run


def row(variant="reference", **changes):
    return dict({
        "spec": PREDICTION_SPEC, "sport": "football", "league": "FR1", "season": "2026-27",
        "event_id": "fixture-1", "provider_event_id": "42", "match_date": "2026-11-30",
        "kickoff_utc": "2026-11-30T18:00:00Z", "cutoff_utc": "2026-11-29T12:00:00Z",
        "cutoff_kind": LIVE, "lead_days": 1, "experiment": "davidson", "period": "forward",
        "variant": variant, "model_id": "opponent" if variant == "reference" else "davidson",
        "class_labels": ["home", "draw", "away"], "probabilities": [.5, .25, .25],
        "selected": variant == "reference",
    }, **changes)


def final(**changes):
    return dict({
        "spec": FINAL_SPEC, "sport": "football", "league": "FR1", "season": "2026-27",
        "event_id": "fixture-1", "provider_event_id": "42", "match_date": "2026-11-30",
        "kickoff_utc": "2026-11-30T18:00:00Z", "cutoff_kind": LIVE,
        "first_final_observed_utc": "2026-11-30T20:05:00Z", "score": [2, 1],
        "source": "https://example.org/match/42",
    }, **changes)


def write(path, rows):
    path.write_text("".join(json.dumps(item) + "\n" for item in rows), encoding="utf-8")
    return path


def test_same_instant_different_offsets_and_same_final():
    reference = row()
    candidate = row("candidate", cutoff_utc="2026-11-29T15:00:00+03:00",
                    kickoff_utc="2026-11-30T21:00:00+03:00", probabilities=[.6, .2, .2])
    report = verify_delivery([candidate, reference], [final()], require_finals=True)
    panel, = report["panels"]
    assert report["distinct_fixtures"] == report["matched_finals"] == panel["scored_fixtures"] == 1
    assert panel["changes"]["log_loss"]["delta"] < 0
    assert panel["reference"]["coverage"] == 1 and panel["candidate"]["coverage"] == 0


@pytest.mark.parametrize(("changes", "error"), [
    ({"cutoff_utc": "2026-11-29T12:01:00Z"}, "Pair differs"),
    ({"cutoff_utc": "2026-11-29T12:00:00.000000001Z"}, "Pair differs"),
    ({"cutoff_utc": "2026-11-29T12:00:00.0000000001Z"}, "ISO timestamp"),
    ({"kickoff_utc": "2026-11-30T18:01:00Z"}, "Pair differs"),
    ({"provider_event_id": "43"}, "Pair differs"),
    ({"event_id": "fixture-2", "provider_event_id": "43"}, "Missing paired variant"),
    ({"cutoff_utc": "2026-11-29T12:00:00"}, "UTC offset"),
    ({"kickoff_utc": None}, "real kickoff"),
    ({"lead_days": 7}, "lead_days"),
    ({"class_labels": ["draw", "home", "away"]}, "class_labels"),
    ({"probabilities": [.4, .2, .3]}, "normalized"),
    ({"probabilities": [True, 0, 0]}, "normalized"),
    ({"score": [2, 1]}, "separate file"),
    ({"selected": 1}, "selected"),
])
def test_mismatched_or_invalid_candidates_fail(changes, error):
    with pytest.raises(ValueError, match=error):
        verify_delivery([row(), row("candidate", **changes)])


def test_duplicate_variants_and_provider_aliases_fail():
    with pytest.raises(ValueError, match="Duplicate reference"):
        verify_delivery([row(), row(), row("candidate")])
    with pytest.raises(ValueError, match="multiple fixtures"):
        verify_delivery([row(), row("candidate"), row(event_id="alias")])


@pytest.mark.parametrize(("changes", "error"), [
    ({"provider_event_id": "43"}, "Final differs"),
    ({"kickoff_utc": "2026-11-30T19:00:00Z"}, "Final differs"),
    ({"first_final_observed_utc": None}, "require provider identity"),
    ({"first_final_observed_utc": "2026-11-30T16:00:00Z"}, "must follow kickoff"),
    ({"cutoff_kind": ARCHIVE}, "No matching live_frozen final"),
    ({"source": "http://example.org/match/42"}, "HTTPS"),
])
def test_live_final_must_match_exact_evidence(changes, error):
    with pytest.raises(ValueError, match=error):
        verify_delivery([row(), row("candidate")], [final(**changes)], require_finals=True)


def test_pending_is_explicit_and_duplicate_finals_fail():
    preds = [row(), row("candidate")]
    panel, = verify_delivery(preds)["panels"]
    assert panel["pending_finals"] == 1 and panel["scored_fixtures"] == 0
    assert "changes" not in panel
    with pytest.raises(ValueError, match="Duplicate final"):
        verify_delivery(preds, [final(), final()])


def test_claude_archive_shares_reference_and_keeps_horizons_apart(tmp_path):
    supplied = []
    for lead, cutoff in ((1, "2026-11-29T00:00:00Z"), (7, "2026-11-23T00:00:00Z")):
        for model in ("opponent", "davidson_elo", "opponent_draw"):
            supplied.append(row("reference" if model == "opponent" else "candidate",
                                model_id=model, cutoff_kind=ARCHIVE, period="exploratory_test",
                                kickoff_utc=None, provider_event_id=None, cutoff_utc=cutoff, lead_days=lead))
    captured = final(cutoff_kind=ARCHIVE, kickoff_utc=None, provider_event_id=None,
                     first_final_observed_utc="2026-12-05T12:00:00Z")
    report = run(write(tmp_path / "claude.jsonl", supplied),
                 write(tmp_path / "archive-finals.jsonl", [captured]),
                 format_name="claude-football", require_finals=True)
    assert (report["distinct_fixtures"], report["matched_finals"], report["paired_fixtures"]) == (1, 1, 4)
    assert {(p["experiment"], p["lead_days"]) for p in report["panels"]} == {
        ("davidson_elo", 1), ("opponent_draw", 1), ("davidson_elo", 7), ("opponent_draw", 7),
    }


def test_gemini_archive_and_cli_round_trip(tmp_path):
    rows = [row(variant, sport="basketball", league="KBL", provider_event_id=None,
                cutoff_kind="hypothetical_archive_utc_day_start", cutoff_utc="2026-11-30T00:00:00Z",
                lead_days=0, experiment="intervals", class_labels=["home", "away"],
                probabilities=[.5, .5], total_interval_80=[151, 168], nominal_coverage=.8)
            for variant in ("reference", "candidate")]
    predictions = write(tmp_path / "gemini.jsonl", rows)
    original = predictions.read_bytes()
    finals = write(tmp_path / "finals.jsonl", [final(
        sport="basketball", league="KBL", cutoff_kind=ARCHIVE, provider_event_id=None,
        score=[84, 78], first_final_observed_utc=None)])
    output = tmp_path / "audit.json"
    command = [sys.executable, "-m", "scripts.verify_forecast_exchange", "--format", "gemini-basketball",
               "--predictions", str(predictions), "--finals", str(finals), "--require-finals",
               "--output", str(output)]
    assert subprocess.run(command, capture_output=True, text=True).returncode == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["paired_fixtures"] == report["matched_finals"] == 1
    assert report["panels"][0]["reference"]["all"]["brier"] == .5
    assert predictions.read_bytes() == original
    assert subprocess.run(command, capture_output=True, text=True).returncode == 1  # no overwrite
    rows[1]["cutoff_utc"] = "2026-11-30T01:00:00Z"
    with pytest.raises(ValueError, match="UTC midnight"):
        run(write(predictions, rows), format_name="gemini-basketball")
