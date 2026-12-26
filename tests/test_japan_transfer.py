"""Synthetic games only; nothing here reads the Japanese archives."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import evaluate_japan_transfer as study  # noqa: E402

SEASONS = (("2023-24", "2023-10-01"), ("2024-25", "2024-10-01"), ("2025-26", "2025-10-01"),
           ("2026-27", "2026-10-01"))


def league_games():
    rng, rows = np.random.default_rng(7), []
    teams = [f"T{i}" for i in range(8)]
    for season, start in SEASONS:
        for day in range(45):
            order = list(rng.permutation(teams))
            if season == "2026-27":
                order = ["NEW" if t == "T7" else t for t in order]
            for i in range(4):
                home, away = order[2 * i], order[2 * i + 1]
                margin = int(rng.integers(1, 25)) * (1 if rng.random() < .6 else -1)
                rows.append(dict(mac_id=f"JP_B1_{len(rows):05d}", lig="JP_B1", sezon=season,
                                 tarih_utc=pd.Timestamp(start, tz="UTC") + pd.Timedelta(days=2 * day, hours=5 + i),
                                 ev=home, dep=away, ev_skor=80 + max(margin, 0), dep_skor=80 - min(margin, 0),
                                 tarafsiz_saha=False, competition_code="JP_PREMIER" if season >= "2026-27" else "JP_B1",
                                 source_division=1, source_event=2))
    return pd.DataFrame(rows)


def test_later_results_do_not_change_a_probability():
    games = league_games()
    before, info = study.season_frame("JP_B1", games)
    cut = before.day.iloc[len(before) // 2]
    changed = games.copy()
    late = changed.tarih_utc.dt.strftime("%Y-%m-%d") >= cut
    changed.loc[late, ["ev_skor", "dep_skor"]] = changed.loc[late, ["dep_skor", "ev_skor"]].to_numpy()
    after, again = study.season_frame("JP_B1", changed)
    # Includes the games of the first changed day: same-day results are never inputs.
    known = before.day <= cut
    np.testing.assert_allclose(before.p[known], after.p[known])
    np.testing.assert_allclose(before.baseline[known], after.baseline[known])
    assert not np.allclose(before.p[~known], after.p[~known])
    assert info["selected"] == again["selected"] and info["selection_log_loss"] == again["selection_log_loss"]
    assert info["previous_season"] == "2025-26" and info["final_training_games"] == 540


def test_season_frame_matches_production_walk_forward_on_an_unguarded_code():
    games = league_games()
    games["lig"] = "KBL"
    out, _, _ = study.asia_model.walk_forward("KBL", games)
    out = out[(out.variant == "selected_policy") & (out.sezon == "2026-27")].set_index("mac_id")
    frame, _ = study.season_frame("JP_B1", games)
    np.testing.assert_allclose(frame.p, out.p.loc[frame.mac_id])


def test_home_rate_uses_earlier_days_only():
    games = pd.DataFrame(dict(tarih_utc=pd.to_datetime(["2026-10-01T05:00Z", "2026-10-01T09:00Z", "2026-10-02T05:00Z",
                                                        "2026-10-03T05:00Z"]),
                              ev_skor=[90, 70, 90, 70], dep_skor=[80, 80, 80, 80]))
    rate = study.home_rate(games)
    assert rate.iloc[:2].isna().all() and rate.iloc[2:].tolist() == [.5, 2 / 3]


def test_new_clubs_are_those_absent_from_the_previous_season():
    frame, _ = study.season_frame("JP_B1", league_games())
    games = league_games().set_index("mac_id").loc[frame.mac_id]
    assert frame.new_club.tolist() == ((games.ev == "NEW") | (games.dep == "NEW")).tolist()


def rows(p, hits, misses):
    y = [int(p >= .5)] * hits + [int(p < .5)] * misses
    return pd.DataFrame(dict(p=p, y=y))


def test_picks_take_both_sides_from_the_minimum():
    frame = pd.concat([rows(.75, 3, 1), rows(.25, 2, 0), rows(.74, 5, 0)], ignore_index=True)
    assert study.picks(frame)["n"] == 6 and study.picks(frame)["hits"] == 5
    assert study.picks(rows(.6, 1, 0)) == dict(n=0, hits=0, hit_rate=None, ci95=None)


def judged(season, earlier, baseline=.5):
    current = season.assign(mac_id=range(len(season)), day=[f"d{i % 10:02d}" for i in range(len(season))],
                            month="2026-10", new_club=False, baseline=baseline)
    return study.judge(current, earlier)


def test_pass_needs_all_three_conditions():
    good = judged(rows(.8, 30, 0), rows(.8, 90, 5))
    assert good["passed"] and all(good["conditions"].values())
    assert not judged(rows(.8, 19, 0), rows(.8, 90, 5))["conditions"]["season_picks"]
    assert not judged(rows(.8, 20, 10), rows(.8, 900, 0))["conditions"]["season_picks"]
    assert not judged(rows(.8, 30, 0), rows(.8, 60, 0))["conditions"]["all_seasons_picks"]
    assert not judged(rows(.8, 30, 0), rows(.8, 60, 40))["conditions"]["all_seasons_picks"]
    worse = judged(rows(.8, 30, 0), rows(.8, 90, 5), baseline=.99)
    assert not worse["conditions"]["log_loss_beats_home_rate"] and not worse["passed"]


def test_identity_is_checked():
    games = league_games()
    study.check_identity({"JP_B1": games})
    with pytest.raises(ValueError, match="identity"):
        study.check_identity({"JP_B1": games.assign(competition_code="JP_B1")})
    other = games.assign(competition_code="JP_ONE", source_division=2, source_event=7)
    with pytest.raises(ValueError, match="both"):
        study.check_identity({"JP_B1": games, "JP_B2": other})


def test_one_run_only(tmp_path):
    (tmp_path / "result.json").write_text("{}")
    with pytest.raises(SystemExit, match="one run"):
        study.run(tmp_path / "result.json")
