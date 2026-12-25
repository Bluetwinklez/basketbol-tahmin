import copy

import pytest

from scripts.audit_football_dec26_refresh import CLASSES, EXPECTED, compare


def receipt(observation):
    rows = []
    for league, count in EXPECTED.items():
        for i in range(count):
            key = f"{league}:{i}"
            p = dict(zip(CLASSES, (.45, .25, .30), strict=True))
            rows.append(dict(event_id=key, provider_event_id=key, league=league,
                             start_utc="2026-12-26T12:30:00+00:00", home="H", away="A",
                             reference_recorded_at_utc="2026-12-20T00:00:00+00:00",
                             reference_payload_sha256=key, provider_id="100",
                             reference=p, market=p.copy(), fixed_blend=p.copy(),
                             observed_at_utc=observation))
    return dict(status="pregame_research_only", scored=0, pairs=rows,
                source_evidence={k: {"observed_at_utc": observation} for k in EXPECTED})


def snapshots():
    return receipt("2026-12-23T00:00:00+00:00"), receipt("2026-12-25T00:00:00+00:00")


def test_complete_cohort_and_change():
    a, b = snapshots()
    result = compare(a, b)
    assert result["summary"]["all"]["n"] == 19
    assert result["summary"]["all"]["market"]["vectors_changed"] == 0
    row = b["pairs"][0]
    row["market"] = dict(zip(CLASSES, (.30, .25, .45), strict=True))
    w = [row["reference"][k] ** .1 * row["market"][k] ** .9 for k in CLASSES]
    row["fixed_blend"] = dict(zip(CLASSES, [x / sum(w) for x in w], strict=True))
    result = compare(a, b)
    assert result["summary"]["EN1"]["market"]["top_classes_changed"] == 1
    assert result["summary"]["all"]["fixed_blend"]["vectors_changed"] == 1


@pytest.mark.parametrize("field,value", [
    ("reference_payload_sha256", "changed"), ("home", "wrong"),
    ("observed_at_utc", "2026-12-26T12:30:00+00:00"),
    ("event_id", "unknown"), ("fixed_blend", {"home": .5, "draw": .2, "away": .3}),
])
def test_reject_changed_inputs(field, value):
    a, b = snapshots()
    b["pairs"][0][field] = value
    with pytest.raises(ValueError):
        compare(a, b)


def test_reject_duplicate_missing_and_old_observation():
    a, b = snapshots()
    bad = copy.deepcopy(b)
    bad["pairs"][1] = bad["pairs"][0]
    with pytest.raises(ValueError):
        compare(a, bad)
    bad = copy.deepcopy(b)
    bad["pairs"].pop()
    with pytest.raises(ValueError):
        compare(a, bad)
    with pytest.raises(ValueError):
        compare(b, a)
