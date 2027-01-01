"""Evaluate immutable forecasts against finals already present in the local ledgers."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from .experiment_metrics import losses, validate
from .football.daily import digest as football_digest
from .football.exports import _double_chance
from .football.fixture_confirmation import settlement_finals
from .market_join import MarketBook, fixed_blend
from .prospective import verify
from .quality import timestamp
from .target_picks import score_list, score_markdown, wilson as _wilson


CLASSES = {"basketball": ("home", "away"), "football": ("home", "draw", "away")}
MODEL_NAMES = {"model": "Model", "always_home": "Always home",
               "expanding_rate": "Expanding league rate", "market": "Market"}
SEED = 20261124
REPLICATES = 2000
NORMAL = NormalDist()
# docs/market-handicap-probability.md, fixed before any result was computed.
HANDICAP_MIN_GAMES = 200
# Midpoint of fark_80 against fark, in points: allows one-decimal rounding of all three values.
HANDICAP_SYMMETRY_TOLERANCE = .1
_EXCLUSION_REASON = ("Favourites were overstated or below the always-home baseline "
                     "when the policy was registered.")
# Fixed before the prospective games were played. Any change needs a new registration time.
SELECTION_POLICY = {
    "registered_at_utc": "2026-12-23T00:00:00+00:00",
    "min_favourite_probability": {"basketball": .65, "football": .60},
    "excluded_leagues": {
        "basketball": dict.fromkeys(("ABA", "E", "KBL"), _EXCLUSION_REASON),
        "football": {},
    },
}
SELECTION_COHORTS = {
    "prospective": "Frozen at or after registration (the only prospective evidence)",
    "retrospective": "Retrospective, thresholds chosen after these results were seen",
}
DEFINITIONS = {
    "cohort": (
        "One game per league and event ID, using the earliest checksum-verified frozen forecast. "
        "A timezone-aware start must be present and strictly later than the freeze. Basketball "
        "finals are joined by forecast checksum and fixture identity across saved settlement checks, "
        "including checks that reference earlier Argentina and prospective forecast records. "
        "Football uses publisher finals from the saved daily report joined to immutable forecasts "
        "by fixture identity and freeze time. Community publisher finals lack official verification. "
        "Football finals with date-only kickoff evidence, disputed finals and matches flagged for "
        "fixture review are excluded."
    ),
    "cutoff": (
        "Latest saved settlement check timestamp used, with each sport's cutoff reported separately. "
        "Basketball includes the per-record check timestamps, which can follow the report's start time."
    ),
    "accuracy": "Fraction of games where the highest-probability class occurred. Ties break in class order.",
    "log_loss": "Mean negative natural log of the realized class probability, floored at 1e-15.",
    "brier": (
        "Mean squared error of the home-win probability for basketball, (p_home − y_home)². "
        "Football sums the squared probability errors over home, draw and away before averaging."
    ),
    "confidence_intervals": (
        f"95% Wilson score intervals for accuracy. Log loss and Brier use the 2.5th and 97.5th "
        f"percentiles of {REPLICATES:,} bootstrap samples of games with replacement "
        f"(NumPy default_rng seed {SEED}, reset per cohort). Games are the resampling unit."
    ),
    "always_home": "Assigns probability 1 to home and 0 to every other class.",
    "expanding_rate": (
        "Per-league class counts from eligible ledger finals known strictly before each forecast "
        "was frozen. Add one prior count per class, giving a uniform forecast at cold start. "
        "Basketball uses the earliest saved final capture time. Football uses the earliest matching "
        "independent observation of each scored final. Scored football games without a matching "
        "observation time are excluded from the historical counts."
    ),
    "market": (
        "Complete decimal odds greater than 1 stored in the frozen prediction come first (decimal_odds "
        "by class, or oran_ev and oran_dep for basketball). Otherwise use the archived Iddaa bulletin: "
        "the latest snapshot captured strictly before tipoff, matched by league, both teams and a start "
        "time within 15 minutes. This is the last archived price, often hours old and later than the "
        "forecast freeze. It is not a closing price. Unmatched or ambiguous games have no market and are "
        "counted. Basketball snapshots from 23 October 2026 until the late December parser repair "
        "hold no prices. The bulletin lists some heavy favourites at 1.00 instead of a real "
        "price. Those games have no market, so the market rows under-represent lopsided games. "
        "Normalize reciprocals to sum to one. The market row and its companion rows cover the same "
        "odds-available games."
    ),
    "bulletin_coverage": (
        "Per league, over scored games. In bulletin means an archived snapshot lists the fixture, or "
        "may list it under an unresolved team name, or lists the same two teams up to 36 hours away "
        "from the frozen start. Absent games are split into no capture before the start, league never "
        "listed before the start, and game not listed. Recent covers starts within 14 days of the "
        "latest counted start. Games with stored forecast odds are not counted here."
    ),
    "fixed_blend": (
        "Fixed in advance: 10% model and 90% market, never tuned on these games. Basketball blends "
        "log-odds with odds.market_blend. Football applies the same weight as a normalized weighted "
        "geometric mean over home, draw and away. The weight was measured on NBA closing odds only."
    ),
    "calibration": (
        "Group by highest forecast probability in left-closed 10 percentage-point bins, with 100% "
        "included in the last bin. Observed frequency is the fraction whose top pick occurred. "
        "Bins begin at 50% for basketball and 30% for football to cover all 1X2 favourites."
    ),
    "selected_forecasts": (
        "Games whose highest forecast probability is at least 65% (basketball) or 60% (football 1X2), "
        f"a policy registered {SELECTION_POLICY['registered_at_utc']}. ABA, E (EuroLeague) and KBL "
        "basketball games are left out of this tier only. Games frozen at or after registration are "
        "the only prospective evidence. Earlier games are retrospective, with thresholds and exclusions "
        "chosen after those results were seen. The two are never pooled. Coverage is selected games over "
        "all scored games of the same cohort; league share is the league's part of the selected games."
    ),
    "double_chance": (
        "Football only. The two most likely 1X2 classes (1X, X2 or 12, ties in that order) count as a "
        "hit when either occurs, with a 95% Wilson interval. The base rate always takes home or draw on "
        "the same games. This is an easier target than 1X2 and must not be compared with 1X2 accuracy."
    ),
}


@dataclass(frozen=True)
class Game:
    league: str
    event_id: str
    frozen_at: pd.Timestamp
    known_at: pd.Timestamp | None
    outcome: int
    probabilities: tuple[float, ...]
    market: tuple[float, ...] | None
    score_details: dict | None = None
    start: pd.Timestamp | None = None
    fixture: dict | None = None
    prediction: dict | None = None
    final_score: tuple[int, int] | None = None
    handicap_line: float | None = None


def _key(fixture):
    return fixture["league"], fixture["event_id"]


def _retain_earliest(forecasts, fixture, record, item):
    key = _key(fixture)
    candidate = (timestamp(record["recorded_at_utc"]), record["payload_sha256"], item)
    old = forecasts.get(key)
    if old is None or candidate[:2] < old[:2]:
        forecasts[key] = candidate


def _market(prediction, classes):
    odds = prediction.get("decimal_odds")
    if odds is None and len(classes) == 2:
        odds = {"home": prediction.get("oran_ev"), "away": prediction.get("oran_dep")}
    if not isinstance(odds, dict):
        return None
    prices = [odds.get(label) for label in classes]
    if any(type(price) not in (int, float) or not np.isfinite(price) or price <= 1 for price in prices):
        return None
    implied = 1 / np.array(prices, dtype=float)
    return tuple(implied / implied.sum())


def _basketball_score_details(prediction, home, away):
    details = {}
    for name, field, actual in (("margin", "fark", home - away),
                                ("total", "toplam", home + away)):
        estimate = prediction.get(field)
        if estimate is not None:
            if not np.isfinite(estimate):
                raise ValueError(f"Invalid frozen basketball {name} estimate")
            details[f"{name}_absolute_error"] = abs(estimate - actual)
        interval = prediction.get(f"{field}_80")
        if interval is not None:
            low, high = interval
            if not np.isfinite([low, high]).all() or low > high:
                raise ValueError(f"Invalid frozen basketball {name} interval")
            details[f"{name}_in_80"] = low <= actual <= high
            details[f"{name}_width_80"] = high - low
    if prediction.get("fark") is not None and prediction["fark"] != 0:
        details["margin_pick"] = int(prediction["fark"] < 0)
    return details


def _game(sport, frozen, start, known, final, book=None):
    frozen_at, _, item = frozen
    fixture, prediction = item["fixture"], item["prediction"]
    if frozen_at >= start or (known is not None and start >= known):
        raise ValueError(f"Invalid freeze/start/final timing for {_key(fixture)}")
    home, away = final["actual_home"], final["actual_away"]
    if any(type(score) is not int or score < 0 for score in (home, away)):
        raise ValueError(f"Invalid final scores for {_key(fixture)}")
    score_details = None
    if sport == "basketball":
        if min(home, away) == 0 or home == away:
            raise ValueError(f"Invalid basketball final for {_key(fixture)}")
        p_home = prediction["ev_kazanir"]
        probabilities = (p_home, 1 - p_home)
        score_details = _basketball_score_details(prediction, home, away)
    else:
        probabilities = tuple(prediction["probabilities"][label] for label in CLASSES[sport])
    label = "home" if home > away else "away" if home < away else "draw"
    outcome = CLASSES[sport].index(label)
    market = _market(prediction, CLASSES[sport])
    if market is None and book is not None:
        quote = book.quote(fixture, start)
        market = quote.probabilities() if quote else None
    line = book.line(fixture, start) if book is not None and sport == "basketball" else None
    return Game(*_key(fixture), frozen_at, known, outcome, probabilities, market, score_details,
                start, fixture, prediction, (home, away), line)


def _basketball_games(records, checks, book=None):
    forecasts = {}
    frozen_ids = set()
    for record in records:
        if record["spec"] != "prospective-v1":
            raise ValueError("Unexpected basketball forecast schema")
        verify(record)
        for item in record["forecasts"]:
            _retain_earliest(forecasts, item["fixture"], record, item)
            frozen_ids.add((record["payload_sha256"], item["fixture"]["event_id"]))

    cutoffs = []
    finals = {}
    for check in checks:
        if check["spec"] != "daily-research-v1":
            raise ValueError("Unexpected basketball report schema")
        cutoffs.append(timestamp(check["checked_at_utc"]))
        for batch in check["settlements"]:
            checked_at = timestamp(batch["checked_at_utc"])
            cutoffs.append(checked_at)
            for result in batch["games"]:
                if result["status"] != "final":
                    continue
                key = (batch["forecast_sha256"], result["event_id"])
                if key not in frozen_ids:
                    raise ValueError(f"Basketball final has no matching frozen forecast for {key}")
                known_at = timestamp(result["captured_at"])
                if known_at > checked_at:
                    raise ValueError(f"Final captured after settlement check for {key}")
                old = finals.get(key)
                identity_fields = ("home", "away", "actual_home", "actual_away")
                if old and any(old[1][field] != result[field] for field in identity_fields):
                    raise ValueError(f"Conflicting basketball finals for {key}")
                if old is None or known_at < old[0]:
                    finals[key] = (known_at, result)

    games = []
    availability = defaultdict(Counter)
    for frozen in forecasts.values():
        _, checksum, item = frozen
        fixture = item["fixture"]
        final = finals.get((checksum, fixture["event_id"]))
        if final is None:
            availability[fixture["league"]]["pending"] += 1
            continue
        known_at, result = final
        if any(fixture[side] != result[side] for side in ("home", "away")):
            raise ValueError(f"Result identity mismatch for {_key(fixture)}")
        games.append(_game("basketball", frozen, timestamp(fixture["start_utc"]), known_at, result, book))
        availability[fixture["league"]]["scored"] += 1
    return games, max(cutoffs, default=None), availability


def _football_evidence(evidence, cutoff):
    # Record aliases separately so a moved archive ID still resolves through
    # the provider identity, including when the provider fact is disputed.
    aliases = defaultdict(set)
    visible = set()
    if evidence is None:
        return aliases, visible, {}
    for observations in evidence["fixtures"].values():
        for fact in observations:
            if timestamp(fact["captured_at"]) <= cutoff:
                provider = (fact["league"], str(fact["provider_event_id"]))
                aliases[_key(fact)].add(provider)
                visible.add(provider)
    accepted = {(fact["league"], str(fact["provider_event_id"])): fact
                for fact in settlement_finals(evidence, now=cutoff)}
    return aliases, visible, accepted


def _football_observation(fixture, result, start, providers, reported_providers, visible, accepted):
    if len(providers) > 1 or (reported_providers and reported_providers != providers):
        return None, "ambiguous provider identity"
    if not providers:
        return None, None
    provider = next(iter(providers))
    fact = accepted.get(provider)
    if fact is None:
        return None, "disputed provider observation" if provider in visible else None
    if (any(fact[side] != fixture[side] for side in ("home", "away"))
            or fact["source_url"] != f"https://www.espn.com/soccer/game/_/gameId/{provider[1]}"
            or timestamp(fact["start_utc"]) != start):
        return None, "provider teams, source or kickoff disagree with frozen fixture"
    if (fact["home_score"], fact["away_score"]) != (result["actual_home"], result["actual_away"]):
        return None, "provider score disagrees with the daily ledger score"
    return timestamp(fact["captured_at"]), None


def _football_games(records, report, evidence, book=None):
    forecasts = {}
    for record in records:
        payload = dict(record)
        checksum = payload.pop("payload_sha256")
        if record["spec"] != "football-prospective-v1" or football_digest(payload) != checksum:
            raise ValueError("Invalid frozen football forecast")
        _retain_earliest(forecasts, record["fixture"], record, record)
    if report is None:
        return [], None, {}, []
    if report["spec"] != "football-daily-v1":
        raise ValueError("Unexpected football report schema")
    checked_at = timestamp(report["checked_at_utc"])
    aliases, visible, accepted = _football_evidence(evidence, checked_at)
    games = []
    seen = set()
    seen_providers = set()
    availability = defaultdict(Counter)
    conflicts = []
    for row in sorted(report["forecasts"], key=lambda row: timestamp(row["recorded_at_utc"])):
        fixture = row["fixture"]
        key = _key(fixture)
        frozen = forecasts.get(key)
        if (frozen is None or frozen[0] != timestamp(row["recorded_at_utc"])
                or frozen[2]["fixture"] != fixture or key in seen):
            raise ValueError(f"Football report row does not match a unique frozen forecast for {key}")
        seen.add(key)
        counts = availability[fixture["league"]]
        provider_id = fixture.get("independent_fixture", {}).get("provider_event_id")
        reported_providers = aliases.get(key, set())
        providers = {(fixture["league"], str(provider_id))} if provider_id else reported_providers
        if len(providers) == 1:
            provider = next(iter(providers))
            if provider in seen_providers:
                counts["duplicate_provider"] += 1
                continue
            seen_providers.add(provider)
        if row.get("fixture_review") or row["status"] == "fixture_review_required":
            counts["fixture_review"] += 1
            continue
        if row["status"] != "publisher_final":
            counts["pending"] += 1
            continue
        if not fixture.get("verified_start_utc"):
            counts["no_verified_kickoff"] += 1
            continue
        # A settled timing review (docs/football.md) carries the kickoff the match really had.
        start = timestamp(row.get("review_settlement", {}).get("actual_start_utc") or fixture["verified_start_utc"])
        if frozen[0] >= start:
            raise ValueError(f"Football forecast was not frozen before kickoff for {key}")
        if start >= checked_at:
            raise ValueError(f"Football kickoff does not precede the final report for {key}")

        known_at, conflict = _football_observation(fixture, row["result"], start, providers,
                                                  reported_providers, visible, accepted)
        if conflict:
            counts["final_conflict"] += 1
            conflicts.append(dict(league=fixture["league"], event_id=fixture["event_id"], reason=conflict))
            continue
        games.append(_game("football", frozen, start, known_at, row["result"], book))
        counts["scored"] += 1
        if known_at is None:
            counts["scored_without_observation"] += 1
    return games, checked_at, availability, conflicts


def expanding_rates(games, class_count):
    """Return predictions aligned with games, using only finals known at freeze time."""
    counts = defaultdict(lambda: np.ones(class_count, dtype=int))
    finals = iter(sorted((game for game in games if game.known_at is not None),
                         key=lambda game: game.known_at))
    result = next(finals, None)
    rates = np.empty((len(games), class_count))
    for index in sorted(range(len(games)), key=lambda i: games[i].frozen_at):
        game = games[index]
        while result is not None and result.known_at < game.frozen_at:
            counts[result.league][result.outcome] += 1
            result = next(finals, None)
        league_counts = counts[game.league]
        rates[index] = league_counts / league_counts.sum()
    return rates


def _metrics(outcomes, probabilities, sport):
    names = ("accuracy", "log_loss", "brier")
    n = len(outcomes)
    if not n:
        return {"n": 0, **dict.fromkeys(names), "ci95": dict.fromkeys(names)}
    values = losses(outcomes, probabilities)
    if sport == "basketball":
        values[:, 2] /= 2
    means = values.mean(axis=0)

    rng = np.random.default_rng(SEED)
    samples = np.empty((REPLICATES, 2))
    for index in range(REPLICATES):
        draw = rng.integers(n, size=n)
        samples[index] = values[draw, 1:].mean(axis=0)
    bounds = np.quantile(samples, [.025, .975], axis=0)
    ci = [_wilson(means[0], n), *bounds.T.tolist()]
    return {"n": n, **dict(zip(names, means.tolist())), "ci95": dict(zip(names, ci))}


def _calibration(confidence, correct, first_decile):
    bins = []
    for decile in range(first_decile, 10):
        lo, hi = decile / 10, (decile + 1) / 10
        mask = (confidence >= lo) & ((confidence < hi) if hi < 1 else (confidence <= hi))
        n = int(mask.sum())
        bins.append({
            "lower": lo, "upper": hi, "n": n,
            "forecast_mean": float(confidence[mask].mean()) if n else None,
            "observed_frequency": float(correct[mask].mean()) if n else None,
        })
    return bins


def _basketball_diagnostics(games, picks):
    disagreement = Counter()
    scores = defaultdict(list)
    for game, pick in zip(games, picks):
        details = game.score_details
        if details is None:
            continue
        for name, value in details.items():
            if name != "margin_pick":
                scores[name].append(value)
        margin_pick = details.get("margin_pick")
        if margin_pick is not None:
            disagreement["compared"] += 1
            if margin_pick != pick:
                disagreement["different"] += 1
                disagreement["probability_pick_correct"] += int(pick == game.outcome)
                disagreement["margin_pick_correct"] += int(margin_pick == game.outcome)
    return {
        "winner_margin": {key: disagreement[key] for key in (
            "compared", "different", "probability_pick_correct", "margin_pick_correct")},
        "score": {key: {"n": len(scores[key]), "mean": float(np.mean(scores[key])) if scores[key] else None}
                  for key in ("margin_absolute_error", "total_absolute_error", "margin_in_80",
                              "total_in_80", "margin_width_80", "total_width_80")},
    }


def _group(games, rates, sport):
    classes = CLASSES[sport]
    outcomes = np.array([game.outcome for game in games], dtype=int)
    probabilities = np.array([game.probabilities for game in games]).reshape(-1, len(classes))
    outcomes, probabilities = validate(outcomes, probabilities)
    always_home = np.zeros_like(probabilities)
    always_home[:, 0] = 1
    model = _metrics(outcomes, probabilities, sport)
    group = {
        "model": model,
        "always_home": _metrics(outcomes, always_home, sport),
        "expanding_rate": _metrics(outcomes, rates, sport),
    }
    market_indices = [i for i, game in enumerate(games) if game.market is not None]
    market = np.array([games[i].market for i in market_indices]).reshape(-1, len(classes))
    group["market"] = {
        "status": "available" if market_indices else "no market data",
        "metrics": _metrics(outcomes[market_indices], market, sport),
        "model_same_games": (
            model if games and len(market_indices) == len(games)
            else _metrics(outcomes[market_indices], probabilities[market_indices], sport)
        ),
        "fixed_blend_same_games": _metrics(outcomes[market_indices], np.array(
            [fixed_blend(games[i].probabilities, games[i].market) for i in market_indices]
        ).reshape(-1, len(classes)), sport),
    }
    picks = probabilities.argmax(axis=1)
    group["calibration"] = _calibration(probabilities.max(axis=1), picks == outcomes,
                                        5 if sport == "basketball" else 3)
    if sport == "football":
        confusion = np.zeros((3, 3), dtype=int)
        np.add.at(confusion, (outcomes, picks), 1)
        group["confusion_actual_by_pick"] = confusion.tolist()
        group["draw_calibration"] = _calibration(probabilities[:, 1], outcomes == 1, 0)
        group["class_frequencies"] = {
            label: {
                "top_pick_n": int((picks == i).sum()),
                "top_pick_rate": float((picks == i).mean()) if games else None,
                "actual_n": int((outcomes == i).sum()),
                "actual_rate": float((outcomes == i).mean()) if games else None,
                "forecast_mean": float(probabilities[:, i].mean()) if games else None,
            } for i, label in enumerate(classes)
        }
    else:
        group["basketball_diagnostics"] = _basketball_diagnostics(games, picks)
    return group


def _selected_row(games, scored, excluded, sport):
    outcomes = np.array([game.outcome for game in games], dtype=int)
    probabilities = np.array([game.probabilities for game in games]).reshape(-1, len(CLASSES[sport]))
    return {"scored": scored, "excluded_by_league": excluded,
            "coverage": len(games) / scored if games else None,
            **_metrics(outcomes, probabilities, sport)}


def _selected_cohort(games, sport):
    threshold = SELECTION_POLICY["min_favourite_probability"][sport]
    excluded_leagues = SELECTION_POLICY["excluded_leagues"][sport]
    selected, removed, scored = defaultdict(list), Counter(), Counter()
    for game in games:
        scored[game.league] += 1
        # The tolerance keeps an away favourite computed as 1 - p_home on the boundary.
        if max(game.probabilities) < threshold - 1e-9:
            continue
        if game.league in excluded_leagues:
            removed[game.league] += 1
        else:
            selected[game.league].append(game)
    total = [game for league in sorted(selected) for game in selected[league]]
    leagues = {}
    for league in sorted(scored):
        row = _selected_row(selected[league], scored[league], removed[league], sport)
        row["share_of_selected"] = row["n"] / len(total) if row["n"] else None
        row["excluded_reason"] = excluded_leagues.get(league)
        leagues[league] = row
    return {"total": _selected_row(total, len(games), sum(removed.values()), sport), "leagues": leagues}


def _selected_forecasts(games, sport):
    registered = timestamp(SELECTION_POLICY["registered_at_utc"])
    return {
        "registered_at_utc": SELECTION_POLICY["registered_at_utc"],
        "min_favourite_probability": SELECTION_POLICY["min_favourite_probability"][sport],
        "excluded_leagues": dict(SELECTION_POLICY["excluded_leagues"][sport]),
        "cohorts": {
            "prospective": _selected_cohort([g for g in games if g.frozen_at >= registered], sport),
            "retrospective": _selected_cohort([g for g in games if g.frozen_at < registered], sport),
        },
    }


def _double_chance_row(games):
    hits = base = 0
    for game in games:
        chances = _double_chance(dict(zip(CLASSES["football"], game.probabilities)))
        pick = max(chances.items(), key=lambda pair: pair[1])[0]
        missed = {"1X": "away", "X2": "home", "12": "draw"}[pick]
        hits += CLASSES["football"][game.outcome] != missed
        base += CLASSES["football"][game.outcome] != "away"
    n = len(games)
    return {"n": n, "hit_rate": hits / n if n else None, "ci95": _wilson(hits / n, n) if n else None,
            "home_or_draw_rate": base / n if n else None}


def _double_chance_summary(games):
    return {
        "total": _double_chance_row(games),
        "leagues": {league: _double_chance_row([g for g in games if g.league == league])
                    for league in sorted({g.league for g in games})},
    }


def _margin_sigma(prediction):
    """Margin sigma read back from fark_80 = fark ± norm.ppf(.9)·sigma, or None if it cannot be."""
    try:
        low, high = (float(value) for value in prediction["fark_80"])
        margin = float(prediction["fark"])
    except (KeyError, TypeError, ValueError):
        return None
    if (not np.isfinite([low, high, margin]).all() or high <= low
            or abs((low + high) / 2 - margin) > HANDICAP_SYMMETRY_TOLERANCE):
        return None
    return (high - low) / (2 * NORMAL.inv_cdf(.9))


def _handicap_home_probability(game):
    """Phi(-home_line / sigma); the line is negative when home is the favourite. None without sigma."""
    sigma = _margin_sigma(game.prediction or {})
    return None if sigma is None else NORMAL.cdf(-game.handicap_line / sigma)


def _handicap_probability(games, line_statuses):
    """Home win probability implied by the pre-tipoff handicap line, shown only from 200 games."""
    rows, missing_sigma = [], 0
    for game in games:
        if game.handicap_line is None:
            continue
        p_home = _handicap_home_probability(game)
        if p_home is None:
            missing_sigma += 1
            continue
        rows.append((game, p_home))
    block = {
        "games": len(rows),
        "minimum_games": HANDICAP_MIN_GAMES,
        "without_winner_price": sum(game.market is None for game, _ in rows),
        "excluded_missing_sigma": missing_sigma,
        "line_join": dict(sorted(line_statuses.items())),
    }
    if len(rows) < HANDICAP_MIN_GAMES:
        return {"status": f"waiting for {HANDICAP_MIN_GAMES} games", **block}
    outcomes = np.array([game.outcome for game, _ in rows], dtype=int)
    implied = np.array([(p_home, 1 - p_home) for _, p_home in rows])
    model = np.array([game.probabilities for game, _ in rows])
    return {"status": "available", **block,
            "handicap": _metrics(outcomes, implied, "basketball"),
            "model_same_games": _metrics(outcomes, model, "basketball")}


def _sport_summary(games, cutoff, sport, availability):
    games = sorted(games, key=lambda game: (game.league, game.event_id))
    rates = expanding_rates(games, len(CLASSES[sport]))
    leagues = defaultdict(list)
    for i, game in enumerate(games):
        leagues[game.league].append(i)
    counts = Counter()
    for league_counts in availability.values():
        counts.update(league_counts)
    return {
        "cutoff_utc": cutoff.isoformat() if cutoff is not None else None,
        "class_order": list(CLASSES[sport]),
        "total": _group(games, rates, sport),
        "availability": {"total": dict(counts), "by_league": dict(sorted(availability.items()))},
        "leagues": {
            league: _group([games[i] for i in leagues[league]], rates[leagues[league]], sport)
            for league in sorted(set(leagues).union(availability))
        },
    }


def build_scorecard(basketball_records, basketball_checks, football_records, football_report,
                    football_evidence=None, odds_snapshots=None, target_policy=None, target_looks=()):
    """Combine parsed ledger snapshots into a JSON-serializable evaluation.

    odds_snapshots maps a sport to its archived bulletin snapshots. target_policy is the
    published pick-list policy; without one the report has no target_picks section.
    """
    odds_snapshots = odds_snapshots or {}
    books = {
        "basketball": MarketBook("basketball", odds_snapshots.get("basketball", ()),
                                 [item["fixture"] for record in basketball_records for item in record["forecasts"]]),
        "football": MarketBook("football", odds_snapshots.get("football", ()),
                               [record["fixture"] for record in football_records]),
    }
    basketball, basketball_cutoff, basketball_availability = _basketball_games(
        basketball_records, basketball_checks, books["basketball"])
    football, football_cutoff, football_availability, conflicts = _football_games(
        football_records, football_report, football_evidence, books["football"])
    cutoff = max((value for value in (basketball_cutoff, football_cutoff) if value is not None),
                 default=None)
    sports = {
        "basketball": _sport_summary(basketball, basketball_cutoff, "basketball", basketball_availability),
        "football": _sport_summary(football, football_cutoff, "football", football_availability),
    }
    for sport, book in books.items():
        sports[sport]["market_join"] = book.summary()
    sports["basketball"]["handicap_probability"] = _handicap_probability(
        basketball, books["basketball"].line_counts)
    missing_kickoff = {league: counts["no_verified_kickoff"]
                       for league, counts in football_availability.items()
                       if counts["no_verified_kickoff"]}
    sports["basketball"]["selected_forecasts"] = _selected_forecasts(basketball, "basketball")
    sports["football"]["selected_forecasts"] = _selected_forecasts(football, "football")
    sports["football"]["double_chance"] = _double_chance_summary(football)
    sports["football"]["publisher_finals_excluded_no_verified_kickoff"] = sum(missing_kickoff.values())
    sports["football"]["kickoff_exclusions_by_league"] = dict(sorted(missing_kickoff.items()))
    sports["football"]["final_conflicts"] = conflicts
    sports["football"]["source_errors"] = football_report.get("source_errors", []) if football_report else []
    report = {
        "spec": "live-scorecard-v1",
        "data_cutoff_utc": cutoff.isoformat() if cutoff is not None else None,
        "definitions": dict(DEFINITIONS),
        "sports": sports,
    }
    if target_policy is not None:
        report["target_picks"] = score_list(target_policy, _target_games(basketball, football), target_looks)
    return report


def _target_games(basketball, football):
    return [(sport, game.start, game.fixture, game.prediction, *game.final_score, game.frozen_at)
            for sport, games in (("basketball", basketball), ("football", football)) for game in games]


def settled_games(basketball_records, basketball_checks, football_records, football_report,
                  football_evidence=None):
    """The scored games in the shape the pick list's stop rule reads."""
    return _target_games(_basketball_games(basketball_records, basketball_checks)[0],
                         _football_games(football_records, football_report, football_evidence)[0])


