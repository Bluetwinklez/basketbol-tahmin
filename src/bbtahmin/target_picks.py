"""Pick list: which game and which market clear a hit-rate rule fixed on earlier seasons.

The rules are data (docs/kanit/target_picks/policy.json). This module only reads frozen
forecasts, so it never changes a probability or a forecast record.
"""
from .football.exports import _double_chance

MARKETS = {"basketball": ("winner",),
           "football": ("1x2", "double_chance", "over_under_2.5", "both_teams_score")}
# Keeps an away favourite computed as 1 - p_home on the threshold.
TOLERANCE = 1e-9
Z95 = 1.959963984540054


def wilson(rate, n):
    """95% Wilson score interval for a hit rate."""
    denominator = 1 + Z95**2 / n
    center = (rate + Z95**2 / (2 * n)) / denominator
    radius = Z95 * (rate * (1 - rate) / n + Z95**2 / (4 * n**2)) ** .5 / denominator
    return [float(max(0, center - radius)), float(min(1, center + radius))]


def _favourite(chances):
    # max keeps the first entry on ties, the class order used by the scorecard.
    return max(chances.items(), key=lambda pair: pair[1])


def candidates(sport, prediction):
    """The model's favourite pick and its probability in every market of one forecast."""
    if sport == "basketball":
        home = prediction["ev_kazanir"]
        return {"winner": _favourite({"home": home, "away": 1 - home})}
    chances = {name: prediction["probabilities"][name] for name in ("home", "draw", "away")}
    picks = {"1x2": _favourite(chances), "double_chance": _favourite(_double_chance(chances))}
    over = (prediction.get("over") or {}).get("2.5")
    if over is not None:
        picks["over_under_2.5"] = _favourite({"over": over, "under": 1 - over})
    both = prediction.get("both_teams_score")
    if both is not None:
        picks["both_teams_score"] = _favourite({"yes": both, "no": 1 - both})
    return picks


def hit(market, pick, home, away):
    """Did the pick occur, given the final score?"""
    outcome = "home" if home > away else "away" if home < away else "draw"
    if market in ("winner", "1x2"):
        return pick == outcome
    if market == "double_chance":
        return outcome != {"1X": "away", "X2": "home", "12": "draw"}[pick]
    if market == "over_under_2.5":
        return pick == ("over" if home + away > 2.5 else "under")
    if market == "both_teams_score":
        return pick == ("yes" if home > 0 and away > 0 else "no")
    raise ValueError(f"Unknown market {market}")
