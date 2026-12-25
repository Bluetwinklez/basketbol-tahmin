from copy import deepcopy

import pandas as pd
import pytest

from scripts.audit_football_dec26_fresh_history import compare

START = "2026-12-26T12:30:00+00:00"
CAPTURE = pd.Timestamp("2026-12-25T19:00Z")


def record(recorded):
    return dict(recorded_at_utc=recorded, payload_sha256="p", archive_sha256="a", source_code_sha256="c",
                fixture=dict(event_id="id", league="EN1", home="h", away="a", verified_start_utc=START,
                             independent_fixture=dict(provider_event_id="x", provider_home_id="h", provider_away_id="a")),
                prediction=dict(probabilities=dict(home=.4, draw=.3, away=.3), model="opponent",
                                training_games=100, training_cutoff_exclusive="2026-12-25"))


def test_later_record_requires_same_ordered_id_and_time():
    old, new = record("2026-12-20T10:00Z"), record("2026-12-25T19:01Z")
    assert compare(old, new, CAPTURE)["max_change"] == 0
    wrong = deepcopy(new)
    wrong["fixture"]["independent_fixture"]["provider_away_id"] = "other"
    with pytest.raises(ValueError, match="fixture changed"):
        compare(old, wrong, CAPTURE)
    for t in ("2026-12-25T18:59Z", START):
        with pytest.raises(ValueError, match="pregame"):
            compare(old, record(t), CAPTURE)


def test_invalid_probabilities_rejected():
    old, new = record("2026-12-20T10:00Z"), record("2026-12-25T19:01Z")
    new["prediction"]["probabilities"]["away"] = .4
    with pytest.raises(ValueError, match="probability"):
        compare(old, new, CAPTURE)
