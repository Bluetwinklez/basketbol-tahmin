import numpy as np
import pandas as pd
import pytest

from bbtahmin import football_rating_stack as live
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
        truth = live.softmax(np.log(base) + signal * pi[:, None] * np.array([1, 0, -1]))
        y = np.array([rng.choice(3, p=p) for p in truth])
        parts.append(pd.DataFrame(dict(
            league=np.where(np.arange(n) % 5 == 0, "BR1", "EN1"), year=year, y=y, base=base.tolist(), pi=pi,
            date=[f"{year}-{9 + i % 3:02d}-{1 + i % 28:02d}" for i in range(n)],
            elo=rng.normal(size=n), rest_home=7., rest_away=7., stage=.5, log_home=np.log(base[:, 0] / base[:, 1]),
            log_away=np.log(base[:, 2] / base[:, 1]), home_goals=(y == 0) * 1, away_goals=(y == 2) * 1)))
    return pd.concat(parts, ignore_index=True)


def test_pi_rating_first_update_matches_the_published_form():
    pi = live.PiRatings()
    pi.learn("a", "b", 3, 1)
    step = .035 * 3 * np.log10(3)
    assert pi.rating["a"] == pytest.approx([step, .7 * step])
    assert pi.rating["b"] == pytest.approx([-.7 * step, -step])
    assert pi.value("a", "b") == pytest.approx(2 * (10 ** (step / 3) - 1))


def test_goal_elo_moves_more_after_a_bigger_win():
    elo = live.GoalElo()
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
    assert set(rows.rest_home[:4]) == {live.REST_CAP} and set(rows.stage[:4]) == {0}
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


def test_moved_code_gives_the_numbers_of_the_committed_study():
    """Expected values were computed with the study script as it was when evidence.json was written."""
    for monthly, pi, elo in ((False, 7.0029385414805425, -3.554143899719193), (True, 3.536113774091524, -5.328830668590682)):
        rows = stack.rating_features(league(), monthly)
        assert [rows.pi.sum(), rows.elo.sum()] == pytest.approx([pi, elo], rel=1e-9)
        assert [rows.rest_home.sum(), rows.rest_away.sum(), rows.stage.sum()] == pytest.approx([1000, 1000, 162])
    data = synthetic()
    p = stack.Stack(data, ("log_home", "pi"), 10.).predict(data)
    assert p[:2] == pytest.approx(np.array([[.4462786075310662, .25697273623663086, .29674865623230284],
                                            [.06093151431840069, .13890596709201009, .8001625185895893]]), abs=1e-6)
    result = stack.compare(data, np.array(data.base.tolist()), p)
    assert result["arms"]["stack"]["correct"] == 4328 and result["arms"]["base"]["double_chance_correct"] == 6136
    change = result["stack_minus_base"]["log_loss"]
    assert [change["delta"], *change["ci95"]] == pytest.approx(
        [-.0939569088375978, -.10297122433593713, -.08478351576317504], abs=1e-6)


def test_fixture_features_equal_the_study_features_on_the_match_date():
    games = league().assign(status="final")
    study = stack.rating_features(games).set_index("event_id")
    for day in games.date.unique()[[0, 1, 30, 59]]:
        fixtures = games[games.date == day].to_dict("records")
        rows = live.fixture_features(games, fixtures, day).set_index("event_id")
        pd.testing.assert_frame_equal(rows, study.loc[rows.index], check_dtype=False)


def test_scores_from_the_cutoff_on_never_reach_a_fixture():
    games = league().assign(status="final")
    days = games.date.unique()
    fixtures = games[games.date == days[33]].to_dict("records")
    changed = games.copy()
    changed.loc[changed.date >= days[30], ["home_goals", "away_goals"]] = [9, 0]
    unplayed = games.copy()
    unplayed.loc[unplayed.date >= days[30], ["status", "home_goals", "away_goals"]] = ["scheduled", None, None]
    rows = live.fixture_features(games, fixtures, days[30])
    for other in (changed, unplayed):
        pd.testing.assert_frame_equal(rows, live.fixture_features(other, fixtures, days[30]))
    assert set(rows.rest_home) == {4}  # The known calendar still counts for rest.


def test_only_the_misdated_july_rows_are_dropped():
    keys = [("EN1", "2019-20", "2019-07-31"), ("TR1", "2019-20", "2019-07-05"), ("EN1", "2019-20", "2019-08-01"),
            ("ES1", "2019-20", "2019-07-20"), ("EN2", "2018-19", "2019-07-20"), ("EN2", "2026-27", "2026-07-31")]
    games = pd.DataFrame(keys, columns=["league", "season", "date"])
    assert list(live.without_misdated(games).index) == [2, 3, 4, 5]


def test_redated_july_2020_games_stay_out_of_the_registered_ratings():
    keys = [("EN2", "2019-20", "2020-07-05"), ("TR1", "2019-20", "2020-07-26"), ("EN1", "2019-20", "2020-07-05"),
            ("EN2", "2019-20", "2020-06-30"), ("EN2", "2020-21", "2020-07-05"), ("AT1", "2019-20", "2020-07-05")]
    games = pd.DataFrame(keys, columns=["league", "season", "date"])
    assert list(live.without_misdated(games).index) == [2, 3, 4, 5]


def test_saved_coefficients_belong_to_the_committed_selection(tmp_path):
    values = live.load_coefficients()
    selection = stack.json.loads((stack.OUTPUT / "selection.json").read_text(encoding="utf-8"))
    assert values["candidate"] == selection["candidate"]
    assert values["strength"] == selection["lock_2024_25"][values["candidate"]]["strength"]
    assert tuple(values["columns"]) == live.CANDIDATES[values["candidate"]]
    assert values["training"]["cache_sha256"] == selection["cache_sha256"]
    assert values["training"]["last_date"] < "2026-07-01"
    values["weights"][0][0] += .1
    (tmp_path / "changed.json").write_text(stack.json.dumps(values))
    with pytest.raises(ValueError):
        live.load_coefficients(tmp_path / "changed.json")


def test_loaded_coefficients_predict_like_the_fitted_stack():
    data = synthetic(years=(2020,))
    fitted = stack.Stack(data, ("log_home", "pi"), 10.)
    loaded = live.Stack.load(stack.json.loads(stack.json.dumps(fitted.coefficients())))
    assert np.array_equal(loaded.predict(data), fitted.predict(data))
