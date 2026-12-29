import pytest

from scripts.score_pt1_frozen_benchmark import league_score, metrics


def html(status, title="SC Braga - Académico", score="3 - 2"):
    return (f"<title>Liga Portugal - {title}</title>"
            '<div class="container-date"><span>ter. 22 dez 18h45</span></div>'
            f'<div class="match-item-row-score {status}"><div class="match-item-5">{score}</div></div>')


def test_exact_finished_identity():
    assert league_score(html("finished"), "SC Braga", "Académico") == [3, 2]


@pytest.mark.parametrize("body", [html("live"), html("finished", "Another fixture"), html("finished", score="?")])
def test_no_live_or_wrong_fixture(body):
    with pytest.raises(ValueError):
        league_score(body, "SC Braga", "Académico")


def test_metrics_include_draw_probability_without_forcing_picks():
    row = {"p": {"home": .5, "draw": .3, "away": .2}, "outcome": "draw"}
    x = metrics([row], "p")
    assert x["correct"] == 0 and x["brier"] == pytest.approx(.78)
