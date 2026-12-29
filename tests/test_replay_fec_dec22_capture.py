from types import SimpleNamespace

import pytest

from bbtahmin.quality import timestamp
from scripts.replay_fec_dec22_capture import SOURCE, match, metrics, subset


def case():
    start = "2026-12-22T17:00:00Z"
    freeze = "2026-12-16T02:36:00Z"
    captured = "2026-12-22T20:30:00Z"
    pair = dict(event_id="FEC_F135721", home="H", away="A", scheduled_tip_utc=start,
                reference_frozen_at=freeze, reference_sha256="hash", reference_home=.4, candidate_home=.45)
    game = SimpleNamespace(league="FEC", event_id=pair["event_id"], start=timestamp(start),
                           known_at=timestamp(captured), frozen_at=timestamp(freeze),
                           probabilities=(.4, .6), fixture=dict(home="H", away="A"),
                           final_score=(75, 68), outcome=0)
    archive = dict(lig="FEC", sezon="2026-27", source="fiba-public-page", source_url=SOURCE,
                   mac_id=pair["event_id"], tarih_utc=start, ev="H", dep="A", ev_skor=75, dep_skor=68,
                   captured_at_utc="2026-12-23T08:27:00Z")
    return pair, game, "hash", archive, timestamp("2026-12-23T08:31:00Z")


def test_capture_preview_preserves_both_probabilities_and_reports_miss():
    row = match(*case())
    assert row["score"] == [75, 68]
    assert metrics([row], "reference_home")["correct"] == 0
    assert metrics([row], "candidate_home")["brier"] == pytest.approx(.55**2)


@pytest.mark.parametrize("change", ["teams", "score", "boolean_score", "kickoff", "source",
                                    "season", "checksum", "probability", "late_capture", "early_final",
                                    "identity", "late_freeze", "outcome"])
def test_rejects_disagreement(change):
    pair, game, checksum, archive, cutoff = case()
    if change == "teams":
        archive["ev"] = "A"
    elif change == "score":
        archive["ev_skor"] = 74
    elif change == "boolean_score":
        archive["ev_skor"] = True
    elif change == "kickoff":
        archive["tarih_utc"] = "2026-12-22T17:30:00Z"
    elif change == "source":
        archive["source_url"] = "https://example.invalid"
    elif change == "season":
        archive["sezon"] = "2025-26"
    elif change == "checksum":
        checksum = "other"
    elif change == "probability":
        game.probabilities = (.41, .59)
    elif change == "late_capture":
        archive["captured_at_utc"] = "2026-12-23T09:00:00Z"
    elif change == "early_final":
        game.known_at = game.start
    elif change == "identity":
        game.event_id = "other"
    elif change == "late_freeze":
        game.frozen_at = game.start
        pair["reference_frozen_at"] = pair["scheduled_tip_utc"]
    elif change == "outcome":
        game.outcome = 1
    with pytest.raises(ValueError):
        match(pair, game, checksum, archive, cutoff)


def test_changed_manifest_refused():
    with pytest.raises(ValueError, match="Changed preregistered census"):
        subset({"payload_sha256": "wrong", "rows": []})
