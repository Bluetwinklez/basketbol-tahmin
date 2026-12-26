import numpy as np
import pandas as pd
import pytest

from bbtahmin.ozellik import EXTENDED_FEATURES, FEATURES, build_features
from scripts import evaluate_basketball_lead_time as lead

COLUMNS = [*FEATURES, *EXTENDED_FEATURES, "elo_p"]


def league(seasons=("2023-24", "2024-25"), n_days=45, seed=0):
    """Eight teams that play every second day."""
    rng, rows = np.random.default_rng(seed), []
    for season in seasons:
        for i, day in enumerate(pd.date_range(f"{season[:4]}-10-01 18:00", periods=n_days, freq="2D", tz="UTC")):
            order = rng.permutation(8)
            for j in range(4):
                rows.append(dict(mac_id=f"{season}{i:03d}{j}", lig="E", sezon=season, tarih_utc=day,
                                 ev=f"t{order[2 * j]}", dep=f"t{order[2 * j + 1]}", tarafsiz_saha=False,
                                 ev_skor=int(rng.normal(84, 9)) * 2 + 1, dep_skor=int(rng.normal(80, 9)) * 2))
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def games():
    return league()


@pytest.fixture(scope="module")
def target(games):
    return games.mac_id.iloc[-10]


def test_fresh_replay_equals_the_production_walk_forward(games):
    fresh = lead.as_known(games, "2024-25", lead.FRESH)
    full = build_features(games).set_index("mac_id").loc[fresh.index]
    assert np.array_equal(fresh[COLUMNS].to_numpy(float), full[COLUMNS].to_numpy(float))


def test_stale_ignores_every_result_newer_than_six_days(games, target):
    day = games.tarih_utc.dt.floor("D")
    gap = (day[games.mac_id == target].iloc[0] - day).dt.days
    before = {arm: lead.as_known(games, "2024-25", days).loc[target, COLUMNS].astype(float)
              for arm, days in (("fresh", lead.FRESH), ("stale", lead.STALE))}

    def after(mask, days):
        changed = games.copy()
        changed.loc[mask, ["ev_skor", "dep_skor"]] = [150, 60]
        return lead.as_known(changed, "2024-25", days).loc[target, COLUMNS].astype(float)
    assert after(gap < 6, lead.STALE).equals(before["stale"])
    assert not after(gap == 6, lead.STALE).equals(before["stale"])
    assert after(gap < 1, lead.FRESH).equals(before["fresh"])
    assert not after((gap >= 1) & (gap < 6), lead.FRESH).equals(before["fresh"])


def test_stale_drops_recent_games_from_ratings_form_rest_and_load(games, target):
    """The games inside the window are deleted by hand, so the production builder never sees them."""
    day = games.tarih_utc.dt.floor("D")
    row = games.mac_id == target
    gap = (day[row].iloc[0] - day).dt.days
    by_hand = build_features(games[(gap >= 6) | row]).set_index("mac_id").loc[target, COLUMNS].astype(float)
    stale, fresh = (lead.as_known(games, "2024-25", days).loc[target, COLUMNS].astype(float)
                    for days in (lead.STALE, lead.FRESH))
    assert stale.equals(by_hand)
    for name in ("elo_diff", "rmarj_04", "rmarj_12", "margin_diff", "total_mean", "season_margin_diff"):
        assert stale[name] != fresh[name]
    # One team is given a game on each of the two previous days, which only FRESH may count.
    home = games.loc[row, "ev"].iloc[0]
    extra = games[row].iloc[[0, 0]].assign(
        mac_id=["x1", "x2"], tarih_utc=[day[row].iloc[0] - pd.Timedelta(hours=h) for h in (6, 30)],
        ev=home, dep="visitor", ev_skor=90, dep_skor=80)
    crowded = pd.concat([games[~gap.between(1, 5)], extra], ignore_index=True)
    stale, fresh = (lead.as_known(crowded, "2024-25", days).loc[target] for days in (lead.STALE, lead.FRESH))
    assert fresh.back_to_back_diff == 1 and stale.back_to_back_diff == 0
    assert fresh.load7_diff == stale.load7_diff + 2 and fresh.games_diff == stale.games_diff + 2
    assert fresh.rest_diff == 1 - 6 and stale.rest_diff == 0


def test_only_the_predicted_season_is_swapped(games):
    x = build_features(games)
    changed = lead.swap(games, x, "2024-25", lead.as_known(games, "2024-25", lead.STALE))
    old = (games.sezon == "2023-24").to_numpy()
    assert changed[old].equals(x[old])
    assert changed.columns.equals(x.columns) and changed.mac_id.equals(x.mac_id)
    assert not changed[~old].equals(x[~old])


def test_dropped_counts_games_one_to_five_days_back(games, target):
    counts = lead.dropped(games, "2024-25")
    ids = games.mac_id[games.sezon == "2024-25"].tolist()
    assert counts[ids.index(target)].tolist() == [2, 2]
    assert counts[0].tolist() == [0, 0]


def test_the_bar_needs_both_conditions():
    def pooled(high, fresh, stale):
        return dict(fresh_minus_stale=dict(log_loss=dict(ci95=[-.1, high])),
                    arms=dict(fresh=dict(correct=fresh), stale=dict(correct=stale)))
    assert lead.decide(pooled(-.001, 10, 10))["passed"]
    assert not lead.decide(pooled(0., 11, 10))["passed"]
    assert not lead.decide(pooled(-.001, 9, 10))["passed"]


def test_compare_is_paired_and_signed_fresh_minus_stale():
    rows = pd.DataFrame(dict(day=["a", "a", "b", "b"], y=[1, 0, 1, 1], fresh=[.8, .2, .9, .6], stale=[.6, .4, .4, .6]))
    result = lead.compare(rows)
    assert result["arms"]["fresh"]["correct"] == 4 and result["arms"]["stale"]["correct"] == 3
    assert result["changed_picks"] == 1 and result["fresh_minus_stale"]["log_loss"]["delta"] < 0
    assert result["arms"]["fresh"]["picks_at_least_75"]["n"] == 3
