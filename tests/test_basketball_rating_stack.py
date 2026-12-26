import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

from scripts import evaluate_basketball_rating_stack as stack


def league(n_days=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i, day in enumerate(pd.date_range("2024-10-01", periods=n_days, freq="3D").strftime("%Y-%m-%d")):
        order = rng.permutation(8)
        for j in range(4):
            rows.append(dict(event_id=f"{i:03d}{j}", season="2024-25" if i < 40 else "2025-26", day=day,
                             home=f"t{order[2 * j]}", away=f"t{order[2 * j + 1]}", neutral=False,
                             home_points=int(rng.normal(83, 9)), away_points=int(rng.normal(79, 9))))
    return pd.DataFrame(rows)


def synthetic(years, signal=.6, n=600):
    """The base misses a term that margin carries, so a stack has something to find."""
    rng = np.random.default_rng(3)
    parts = []
    for year in years:
        base, margin = rng.uniform(.2, .9, n), rng.normal(size=n)
        noise = {name: rng.normal(size=n) for name in ("home_edge", *stack.CONTEXT)}
        parts.append(pd.DataFrame(dict(
            league=np.where(np.arange(n) % 5 == 0, "E", "NBA"), year=year, base=base, log_odds=logit(base),
            margin=margin, y=(rng.random(n) < expit(logit(base) + signal * margin)).astype(int),
            day=[f"{year}-{10 + i % 3}-{1 + i % 28:02d}" for i in range(n)], **noise)))
    return pd.concat(parts, ignore_index=True)


def test_first_update_and_cap():
    ratings = stack.MarginRatings()
    ratings.learn("a", "b", 60)
    step = stack.LEARN * (stack.MARGIN_CAP - stack.HOME_START)
    assert ratings.rating["a"] == pytest.approx([step, .7 * step])
    assert ratings.rating["b"] == pytest.approx([-.7 * step, -step])
    assert ratings.margin("a", "b") == pytest.approx(2 * step)
    assert ratings.home_edge("a") == pytest.approx(.3 * step) and ratings.home_edge("a", True) == 0
    ratings.start("x")
    ratings.start("y")
    assert ratings.margin("a", "b") == pytest.approx(2 * step * stack.CARRY)


def test_neutral_games_teach_no_home_advantage():
    ratings = stack.MarginRatings()
    ratings.learn("a", "b", 10, neutral=True)
    assert ratings.home_edge("a") == 0 and ratings.home == stack.HOME_START
    assert ratings.margin("a", "b", True) == pytest.approx(2.)


def test_results_from_the_same_day_or_later_never_change_a_feature():
    games = league()
    day = games.day.unique()[30]
    changed = games.copy()
    changed.loc[changed.day >= day, ["home_points", "away_points"]] = [120, 60]
    before, after = (stack.rating_features(frame).set_index("event_id") for frame in (games, changed))
    known = games.loc[games.day <= day, "event_id"]
    pd.testing.assert_frame_equal(before.loc[known], after.loc[known])
    assert not before.margin.equals(after.margin)  # the change is visible afterwards


def test_later_games_never_change_a_feature_and_row_order_is_irrelevant():
    games = league()
    part = games[games.day <= games.day.unique()[30]]
    full = stack.rating_features(games).set_index("event_id")
    pd.testing.assert_frame_equal(full.loc[part.event_id],
                                  stack.rating_features(part.sample(frac=1, random_state=1)).set_index("event_id"))


def test_rest_back_to_back_and_load():
    days = ["2024-10-01", "2024-10-02", "2024-10-05", "2024-10-20"]
    games = pd.DataFrame([dict(event_id=str(i), season="2024-25", day=day, home="a", away=f"x{i}", neutral=False,
                               home_points=80, away_points=70) for i, day in enumerate(days)])
    rows = stack.rating_features(games)
    assert rows.rest_home.tolist() == [7, 1, 3, 7] and rows.b2b_home.tolist() == [0, 1, 0, 0]
    assert rows.games7_home.tolist() == [0, 1, 2, 0] and set(rows.rest_away) == {7}
    assert rows.stage.tolist() == pytest.approx([0, 1 / 240, 4 / 240, 19 / 240])


def test_forward_trains_only_on_earlier_seasons_and_dates(monkeypatch):
    data = synthetic((2020, 2021, 2022))
    data.loc[(data.year == 2020) & (data.index % 2 == 0), "day"] = "2021-10-05"  # a season that ended late

    class Spy:
        def __init__(self, train, columns, strength):
            self.train = train

        def predict(self, test):
            assert len(self.train) and self.train.day.max() < test.day.min() and self.train.year.max() < test.year.min()
            return np.full(len(test), .5)
    monkeypatch.setattr(stack, "Stack", Spy)
    rows, p = stack.forward(data, ("margin",), 1., [2021, 2022])
    assert len(p) == 1200 and set(rows.year) == {2021, 2022}


def test_strong_penalty_returns_the_base_and_signal_is_found():
    data = synthetic(range(2015, 2025))
    assert stack.Stack(data, ("log_odds", "margin"), 1e12).predict(data) == pytest.approx(data.base, abs=1e-6)
    selection = stack.choose(data)
    assert selection["candidate"] != "recalibration"
    assert selection["lock_2024_25"][selection["candidate"]]["log_loss"] < selection["base"]["lock_log_loss"]


def test_selection_refuses_the_confirmation_season():
    with pytest.raises(ValueError):
        stack.choose(synthetic((2024, 2025)))


def test_evaluate_uses_identical_games():
    selection = dict(candidate="margin", lock_2024_25={name: dict(strength=10.) for name in stack.CANDIDATES})
    result = stack.evaluate(synthetic(range(2020, 2026), n=2000), selection)
    assert result["pooled"]["games"] == 2000 == sum(part["games"] for part in result["leagues"].values())
    assert result["descriptive_only"]["without_nba"] == result["leagues"]["E"]
    assert result["decision"]["passed"]


def test_confident_picks_count_both_sides():
    row = stack.confident(np.array([.8, .2, .6, .75]), np.array([1., 0., 1., 1.]))
    assert (row["n"], row["hits"]) == (3, 2)


def test_decision_needs_both_conditions():
    def pooled(high, correct):
        return dict(stack_minus_base=dict(log_loss=dict(ci95=[-.01, high])),
                    arms=dict(base=dict(correct=10), stack=dict(correct=correct)))
    assert stack.decide(pooled(-.001, 10))["passed"]
    assert not stack.decide(pooled(.001, 12))["passed"] and not stack.decide(pooled(-.001, 9))["passed"]
