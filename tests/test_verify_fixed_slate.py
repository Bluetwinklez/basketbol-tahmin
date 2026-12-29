import math
import pytest
from scripts.verify_fixed_slate import event_map, identity, metrics, score


def event(name="STATUS_FULL_TIME", complete=True, reverse=False):
    sides = [
        {"homeAway": "home", "id": "1", "score": "2"},
        {"homeAway": "away", "id": "2", "score": "1"},
    ]
    if reverse:
        sides.reverse()
    return {
        "id": "game1",
        "date": "2026-12-26T15:00Z",
        "competitions": [
            {
                "status": {"type": {"name": name, "completed": complete}},
                "competitors": sides,
            }
        ],
    }


def test_identity_invariant_to_array_order_but_not_team_swap():
    assert identity(event()) == identity(event(reverse=True))
    e = event()
    e["competitions"][0]["competitors"][0]["id"] = "3"
    assert identity(e) != identity(event())


def test_pending_and_non_regulation_status_not_counted():
    assert score(event()) == (2, 1)
    assert score(event("STATUS_SCHEDULED", False)) is None
    assert score(event("STATUS_FULL_TIME", False)) is None
    assert score(event("STATUS_FINAL_PEN", True)) is None


def test_duplicate_provider_event_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        event_map({"events": [event(), event()]})


def test_metrics_three_way_not_double_chance():
    rows = [
        {"outcome": "draw", "p": {"home": 0.5, "draw": 0.3, "away": 0.2}},
        {"outcome": "away", "p": {"home": 0.1, "draw": 0.2, "away": 0.7}},
    ]
    m = metrics(rows, "p")
    assert m["correct"] == 1 and m["n"] == 2 and m["draws"] == 1 and m["draw_hits"] == 0
    assert m["brier"] == pytest.approx(
        (0.5**2 + 0.7**2 + 0.2**2 + 0.1**2 + 0.2**2 + 0.3**2) / 2
    )
    assert m["log_loss"] == pytest.approx(-math.log(0.3 * 0.7) / 2)


def test_invalid_probability_rejected():
    with pytest.raises(ValueError, match="invalid probability"):
        metrics(
            [{"outcome": "home", "p": {"home": 0.9, "draw": 0.5, "away": 0.5}}], "p"
        )


def test_official_score_and_ordered_teams():
    from scripts.verify_fixed_slate import check_official_row

    record = {
        "official_match_id": "2645359",
        "home": "Fulham FC",
        "away": "Brighton & Hove Albion FC",
        "score": [0, 4],
    }
    check_official_row("2645359 Fulham 0–4 Brighton and Hove Albion FT", record)
    with pytest.raises(ValueError, match="ordered team"):
        check_official_row("2645359 Brighton and Hove Albion 0–4 Fulham FT", record)
    with pytest.raises(ValueError, match="row mismatch"):
        check_official_row("2645359 Fulham 1–4 Brighton and Hove Albion FT", record)
