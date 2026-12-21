from datetime import datetime

import pytest

from scripts.audit_tr1_week16_pending import metrics, tff_result

ROW = """<tr><td>20.12.2026 16:00</td><td>SAMSUNSPOR A.Ş.</td>
<td>1 - 1</td><td>GAZİANTEP FUTBOL KULÜBÜ A.Ş.</td>
<td><a href="Default.aspx?pageId=29&amp;macId=317927">Detaylar</a></td></tr>"""
SIDES = ("SAMSUNSPOR A.Ş.", "GAZİANTEP FUTBOL KULÜBÜ A.Ş.")


def test_exact_tff_fixture_matches_as_istanbul_local_time():
    start, score = tff_result(f"<table>{ROW}</table>".encode(), "317927", *SIDES)
    assert start == datetime.fromisoformat("2026-12-20T13:00:00+00:00")
    assert score == (1, 1)


@pytest.mark.parametrize("row", [ROW*2, ROW.replace("1 - 1", "-"),
                                ROW.replace("GAZİANTEP FUTBOL KULÜBÜ A.Ş.", "Another club")])
def test_ambiguous_unscored_or_wrong_team_fixture_is_held(row):
    with pytest.raises(ValueError):
        tff_result(f"<table>{row}</table>".encode(), "317927", *SIDES)


def test_draw_counts_in_original_denominator():
    stats = metrics([dict(correct=False, actual="draw", brier=.7, log_loss=1.5),
                     dict(correct=True, actual="home", brier=.1, log_loss=.1)])
    assert (stats["n"], stats["actual_draws"], stats["correct"], stats["accuracy"]) == (2, 1, 1, .5)
