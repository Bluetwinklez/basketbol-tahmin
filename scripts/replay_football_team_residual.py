"""Replay a fixed, team-level conditional win residual on frozen football forecasts."""

import argparse
from collections import defaultdict
from dataclasses import replace
from hashlib import sha256
import json
from math import exp, isclose, log

from bbtahmin.quality import timestamp
from pathlib import Path

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games

MIN_PRIORS = 3
PSEUDO = 8
WINDOW = 10
GAIN = 2


def residual_at(target, sides, priors):
    """Correct H/A conditional on a decisive result, leaving P(draw) unchanged."""
    h, d, a = target.probabilities
    recent = [[value for known_at, value in priors.get((target.league, side), ())
               if known_at < target.frozen_at][-WINDOW:] for side in sides]
    support = min(map(len, recent))
    if support < MIN_PRIORS or not h or not a:
        return target.probabilities, 0
    home_resid, away_resid = (sum(r) / (len(r) + PSEUDO) for r in recent)
    home_odds_multiplier = exp(GAIN * (home_resid - away_resid))
    new_h = (h+a) * (h * home_odds_multiplier) / (h * home_odds_multiplier + a)
    return (new_h, d, (h+a) - new_h), support


def build_history(games, fixtures):
    priors = defaultdict(list)
    for game in games:
        f = fixtures[game.league, game.event_id]
        start = timestamp(f["verified_start_utc"])
        if game.known_at is None or not game.frozen_at < start < game.known_at or game.outcome == 1:
            continue
        h, _, a = game.probabilities
        if h + a == 0:
            continue
        error = (game.outcome == 0) - h / (h + a)
        for side, value in ((f["home"], error), (f["away"], -error)):
            priors[game.league, side].append((game.known_at, value))
    for rows in priors.values():
        rows.sort(key=lambda pair: pair[0])
    return priors


def pick(p):
    return max(range(3), key=p.__getitem__)


def metrics(games):
    n = len(games)
    right = [pick(g.probabilities) == g.outcome for g in games]
    return {
        "n": n, "correct": sum(right), "accuracy": sum(right) / n,
        "brier": sum(sum((p - (i == g.outcome)) ** 2 for i, p in enumerate(g.probabilities))
                     for g in games) / n,
        "log_loss": -sum(log(max(1e-15, g.probabilities[g.outcome])) for g in games) / n,
        "draw_picks": sum(pick(g.probabilities) == 1 for g in games),
        "correct_draws": sum(pick(g.probabilities) == g.outcome == 1 for g in games),
    }


def compare(rows):
    if not rows:
        return None
    original, adjusted, support = zip(*rows, strict=True)
    return {
        "reference": metrics(original), "candidate": metrics(adjusted),
        "actual_draws": sum(g.outcome == 1 for g in original),
        "active": sum(n >= MIN_PRIORS for n in support),
        "switches": sum(pick(a.probabilities) != pick(b.probabilities) for a, b in
                        zip(original, adjusted, strict=True)),
        "changed_to_correct": sum(pick(a.probabilities) != a.outcome == pick(b.probabilities)
                                  for a, b in zip(original, adjusted, strict=True)),
        "changed_to_incorrect": sum(pick(a.probabilities) == a.outcome != pick(b.probabilities)
                                    for a, b in zip(original, adjusted, strict=True)),
    }


def report(root, base):
    data = root / "data/football_ledger"
    receipts = root / "data/football_fixture_checks" / SETTLEMENT_FILE
    card = root / "docs/kanit/live_scorecard/scorecard.json"
    latest = data / "latest.json"
    files = sorted((data / "forecasts").glob("*.json"))
    daily = json.loads(latest.read_bytes())
    games, cutoff, availability, _ = _football_games(
        [json.loads(x.read_bytes()) for x in files],
        daily, read_settlement_evidence(receipts))
    published = json.loads(card.read_bytes())["sports"]["football"]
    reference = metrics(games)
    if cutoff.isoformat() != published["cutoff_utc"] or any(
        not isclose(reference[k], published["total"]["model"][k], abs_tol=1e-12)
        for k in ("n", "accuracy", "brier", "log_loss")
    ):
        raise ValueError("published cohort does not reproduce")
    fixtures = {(r["fixture"]["league"], r["fixture"]["event_id"]): r["fixture"] for r in daily["forecasts"]}
    priors = build_history(games, fixtures)
    groups = defaultdict(list)
    rows = []
    for target in sorted(games, key=lambda g: g.frozen_at):
        fixture = fixtures[target.league, target.event_id]
        p, n = residual_at(target, (fixture["home"], fixture["away"]), priors)
        row = (target, replace(target, probabilities=p), n)
        rows.append(row)
        groups[target.league].append(row)
    split = rows[len(rows)//2][0].frozen_at
    return {
        "spec": "football-conditional-team-residual-replay-v1", "base": base,
        "cutoff_utc": cutoff.isoformat(), "availability": availability,
        "minimum_priors_per_team": MIN_PRIORS, "pseudo_count_per_team": PSEUDO,
        "latest_decisive_observations_per_team": WINDOW, "log_odds_gain": GAIN,
        "status": "retrospective_only_no_live_changes",
        "inputs": {p.name: sha256(p.read_bytes()).hexdigest() for p in (latest, receipts, card)},
        "pre_freeze_final_observations": sum(g.known_at is not None for g in games),
        "split_freeze_utc": split.isoformat(),
        "all": compare(rows), "active_only": compare([r for r in rows if r[2] >= MIN_PRIORS]),
        "early": compare([r for r in rows if r[0].frozen_at < split]),
        "late": compare([r for r in rows if r[0].frozen_at >= split]),
        "leagues": {k: compare(v) for k, v in sorted(groups.items())},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base", required=True, help="commit from which inputs were extracted")
    args = parser.parse_args()
    print(json.dumps(report(args.root, args.base), indent=2, sort_keys=True, allow_nan=False))
