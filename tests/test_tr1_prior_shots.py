import re

import pandas as pd
import pytest

from scripts import evaluate_tr1_prior_shots as research

TOTAL = (38, 20, 10, 8, 62, 28)


def shots_record(covered="38", shots="152"):
    return {
        **dict(zip(research.FIELDS, map(str, TOTAL), strict=True)),
        "Matches with shots on target": covered,
        "Shots on target": shots,
    }


def test_only_prior_season_and_earlier_finished_date_can_supply_shots():
    season, club = "2024-25", "galatasaray"
    archive = {"2023-24": {club: TOTAL}}
    index = {("2023-24", club): shots_record(), (season, club): shots_record(shots="900")}
    assert research.lookup_shots(index, archive, season, club, "2024-08-09") == 4
    index[(season, club)]["Shots on target"] = "1"
    assert research.lookup_shots(index, archive, season, club, "2024-08-09") == 4
    assert research.lookup_shots(index, archive, season, club, "2024-07-01") is None
    del index[("2023-24", club)]
    assert research.lookup_shots(index, archive, season, club, "2024-08-09") is None


@pytest.mark.parametrize(("covered", "shots", "totals"), [
    ("30", "120", TOTAL), ("39", "160", TOTAL), ("38", "-1", TOTAL),
    ("38", "152", (38, 20, 10, 8, 62, 29)), ("38", "", TOTAL),
])
def test_bad_coverage_or_unreconciled_totals_use_exact_reference(covered, shots, totals):
    x = research.lookup_shots(
        {("2023-24", "galatasaray"): shots_record(covered, shots)},
        {"2023-24": {"galatasaray": totals}}, "2024-25", "galatasaray", "2024-09-01",
    )
    assert x is None
    assert research.compare_probabilities([.4, .35, .25], x, .2) == [.4, .35, .25]


def test_tff_final_table_fields_use_named_counters_and_ignore_negative_goal_difference():
    def build_row(club):
        cells = dict(zip(research.TFF_FIELDS, (34, 7, 12, 15, 20, 31), strict=True))
        cells["Label5"] = -11
        spans = "".join(f'<span id="grvACetvel_ctl01_{tag}">{value}</span>'
                        for tag, value in reversed(list(cells.items())))
        return f'<tr><a id="ctnr_m_1768_42_grvACetvel_ctl01_lnkTakim" href="?kulupID={club}">A</a>{spans}</tr>'

    clubs = list(research.TFF_CLUBS)[:18]
    table = "".join(map(build_row, clubs))
    assert len(research.tff_table(table.encode(), "2025-26")) == 18
    assert research.tff_table(table.encode(), "2025-26")["galatasaray"] == (34, 7, 12, 15, 20, 31)
    with pytest.raises(ValueError, match="complete official"):
        research.tff_table(re.sub(r"<tr>.*?</tr>", "", table, count=1).encode(), "2025-26")


def test_same_day_and_later_scores_do_not_change_prior_forecast_and_missing_team_is_kept():
    games = [
        dict(league="TR1", season="2023-24", status="final",
             date=d.strftime("%Y-%m-%d"), home="a", away="b", home_goals=2, away_goals=1,
             event_id=f"old-{i}")
        for i, d in enumerate(pd.date_range("2024-01-01", periods=110))
    ]
    for uid, date in (("selected", "2024-08-10"), ("later", "2024-08-11")):
        games.append(dict(games[0], season="2024-25", date=date, event_id=uid))
    frame = pd.DataFrame(games)
    before = research.replay(frame, "2024-25", {}, {})
    assert len(before) == 2
    assert before[0]["edge"] is None
    frame.loc[frame.event_id.isin(["selected", "later"]), "away_goals"] = 5
    after = research.replay(frame, "2024-25", {}, {})
    assert before[0]["p"] == after[0]["p"]
    assert before[0]["y"] != after[0]["y"]
