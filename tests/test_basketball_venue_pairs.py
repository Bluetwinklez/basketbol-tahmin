"""Prospective census integrity and timing checks."""

from types import SimpleNamespace
import pandas as pd
import pytest

from bbtahmin.prospective import canonical
from scripts.freeze_basketball_venue_pairs import START, select, sha256
from scripts.evaluate_basketball_venue_bias import MIN_PRIOR

NOW = START - pd.Timedelta(hours=12)


def g(idx, known, *, outcome=0, league="KBL"):
    return SimpleNamespace(event_id=str(idx), league=league, known_at=known,
                           probabilities=(.48, .52), outcome=outcome)


def record(*, offset=2, tip=START, p=.48, event="100", league="KBL"):
    frozen = NOW - pd.Timedelta(hours=offset)
    result = {
        "spec": "prospective-v1", "recorded_at_utc": frozen.isoformat(),
        "forecasts": [{
            "fixture": {
                "league": league, "event_id": event, "home": "A", "away": "B",
                "start_utc": tip.isoformat(), "captured_at": frozen.isoformat(),
                "source_url": "https://example.com/example", "status": "scheduled",
            },
            "prediction": {"ev_kazanir": p},
        }],
    }
    result["payload_sha256"] = sha256(canonical(result)).hexdigest()
    return result


def test_earliest_and_fallback_even_when_candidate_has_no_history():
    first = record()
    second = record(offset=1, p=.7)
    rows = select([second, first, record(event="101")], [], now=NOW)
    assert len(rows) == 2
    assert rows[0]["reference_sha256"] == first["payload_sha256"]
    assert all(row["reference_home"] == row["candidate_home"] == .48 for row in rows)


def test_training_cutoff_is_reference_freeze_not_candidate_capture():
    frozen = NOW - pd.Timedelta(hours=2)
    before = frozen - pd.Timedelta(seconds=1)
    hist = [g(i, before) for i in range(MIN_PRIOR)]
    hist += [g(100, before, outcome=1), g(101, frozen, outcome=1),
             g(102, NOW, outcome=1), g(103, before, league="NBA", outcome=1)]
    row, = select([record()], hist, now=NOW)
    assert row["prior_same_league"] == MIN_PRIOR
    assert row["candidate_home"] > .5


@pytest.mark.parametrize("late", [START, START + pd.Timedelta(seconds=1)])
def test_cannot_freeze_partial_window(late):
    with pytest.raises(ValueError, match="whole window"):
        select([record(tip=START + pd.Timedelta(days=1))], [], now=late)


def test_future_reference_checksum_tampering_and_window_end():
    from scripts.freeze_basketball_venue_pairs import END

    with pytest.raises(ValueError, match="timing"):
        select([record(offset=-1)], [], now=NOW)
    altered = record()
    altered["forecasts"][0]["prediction"]["ev_kazanir"] = .9
    with pytest.raises(ValueError, match="checksum"):
        select([altered], [], now=NOW)
    assert len(select([record(), record(event="102", tip=END)], [], now=NOW)) == 1
