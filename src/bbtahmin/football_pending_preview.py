"""Read-only coverage audit: accepted independent finals missing from the daily football ledger."""

from collections import defaultdict

import numpy as np

from .experiment_metrics import losses, validate
from .live_scorecard import _football_evidence, _football_games, _football_observation, _game, _key, _retain_earliest
from .quality import timestamp


def _summary(games):
    if not games:
        return {"n": 0, "correct": 0, "accuracy": None, "brier": None, "log_loss": None}
    outcomes, probabilities = validate(
        np.array([game.outcome for game in games]), np.array([game.probabilities for game in games]))
    scores = losses(outcomes, probabilities)
    return dict(n=len(games), correct=int(scores[:, 0].sum()), accuracy=float(scores[:, 0].mean()),
                log_loss=float(scores[:, 1].mean()), brier=float(scores[:, 2].mean()))


def preview(records, report, evidence):
    """Keep the published scoring path intact; never write or relabel production records."""
    baseline, cutoff, _, _ = _football_games(records, report, evidence)
    if cutoff is None:
        raise ValueError("No daily football report")
    aliases, visible, accepted = _football_evidence(evidence, cutoff)
    frozen = {}
    provider_keys = defaultdict(set)
    for record in records:
        fixture = record["fixture"]
        _retain_earliest(frozen, fixture, record, record)
        provider = fixture.get("independent_fixture", {}).get("provider_event_id")
        if provider:
            provider_keys[(fixture["league"], str(provider))].add(_key(fixture))
    for key, providers in aliases.items():
        for provider in providers:
            provider_keys[provider].add(key)

    additions = []
    rows = []
    for row in report["forecasts"]:
        if row["status"] != "pending" or row.get("fixture_review") or row.get("result") is not None:
            continue
        fixture = row["fixture"]
        key = _key(fixture)
        source = fixture.get("independent_fixture", {})
        identity = source.get("provider_event_id")
        if not isinstance(identity, str) or not identity.isascii() or not identity.isdigit():
            continue
        provider = (fixture["league"], identity)
        if provider_keys[provider] != {key} or aliases.get(key) != {provider}:
            continue
        fact = accepted.get(provider)
        if not fact or not fixture.get("verified_start_utc"):
            continue
        start = timestamp(fixture["verified_start_utc"])
        # Require the independently verified fixture that was in the frozen record.
        fields = ("league", "event_id", "home", "away", "season_year", "provider_home_id", "provider_away_id")
        if any(source.get(field) is None or source[field] != fact.get(field) for field in fields):
            continue
        if (source.get("status") != "scheduled" or source.get("source_url") != fact.get("source_url")
                or not source.get("start_utc") or not source.get("captured_at")
                or source["provider_home_id"] == source["provider_away_id"]
                or timestamp(source["start_utc"]) != start
                or not timestamp(source["captured_at"]) <= frozen[key][0] < start):
            continue
        result = {"actual_home": fact.get("home_score"), "actual_away": fact.get("away_score")}
        if any(type(score) is not int or score < 0 for score in result.values()):
            continue
        known, conflict = _football_observation(fixture, result, start, {provider}, aliases[key], visible, accepted)
        if conflict or known is None or not start < known <= cutoff:
            continue
        game = _game("football", frozen[key], start, known, result)
        additions.append(game)
        rows.append(dict(league=game.league, event_id=game.event_id, provider_event_id=identity,
                         frozen_at=game.frozen_at.isoformat(), captured_at=known.isoformat(),
                         forecast_sha256=frozen[key][1], score=list(game.final_score),
                         **_summary([game])))
    leagues = {}
    for league in sorted({game.league for game in baseline + additions}):
        old = [game for game in baseline if game.league == league]
        new = [game for game in additions if game.league == league]
        leagues[league] = dict(published_cohort=_summary(old), additions=_summary(new), combined=_summary(old + new))
    return dict(research_only=True, interpretation="Coverage change only; no model improvement",
                cutoff=cutoff.isoformat(), published_cohort=_summary(baseline), additions=_summary(additions),
                combined=_summary(baseline + additions), leagues=leagues,
                rows=sorted(rows, key=lambda row: (row["league"], row["event_id"])))
