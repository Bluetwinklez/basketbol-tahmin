import numpy as np
import pandas as pd
import pytest

from scripts import evaluate_football_rating_stack as stack


def league(n_days=60, seed=0, league="EN1", start="2024-08-10"):
    rng = np.random.default_rng(seed)
    rows = []
    for i, day in enumerate(pd.date_range(start, periods=n_days, freq="4D").strftime("%Y-%m-%d")):
        order = rng.permutation(8)
        for j in range(4):
            rows.append(dict(event_id=f"{league}{i:03d}{j}", league=league, season="2024-25", date=day,
                             home=f"t{order[2 * j]}", away=f"t{order[2 * j + 1]}",
                             home_goals=int(rng.poisson(1.5)), away_goals=int(rng.poisson(1.2))))
    return pd.DataFrame(rows)


def synthetic(signal=.6, n=600, years=range(2012, 2025)):
    """The base misses a term that pi carries, so a stack has something to find."""
    rng = np.random.default_rng(3)
    parts = []
    for year in years:
        base = rng.dirichlet((8, 5, 6), n)
        pi = rng.normal(size=n)
        truth = stack.softmax(np.log(base) + signal * pi[:, None] * np.array([1, 0, -1]))
        y = np.array([rng.choice(3, p=p) for p in truth])
        parts.append(pd.DataFrame(dict(
            league=np.where(np.arange(n) % 5 == 0, "BR1", "EN1"), year=year, y=y, base=base.tolist(), pi=pi,
            date=[f"{year}-{9 + i % 3:02d}-{1 + i % 28:02d}" for i in range(n)],
            elo=rng.normal(size=n), rest_home=7., rest_away=7., stage=.5, log_home=np.log(base[:, 0] / base[:, 1]),
            log_away=np.log(base[:, 2] / base[:, 1]), home_goals=(y == 0) * 1, away_goals=(y == 2) * 1)))
    return pd.concat(parts, ignore_index=True)


def test_pi_rating_first_update_matches_the_published_form():
    pi = stack.PiRatings()
    pi.learn("a", "b", 3, 1)
    step = .035 * 3 * np.log10(3)
    assert pi.rating["a"] == pytest.approx([step, .7 * step])
    assert pi.rating["b"] == pytest.approx([-.7 * step, -step])
    assert pi.value("a", "b") == pytest.approx(2 * (10 ** (step / 3) - 1))


def test_goal_elo_moves_more_after_a_bigger_win():
    elo = stack.GoalElo()
    elo.learn("a", "b", 3, 0)
    assert elo.rating["a"] == pytest.approx(10 * 4 * .5) and elo.rating["b"] == -elo.rating["a"]


@pytest.mark.parametrize("monthly", [False, True])
def test_results_from_the_same_day_or_later_never_change_a_feature(monthly):
    games = league()
    day = games.date.unique()[30]
    changed = games.copy()
    later = changed.date >= day
    changed.loc[later, ["home_goals", "away_goals"]] = [9, 0]
    before, after = (stack.rating_features(frame, monthly).set_index("event_id") for frame in (games, changed))
    known = games.loc[games.date <= day, "event_id"]
    pd.testing.assert_frame_equal(before.loc[known], after.loc[known])
    assert not before.pi.equals(after.pi)  # the change is visible afterwards


def test_monthly_ratings_stay_fixed_inside_a_month():
    games = league()
    changed = games.copy()
    month = games.date.str[:7] == "2024-10"
    changed.loc[month, ["home_goals", "away_goals"]] = [9, 0]
    before, after = (stack.rating_features(frame, True).set_index("event_id") for frame in (games, changed))
    known = games.loc[games.date < "2024-11-01", "event_id"]
    pd.testing.assert_frame_equal(before.loc[known], after.loc[known])


def test_rest_and_stage_start_at_the_season_opening():
    rows = stack.rating_features(league())
    assert set(rows.rest_home[:4]) == {stack.REST_CAP} and set(rows.stage[:4]) == {0}
    assert rows.rest_home.iloc[-1] == 4


def test_forward_never_trains_on_the_tested_season_or_later(monkeypatch):
    data = synthetic(years=(2020, 2021, 2022))
    data.loc[(data.year == 2021) & (data.league == "BR1"), "date"] = "2021-03-01"
    data.loc[(data.year == 2020) & (data.league == "EN1") & (data.index % 2 == 0), "date"] = "2021-05-01"
    seen = []

    class Spy:
        def __init__(self, train, columns, strength):
            self.train = train

        def predict(self, test):
            seen.append(True)
            assert self.train.date.max() < test.date.min() and self.train.year.max() < test.year.min()
            return np.full((len(test), 3), 1 / 3)
    monkeypatch.setattr(stack, "Stack", Spy)
    index, _ = stack.forward(data, ("pi",), 1., [2021, 2022])
    assert len(seen) == 4 and sorted(index) == list(data.index[data.year > 2020])


def test_strong_penalty_returns_the_base_and_signal_is_found():
    data = synthetic()
    p = stack.Stack(data, ("log_home", "pi"), 1e12).predict(data)
    assert p == pytest.approx(np.array(data.base.tolist()), abs=1e-6)
    selection = stack.choose(data)
    assert selection["candidate"] != "recalibration"
    assert selection["lock_2024_25"][selection["candidate"]]["log_loss"] < selection["base"]["lock_log_loss"]


def test_selection_refuses_the_confirmation_season():
    with pytest.raises(ValueError):
        stack.choose(synthetic(years=range(2020, 2026)))


def test_evaluate_uses_identical_games():
    data = synthetic(years=range(2020, 2026))
    selection = dict(candidate="pi", lock_2024_25={name: dict(strength=10.) for name in stack.CANDIDATES})
    policy = stack.load_policy(stack.ROOT / "docs/kanit/target_picks/policy.json")
    result = stack.evaluate(data, data, selection, policy)
    assert result["pooled"]["games"] == 600 == sum(part["games"] for part in result["leagues"].values())
    assert result["descriptive_only"]["chosen_with_monthly_ratings"] == result["pooled"]
    assert result["decision"]["passed"]


def test_decision_needs_both_conditions():
    def pooled(high, correct):
        return dict(stack_minus_base=dict(log_loss=dict(ci95=[-.01, high])),
                    arms=dict(base=dict(correct=10), stack=dict(correct=correct)))
    assert stack.decide(pooled(-.001, 10))["passed"]
    assert not stack.decide(pooled(.001, 12))["passed"] and not stack.decide(pooled(-.001, 9))["passed"]


def test_uncommitted_selection_is_refused(tmp_path):
    (tmp_path / "selection.json").write_text("{}")
    assert not stack.committed(tmp_path / "selection.json")
