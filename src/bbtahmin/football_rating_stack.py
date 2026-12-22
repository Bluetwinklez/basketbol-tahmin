"""Pi-ratings, goal-based Elo, rest and season stage stacked on frozen football 1X2 forecasts.

Used by the study (scripts/evaluate_football_rating_stack.py) and its prospective shadow run
(scripts/run_football_stack_shadow.py). It never supplies a published probability.
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .experiment_metrics import losses
from .shadow import checked
from .target_picks import choose_pick, hit, wilson

LEAGUES = ("EN1", "EN2", "ES1", "IT1", "DE1", "FR1", "NL1", "PT1", "TR1", "BR1")
LABELS = ("home", "draw", "away")
# Fixed before any result. Every candidate also has league intercepts.
CANDIDATES = {
    "recalibration": ("log_home", "log_away"),
    "pi": ("log_home", "log_away", "pi"),
    "pi_elo": ("log_home", "log_away", "pi", "elo"),
    "pi_elo_context": ("log_home", "log_away", "pi", "elo", "rest_home", "rest_away", "stage"),
}
PI_LEARN, PI_CROSS, PI_BASE, PI_SCALE = .035, .7, 10., 3.  # Constantinou and Fenton (2013)
ELO_K, ELO_GOALS, ELO_SCALE = 10., 1., 400.  # goal-based Elo of Hvattum and Arntzen (2010)
REST_CAP = 14
# The archive filed July 2020 games of these leagues under July 2019, so later results were visible
# to the base model during that season. The misfiled rows and the season's base forecasts are dropped.
# The dates are now corrected on load. The EN2 and TR1 games stay out, because the registered
# coefficients were fitted without them; EN1 always had a correctly dated copy.
MISDATED = ("EN1", "EN2", "TR1")
COEFFICIENTS = Path(__file__).resolve().parents[2] / "docs/kanit/football_rating_stack/coefficients-v1.json"


def without_misdated(games):
    """Drop only the July 2020 games that the archive filed under July 2019. No other row is touched."""
    season = games.season == "2019-20"
    misdated = games.league.isin(MISDATED) & season & (games.date < "2019-08-01")
    redated = games.league.isin(("EN2", "TR1")) & season & (games.date >= "2020-07-01")
    return games[~(misdated | redated)]


class PiRatings:
    """Home and away rating per team, moved by a damped goal-difference error."""

    def __init__(self):
        self.rating = defaultdict(lambda: [0., 0.])

    @staticmethod
    def goals(rating):
        return float(np.sign(rating) * (PI_BASE ** (abs(rating) / PI_SCALE) - 1))

    def value(self, home, away):
        """Expected goal difference."""
        return self.goals(self.rating[home][0]) - self.goals(self.rating[away][1])

    def learn(self, home, away, home_goals, away_goals):
        error = home_goals - away_goals - self.value(home, away)
        step = PI_LEARN * float(np.sign(error)) * PI_SCALE * np.log10(1 + abs(error))
        self.rating[home][0] += step
        self.rating[home][1] += PI_CROSS * step
        self.rating[away][1] -= step
        self.rating[away][0] -= PI_CROSS * step


class GoalElo:
    def __init__(self):
        self.rating = defaultdict(float)

    def value(self, home, away):
        return (self.rating[home] - self.rating[away]) / ELO_SCALE

    def learn(self, home, away, home_goals, away_goals):
        margin = home_goals - away_goals
        expected = 1 / (1 + 10 ** -self.value(home, away))
        step = ELO_K * (1 + abs(margin)) ** ELO_GOALS * ((np.sign(margin) + 1) / 2 - expected)
        self.rating[home] += step
        self.rating[away] -= step


def learn(ratings, games):
    for game in games:
        for rating in ratings:
            rating.learn(game.home, game.away, int(game.home_goals), int(game.away_goals))


def rest_days(day, previous):
    """Days since the previous league game, capped; the cap also stands for no earlier game."""
    return min(REST_CAP, (pd.Timestamp(day) - pd.Timestamp(previous)).days) if previous else REST_CAP


def season_stage(home_games, away_games):
    return min(1., (home_games + away_games) / 2 / 38)


def rating_features(games, monthly=False):
    """Pregame features of one league. All games of a date are read before any of them is learned.

    A team plays at most once a day, so the order inside a date does not matter.
    monthly delays rating updates to the start of the month, the cut-off of the cached base model.
    """
    pi, elo = PiRatings(), GoalElo()
    last, played, waiting, rows = {}, defaultdict(int), [], []
    for day, group in games.sort_values(["date", "event_id"]).groupby("date"):
        cutoff = day[:7] + "-01" if monthly else day
        while waiting and waiting[0][0] < cutoff:
            learn((pi, elo), waiting.pop(0)[1])
        today = list(group.itertuples())
        for game in today:
            rows.append(dict(event_id=game.event_id, pi=pi.value(game.home, game.away),
                             elo=elo.value(game.home, game.away),
                             rest_home=rest_days(day, last.get(game.home)), rest_away=rest_days(day, last.get(game.away)),
                             stage=season_stage(played[game.season, game.home], played[game.season, game.away])))
        for game in today:
            for team in (game.home, game.away):
                last[team] = day
                played[game.season, team] += 1
        waiting.append((day, today))
    return pd.DataFrame(rows)


def fixture_features(games, fixtures, cutoff):
    """Features of upcoming fixtures of one league, as rating_features would give them on the match date.

    Only finals dated before cutoff move the ratings. Games dated from cutoff up to the match date
    count for rest and stage by date alone: the calendar is public, their scores are never read.
    """
    games = without_misdated(games)
    finals = games[(games.status == "final") & (games.date < cutoff)].sort_values(["date", "event_id"])
    pi, elo = PiRatings(), GoalElo()
    learn((pi, elo), finals.itertuples())
    ahead = games[games.status.isin(("final", "scheduled")) & (games.date >= cutoff)]
    calendar = pd.concat([finals, ahead])[["event_id", "season", "date", "home", "away"]]
    rows = []
    for fixture in fixtures:
        home, away, day = fixture["home"], fixture["away"], fixture["date"]
        earlier = calendar[(calendar.date < day) & (calendar.event_id != fixture["event_id"])]
        rest, played = [], []
        for team in (home, away):
            own = earlier[(earlier.home == team) | (earlier.away == team)]
            rest.append(rest_days(day, own.date.max() if len(own) else None))
            played.append(int((own.season == fixture["season"]).sum()))
        rows.append(dict(event_id=fixture["event_id"], pi=pi.value(home, away), elo=elo.value(home, away),
                         rest_home=rest[0], rest_away=rest[1], stage=season_stage(*played)))
    return pd.DataFrame(rows)


def with_log_odds(frame):
    """Add the base log-odds to a frame that has the base vectors and the rating features."""
    p = np.array(frame.base.tolist())
    return frame.assign(log_home=np.log(p[:, 0] / p[:, 1]), log_away=np.log(p[:, 2] / p[:, 1]))


def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


class Stack:
    """Multinomial logistic regression whose ridge penalty pulls towards the base forecast.

    Logits are the base log-probabilities plus a linear term, so a very strong penalty returns the base.
    """

    def __init__(self, train, columns, strength):
        self.columns = list(columns)
        values = train[self.columns].to_numpy(float)
        self.mean, self.scale = values.mean(axis=0), np.maximum(values.std(axis=0), 1e-9)
        x, offset, target = self.design(train), self.offset(train), np.eye(3)[train.y.to_numpy(int)]

        def objective(flat):
            w = flat.reshape(-1, 3)
            p = softmax(offset + x @ w)
            value = -np.log(np.clip((p * target).sum(axis=1), 1e-300, 1)).sum() + strength / 2 * (w**2).sum()
            return value / len(x), (x.T @ (p - target) + strength * w).ravel() / len(x)
        result = minimize(objective, np.zeros(x.shape[1] * 3), jac=True, method="L-BFGS-B",
                          options=dict(maxiter=2000, ftol=1e-13, gtol=1e-8))
        if not result.success:
            raise RuntimeError(result.message)
        self.weights = result.x.reshape(-1, 3)

    @staticmethod
    def offset(frame):
        return np.log(np.array(frame.base.tolist()))

    def design(self, frame):
        leagues = (frame.league.to_numpy()[:, None] == np.array(LEAGUES)).astype(float)
        return np.hstack([(frame[self.columns].to_numpy(float) - self.mean) / self.scale, leagues])

    def coefficients(self):
        return dict(columns=self.columns, leagues=list(LEAGUES), classes=list(LABELS), mean=self.mean.tolist(),
                    scale=self.scale.tolist(), weights=self.weights.tolist())

    @classmethod
    def load(cls, values):
        """Rebuild a fitted stack from saved coefficients. Nothing is fitted."""
        stack = cls.__new__(cls)
        stack.columns = list(values["columns"])
        stack.mean, stack.scale, stack.weights = (np.array(values[k], dtype=float) for k in ("mean", "scale", "weights"))
        if (tuple(values["leagues"]) != LEAGUES or tuple(values["classes"]) != LABELS
                or stack.weights.shape != (len(stack.columns) + len(LEAGUES), len(LABELS))
                or not all(np.isfinite(v).all() for v in (stack.mean, stack.scale, stack.weights))):
            raise ValueError("Coefficients do not fit this stack")
        return stack

    def predict(self, frame):
        return softmax(self.offset(frame) + self.design(frame) @ self.weights)


def load_coefficients(path=COEFFICIENTS):
    values = checked(json.loads(Path(path).read_text(encoding="utf-8")))
    if values["spec"] != "football-rating-stack-coefficients-v1":
        raise ValueError("Unexpected coefficient schema")
    return values


NAMES = ("correct_1x2", "double_chance", "brier", "log_loss")


def measures(y, p):
    """Per-game correct 1X2, double chance, Brier and log loss."""
    y, p = np.asarray(y), np.asarray(p)
    base = losses(y, p)
    # The class left out by the two most likely ones; ties follow the class order of the pick list.
    double = [y[i] != min(range(3), key=lambda c: (p[i][c], -c)) for i in range(len(y))]
    return np.column_stack([base[:, 0], np.array(double, dtype=float), base[:, 2], base[:, 1]])


def interval(delta, days, replicates=4000, seed=20261222):
    """Mean paired difference with a 95% bootstrap interval that resamples match dates."""
    _, codes = np.unique(np.asarray(days), return_inverse=True)
    counts = np.bincount(codes)
    sums = np.column_stack([np.bincount(codes, weights=column) for column in delta.T])
    draws = np.random.default_rng(seed).integers(0, len(counts), (replicates, len(counts)))
    samples = np.array([sums[draw].sum(axis=0) / counts[draw].sum() for draw in draws])
    low, high = np.quantile(samples, [.025, .975], axis=0)
    return {name: dict(delta=float(delta[:, j].mean()), ci95=[float(low[j]), float(high[j])])
            for j, name in enumerate(NAMES)}


def compare(frame, base, stack):
    arms = dict(base=base, stack=stack)
    scores = {name: measures(frame.y, p) for name, p in arms.items()}
    return dict(games=len(frame), draws=int((frame.y == 1).sum()),
                arms={name: dict(correct=int(s[:, 0].sum()), double_chance_correct=int(s[:, 1].sum()),
                                 brier=float(s[:, 2].mean()), log_loss=float(s[:, 3].mean()),
                                 draws_predicted=int((arms[name].argmax(axis=1) == 1).sum()))
                      for name, s in scores.items()},
                stack_minus_base=interval(scores["stack"] - scores["base"], frame.date))


def _pick_hit(policy, league, home_goals, away_goals, probabilities):
    chosen = choose_pick(policy, "football", dict(league=league),
                         dict(model="football-opponent-v1", probabilities=dict(zip(LABELS, map(float, probabilities)))))
    if not chosen:
        return None
    return chosen["market"], bool(hit(chosen["market"], chosen["pick"], int(home_goals), int(away_goals)))


def _count_row(hits):
    n = len(hits)
    good = sum(hits)
    return dict(n=n, hits=good, hit_rate=good / n if n else None, ci95=wilson(good / n, n) if n else None)


def picks(frame, p, policy):
    """Published 1X2 and double chance rules (at least 75%) applied to the given probabilities."""
    found = [result for game, row in zip(frame.itertuples(), p)
             if (result := _pick_hit(policy, game.league, game.home_goals, game.away_goals, row)) is not None]
    return dict(all=_count_row([h for _, h in found]),
                **{m: _count_row([h for market, h in found if market == m]) for m in ("1x2", "double_chance")})


def picks_by_league(frame, base, stack, policy):
    """Per-league counts and hits for picks of at least 75%, plus paired counts when both arms pick."""
    if len(frame) == 0:
        return {}
    by_league = {}
    for game, bp, sp in zip(frame.itertuples(), base, stack):
        entry = by_league.setdefault(
            game.league, dict(base=[], stack=[], both_hit=0, only_base=0, only_stack=0, neither=0))
        b = _pick_hit(policy, game.league, game.home_goals, game.away_goals, bp)
        s = _pick_hit(policy, game.league, game.home_goals, game.away_goals, sp)
        if b is not None:
            entry["base"].append(b[1])
        if s is not None:
            entry["stack"].append(s[1])
        if b is not None and s is not None:
            if b[1] and s[1]:
                entry["both_hit"] += 1
            elif b[1]:
                entry["only_base"] += 1
            elif s[1]:
                entry["only_stack"] += 1
            else:
                entry["neither"] += 1
    return {
        league: dict(
            base=_count_row(by_league[league]["base"]),
            stack=_count_row(by_league[league]["stack"]),
            paired=dict(
                n=(by_league[league]["both_hit"] + by_league[league]["only_base"]
                   + by_league[league]["only_stack"] + by_league[league]["neither"]),
                both_hit=by_league[league]["both_hit"],
                only_base=by_league[league]["only_base"],
                only_stack=by_league[league]["only_stack"],
                neither=by_league[league]["neither"],
            ),
        )
        for league in LEAGUES if league in by_league
    }


def decide(pooled):
    change = pooled["stack_minus_base"]["log_loss"]
    correct = pooled["arms"]["stack"]["correct"] >= pooled["arms"]["base"]["correct"]
    return dict(log_loss_interval_below_zero=change["ci95"][1] < 0, no_loss_in_correct_picks=correct,
                passed=change["ci95"][1] < 0 and correct)