def _display(value, percent=False):
    if value is None:
        return "—"
    return f"{value:.1%}" if percent else f"{value:.4f}"


def _interval(value, bounds, percent=False):
    text = _display(value, percent)
    if bounds is None or value is None:
        return text
    return f"{text} [{_display(bounds[0], percent)}, {_display(bounds[1], percent)}]"


def _selected_markdown(selected):
    excluded = ", ".join(selected["excluded_leagues"]) or "none"
    lines = ["", "### Selected forecasts", "",
             f"Favourite probability at least {selected['min_favourite_probability']:.0%}, "
             f"registered {selected['registered_at_utc']}. Excluded leagues: {excluded}."]
    lines.extend(f"- {league} excluded. {reason}"
                 for league, reason in selected["excluded_leagues"].items())
    for name, cohort in selected["cohorts"].items():
        total = cohort["total"]
        lines += ["", f"#### {SELECTION_COHORTS[name]}", "",
                  f"Scored games {total['scored']}. Removed by league exclusion {total['excluded_by_league']}.",
                  "",
                  "| League | n | Scored | Removed by exclusion | Coverage | Share of selected "
                  "| Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for league, row in [("Total", total), *cohort["leagues"].items()]:
            share = (1.0 if row["n"] else None) if league == "Total" else row["share_of_selected"]
            label = f"{league} (excluded)" if row.get("excluded_reason") else league
            metrics = [_interval(row[key], row["ci95"][key], key == "accuracy")
                       for key in ("accuracy", "log_loss", "brier")]
            lines.append(f"| {label} | {row['n']} | {row['scored']} | {row['excluded_by_league']} | "
                         f"{_display(row['coverage'], True)} | {_display(share, True)} | "
                         f"{' | '.join(metrics)} |")
    return lines


def _double_chance_markdown(chance):
    lines = ["", "### Football double chance", "",
             "An easier target (two of three outcomes). Do not compare it with 1X2 accuracy.", "",
             "| League | n | Double chance hit rate (95% CI) | Always home or draw |",
             "|---|---:|---:|---:|"]
    for league, row in [("Total", chance["total"]), *chance["leagues"].items()]:
        lines.append(f"| {league} | {row['n']} | {_interval(row['hit_rate'], row['ci95'], True)} | "
                     f"{_display(row['home_or_draw_rate'], True)} |")
    return lines


def _handicap_markdown(block):
    statuses = ", ".join(f"{key.replace('_', ' ')}: {value}" for key, value in block["line_join"].items())
    lines = ["", "### Handicap-implied win probability", "",
             f"Accuracy, log loss and Brier are shown only from {block['minimum_games']} games; "
             "below that only the count.",
             "Home win probability Φ(−home line / σ), with σ read from the frozen 80% margin interval "
             "(docs/market-handicap-probability.md). It is not part of the market rows or the blend.",
             f"Handicap line join for scored games: {statuses or 'no rows'}. "
             f"Left out for missing or inconsistent σ: {block['excluded_missing_sigma']}. "
             f"Games without a winner price: {block['without_winner_price']}."]
    if block["status"] != "available":
        lines.append(f"Games {block['games']}: {block['status']}.")
        return lines
    lines += ["", "| Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |",
              "|---|---:|---:|---:|---:|"]
    for label, metrics in (("Handicap-implied", block["handicap"]),
                           ("Model on handicap games", block["model_same_games"])):
        cells = [_interval(metrics[key], metrics["ci95"][key], key == "accuracy")
                 for key in ("accuracy", "log_loss", "brier")]
        lines.append(f"| {label} | {metrics['n']} | {' | '.join(cells)} |")
    return lines


def _coverage_markdown(joined):
    lines = ["", "### Bulletin coverage of scored games", "",
             "| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |",
             "|---|---:|---:|---:|---:|---|"]
    for league, row in joined["coverage"].items():
        reasons = ", ".join(f"{key.replace('_', ' ')}: {value}" for key, value in row["reasons"].items())
        recent = row["recent"]
        lines.append(f"| {league} | {row['games']} | {row['in_bulletin']} | {row['matched']} | "
                     f"{recent['games']} / {recent['in_bulletin']} / {recent['matched']} | {reasons or 'none'} |")
    for league, names in joined["unresolved_names"].items():
        lines.append(f"- {league} unresolved bulletin names: {', '.join(names)}.")
    return lines


def markdown(report):
    """Render the same scorecard as readable Markdown tables."""
    lines = ["# Live forecast scorecard", "",
             f"Data cutoff (UTC) **{report['data_cutoff_utc'] or 'unavailable'}**.", "",
             "## Definitions", ""]
    lines.extend(f"- **{key.replace('_', ' ').capitalize()}**. {value}"
                 for key, value in report["definitions"].items())
    for sport, summary in report["sports"].items():
        groups = [("Total", summary["total"]), *summary["leagues"].items()]
        lines += ["", f"## {sport.capitalize()}", "",
                  f"Ledger cutoff (UTC) **{summary['cutoff_utc'] or 'unavailable'}**.",
                  f"Class order is {', '.join(summary['class_order'])}."]
        if sport == "football":
            count = summary["publisher_finals_excluded_no_verified_kickoff"]
            lines.append(f"Excluded {count} publisher finals without a verified kickoff timestamp.")
            if count:
                breakdown = ", ".join(f"{league} {n}"
                                      for league, n in summary["kickoff_exclusions_by_league"].items())
                lines.append(f"Kickoff exclusions by league ({breakdown}).")
            lines.append(f"Source errors in the football daily report: {len(summary['source_errors'])}.")
            for conflict in summary["final_conflicts"]:
                lines.append(f"- Excluded {conflict['league']} `{conflict['event_id']}`: {conflict['reason']}.")
        counts = summary["availability"]["total"]
        availability = ", ".join(f"{key.replace('_', ' ')}: {value}" for key, value in sorted(counts.items()))
        lines.append(f"Ledger availability: {availability or 'no rows'}.")
        joined = summary["market_join"]
        statuses = ", ".join(f"{key.replace('_', ' ')}: {value}" for key, value in joined["total"].items())
        lines.append(f"Archived odds join for scored games: {statuses or 'no rows'}.")
        if joined["quote_age_minutes"]:
            age = joined["quote_age_minutes"]
            lines.append(f"Joined quote age before tipoff: median {age['median'] / 60:.1f} h, "
                         f"maximum {age['maximum'] / 60:.1f} h.")
        lines += _coverage_markdown(joined)
        lines += ["", "| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |",
                  "|---|---|---:|---:|---:|---:|"]

        def metric_row(league, label, metrics):
            cells = []
            for name in ("accuracy", "log_loss", "brier"):
                value = _display(metrics[name], name == "accuracy")
                bounds = metrics["ci95"][name]
                if bounds is not None:
                    low, high = (_display(x, name == "accuracy") for x in bounds)
                    value += f" [{low}, {high}]"
                cells.append(value)
            return f"| {league} | {label} | {metrics['n']} | {' | '.join(cells)} |"

        for league, group in groups:
            for name in ("model", "always_home", "expanding_rate"):
                lines.append(metric_row(league, MODEL_NAMES[name], group[name]))
            market = group["market"]
            if market["status"] == "available":
                lines.append(metric_row(league, MODEL_NAMES["market"], market["metrics"]))
                lines.append(metric_row(league, "Model on market games", market["model_same_games"]))
                lines.append(metric_row(league, "Fixed 10/90 model-market blend (set in advance)",
                                        market["fixed_blend_same_games"]))
            else:
                lines.append(f"| {league} | Market (no market data) | 0 | — | — | — |")
        if "handicap_probability" in summary:
            lines += _handicap_markdown(summary["handicap_probability"])
        lines += ["", "### Model calibration", "",
                  "| League | Favourite probability | n | Forecast mean | Observed frequency |",
                  "|---|---|---:|---:|---:|"]
        for league, group in groups:
            for bin_ in group["calibration"]:
                lines.append(
                    f"| {league} | {bin_['lower']:.0%}–{bin_['upper']:.0%} | {bin_['n']} | "
                    f"{_display(bin_['forecast_mean'], True)} | {_display(bin_['observed_frequency'], True)} |"
                )
        if sport == "football":
            lines += ["", "### Model top picks and actual outcomes", "",
                      "| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |",
                      "|---|---|---:|---:|---:|---:|---:|"]
            for league, group in groups:
                for label, counts in group["class_frequencies"].items():
                    lines.append(
                        f"| {league} | {label} | {counts['top_pick_n']} | "
                        f"{_display(counts['top_pick_rate'], True)} | {counts['actual_n']} | "
                        f"{_display(counts['actual_rate'], True)} | "
                        f"{_display(counts['forecast_mean'], True)} |"
                    )
            lines += ["", "### Football confusion matrix", "",
                      "| League | Actual | Pick home | Pick draw | Pick away |",
                      "|---|---|---:|---:|---:|"]
            for league, group in groups:
                for label, (home, draw, away) in zip(CLASSES[sport], group["confusion_actual_by_pick"]):
                    lines.append(f"| {league} | {label} | {home} | {draw} | {away} |")
            lines += ["", "### Draw probability calibration", "",
                      "| League | Draw probability | n | Forecast mean | Draw frequency |",
                      "|---|---|---:|---:|---:|"]
            for league, group in groups:
                for bin_ in group["draw_calibration"]:
                    if bin_["n"]:
                        lines.append(
                            f"| {league} | {bin_['lower']:.0%}–{bin_['upper']:.0%} | {bin_['n']} | "
                            f"{_display(bin_['forecast_mean'], True)} | "
                            f"{_display(bin_['observed_frequency'], True)} |"
                        )
        else:
            lines += ["", "### Basketball score diagnostics", "",
                      "| League | Measure | n | Value |", "|---|---|---:|---:|"]
            labels = {
                "margin_absolute_error": "Margin MAE",
                "total_absolute_error": "Total MAE",
                "margin_in_80": "80% margin interval coverage",
                "total_in_80": "80% total interval coverage",
                "margin_width_80": "80% margin interval mean width",
                "total_width_80": "80% total interval mean width",
            }
            for league, group in groups:
                for key, result in group["basketball_diagnostics"]["score"].items():
                    value = _display(result["mean"], key.endswith("_in_80"))
                    lines.append(f"| {league} | {labels[key]} | {result['n']} | {value} |")
            lines += ["", "### Basketball winner and margin disagreement", "",
                      "| League | Compared | Disagreements | Probability pick correct | Margin pick correct |",
                      "|---|---:|---:|---:|---:|"]
            for league, group in groups:
                row = group["basketball_diagnostics"]["winner_margin"]
                lines.append(f"| {league} | {row['compared']} | {row['different']} | "
                             f"{row['probability_pick_correct']} | {row['margin_pick_correct']} |")
        lines += _selected_markdown(summary["selected_forecasts"])
        if sport == "football":
            lines += _double_chance_markdown(summary["double_chance"])
    if "target_picks" in report:
        lines += score_markdown(report["target_picks"])
    return "\n".join(lines) + "\n"
