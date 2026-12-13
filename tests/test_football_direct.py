import pandas as pd
import pytest

from scripts import evaluate_football_direct as research


def test_form_shrinks_and_uses_attached_prior_results():
    assert research.form([]) == (1., 0.)
    assert research.form([(3, 2), (0, -1)]) == (1.25, .25)


def test_same_day_later_and_unverified_results_do_not_change_first_features():
    games = [
        dict(league="EN1", season="2022-23", status="final",
             date=d.strftime("%Y-%m-%d"), home="a", away="b",
             home_goals=2, away_goals=1, event_id=f"history-{i}")
        for i, d in enumerate(pd.date_range("2023-01-01", periods=110))
    ]
    for event_id, date, status in (
        ("ignored", "2023-08-09", "unverified"),
        ("fixture-one", "2023-08-10", "final"), ("fixture-two", "2023-08-10", "final"),
        ("later", "2023-08-11", "final"),
    ):
        games.append(dict(games[0], season="2023-24", date=date, event_id=event_id, status=status))
    frame = pd.DataFrame(games)
    before = research.feature_rows(frame, leagues=("EN1",))
    frame.loc[frame.event_id.isin(["ignored", "fixture-one", "fixture-two", "later"]), "away_goals"] = 6
    after = research.feature_rows(frame, leagues=("EN1",))
    assert [r["event_id"] for r in before] == ["fixture-one", "fixture-two", "later"]
    assert [r["x"] for r in before[:2]] == [r["x"] for r in after[:2]]
    assert before[-1]["x"] != after[-1]["x"]
    assert before[0]["y"] != after[0]["y"]


def test_classifier_is_fitted_only_on_dev_and_blend_is_exact():
    train = [
        dict(event_id=str(i), season="2024-25", day="2025-01-01", x=[i % 9, i % 17], y=i % 3)
        for i in range(180)
    ]
    test = dict(event_id="holdout", season="2025-26", day="2025-08-01", x=[3, 3], p=[.4, .4, .2], y=0)
    dev, target = research.split(train + [test])
    assert train == dev and target == [test]
    with pytest.raises(ValueError, match="Only fixed earlier"):
        research.fit_direct(dev + target)
    with pytest.raises(ValueError, match="fixed training split"):
        research.split([dict(test, season="2024-25")])
    with pytest.raises(ValueError, match="Duplicate"):
        research.split([test, test])
    model = research.fit_direct(dev)
    direct = model.predict_proba([test["x"]])[0]
    row, = research.with_candidate([test], model)
    assert row["candidate"] == pytest.approx([.5 * (p + q) for p, q in zip(test["p"], direct, strict=True)])
    assert sum(row["candidate"]) == pytest.approx(1)
    assert research.with_candidate([dict(test, y=1)], model)[0]["candidate"] == row["candidate"]
