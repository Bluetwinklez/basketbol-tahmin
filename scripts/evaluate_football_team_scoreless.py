"""Research replay: previous-season team scoreless-rate residual vs frozen 1X2."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from bbtahmin.football.distributions import poisson
from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games

PRIOR, TARGET = '2025-26', '2026-27'
TEAM_COUNTS = {'DE1': 18, 'EN1': 20, 'EN2': 24, 'ES1': 20, 'FR1': 18,
               'IT1': 20, 'NL1': 18, 'PT1': 18, 'TR1': 18}
# Official EFL 2025/26 playoff schedule plus the confirmed final.
EN2_PLAYOFFS = {
    ('2026-05-08', 'hull city afc', 'millwall fc'),
    ('2026-05-09', 'middlesbrough fc', 'southampton fc'),
    ('2026-05-11', 'millwall fc', 'hull city afc'),
    ('2026-05-12', 'southampton fc', 'middlesbrough fc'),
    ('2026-05-23', 'hull city afc', 'middlesbrough fc'),
}
# Exact historical controls, not a live collector or a generic cancellation rule.
REVIEWED = {
    'FR1': ('36b9239b431f57aa9c21d21d9f8dc7199a565c3fd31cdbed803798d0bc4a8933',
            'FR1_3f96c85008e6ebd98fe22c78', '2026-05-17', 'fc nantes', 'toulouse fc',
            '2026-05-27', None),
    'NL1': ('edd79a3a226463f363e5b7369caf48eacbd133d0f0519ef6ce40bebab24febd6',
            'NL1_408a28da043ec8734519bccc', '2026-05-10', 'nac breda', 'sc heerenveen',
            '2026-05-11', (2, 0)),
}
SHRINKAGE = 0.5
CAP = 0.10


def regular_stage(rows, league):
    if league != 'EN2':
        return rows
    def identity(row):
        return row['date'], row['home'], row['away']
    marked = [identity(row) for row in rows if identity(row) in EN2_PLAYOFFS]
    if not marked:
        return rows
    if len(marked) != len(EN2_PLAYOFFS) or set(marked) != EN2_PLAYOFFS:
        return []
    return [row for row in rows if identity(row) not in EN2_PLAYOFFS]


def apply_reviewed(rows, league, digest):
    """Return a separate regulation-only research view with exact provenance."""
    expected, mid, match_day, home, away, decided, full_score = REVIEWED[league]
    if digest != expected:
        raise ValueError(f'{league}: reviewed archive hash changed')
    partial = [r for r in rows if r.get('status') != 'final']
    if len(partial) != 1:
        raise ValueError(f'{league}: expected one unverified fixture')
    [row] = partial
    if (tuple(row[k] for k in ('event_id', 'date', 'home', 'away'))
            != (mid, match_day, home, away)
            or row['status'] != 'unverified'
            or row['home_goals'] is not None or row['away_goals'] is not None
            or row['season'] != PRIOR or row['league'] != league):
        raise ValueError(f'{league}: reviewed fixture no longer matches')
    result = [r for r in rows if r is not row]
    if full_score is not None:
        result.append(dict(row, status='final', home_goals=full_score[0], away_goals=full_score[1]))
    return result, (home, away) if full_score is None else None, date.fromisoformat(decided)


def profile(rows, league, *, nonregulation_pair=None):
    """Refuse non-complete or misidentified season aggregates."""
    rows = regular_stage(rows, league)
    n = TEAM_COUNTS[league]
    if len(rows) != n * (n - 1) - int(nonregulation_pair is not None):
        return None
    teams = defaultdict(lambda: ([], []))
    pairs = set()
    dates = []
    for r in rows:
        h, a = r['home'], r['away']
        gf, ga = r['home_goals'], r['away_goals']
        if (not h or not a or h == a or (h, a) in pairs or
                r['league'] != league or r['season'] != PRIOR or r['status'] != 'final' or
                type(gf) is not int or type(ga) is not int or min(gf, ga) < 0):
            return None
        pairs.add((h, a))
        dates.append(date.fromisoformat(r['date']))
        teams[h][0].append(gf)
        teams[h][1].append(ga)
        teams[a][0].append(ga)
        teams[a][1].append(gf)
    if len(teams) != n or nonregulation_pair in pairs:
        return None
    def residual(values):
        return float(np.mean(np.asarray(values) == 0) - math.exp(-np.mean(values)))
    return max(dates), {team: tuple(residual(v) for v in stats) for team, stats in teams.items()}


def adjust_zero(mass, residual):
    out = mass.copy()
    p0 = float(np.clip(mass[0] + np.clip(residual, -CAP, CAP), .001, .999))
    out[1:] *= (1 - p0) / out[1:].sum()
    out[0] = p0
    return out


def probabilities(h, a):
    grid = np.outer(h, a)
    return np.array([np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()])


def transform(game, row, profiles):
    original = np.asarray(game.probabilities, dtype=float)
    fixture, pred = row['fixture'], row['prediction']
    if fixture.get('season') != TARGET or profiles.get(game.league) is None:
        return original, 'incomplete_or_wrong_season'
    last_day, teams = profiles[game.league]
    if last_day >= game.frozen_at.date():
        return original, 'unavailable_at_cutoff'
    h, a = [teams.get(fixture[side]) for side in ('home', 'away')]
    if h is None or a is None:
        return original, 'missing_prior_team'
    hf, af = [poisson.pmf(np.arange(41), pred[k]) for k in
              ('expected_home_goals', 'expected_away_goals')]
    if not np.allclose(probabilities(hf, af), original, rtol=0, atol=1e-8):
        return original, 'not_independent_poisson'
    offset_home = SHRINKAGE * (h[0] + a[1]) / 2
    offset_away = SHRINKAGE * (a[0] + h[1]) / 2
    return probabilities(adjust_zero(hf, offset_home), adjust_zero(af, offset_away)), 'active'


def scores(games, p):
    y = np.array([g.outcome for g in games])
    p = np.array(p)
    best = p.argmax(axis=1)
    return dict(n=len(y), correct=int(sum(best == y)), accuracy=float(np.mean(best == y)),
                brier=float(np.mean(np.sum((p - np.eye(3)[y])**2, axis=1))),
                log_loss=float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-15, 1)).mean()),
                picks_draw=int(sum(best == 1)), correct_draws=int(sum((best == 1) & (y == 1))))


def report(root, reviewed=()):
    ledger = root / 'data/football_ledger'
    records = [json.loads(p.read_text(encoding='utf8')) for p in sorted((ledger/'forecasts').glob('*.json'))]
    latest = json.loads((ledger/'latest.json').read_text(encoding='utf8'))
    evidence = read_settlement_evidence(root/'data/football_fixture_checks'/SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, latest, evidence)
    # Use the independently checksum-verified frozen prediction, not mutable daily parameters.
    keys = {(g.league, g.event_id, g.frozen_at.isoformat()) for g in games}
    index = {}
    for row in sorted(records, key=lambda r: r['payload_sha256']):
        f = row['fixture']
        k = (f['league'], f['event_id'], row['recorded_at_utc'])
        if k in keys:
            index.setdefault(k, row)
    profiles, sources = {}, {}
    for league in TEAM_COUNTS:
        path = root / f'data/football/{league}_{PRIOR}.json.gz'
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        rows = json.loads(gzip.decompress(raw))['rows']
        if league in reviewed:
            projected, absent, decided = apply_reviewed(rows, league, digest)
            if (fit := profile(projected, league, nonregulation_pair=absent)) is None:
                raise ValueError(f'{league}: projected archive is not complete for regulation')
            profiles[league] = (max(fit[0], decided), fit[1])
            sources[league] = dict(sha256=digest, complete=absent is None,
                                   regulation_games=len(projected), evidence_day=decided.isoformat(),
                                   reviewed_case='resumed_final' if absent is None else 'administrative_excluded')
        else:
            profiles[league] = profile(rows, league)
            sources[league] = dict(sha256=digest, complete=profiles[league] is not None)
    tested = [transform(g, index[g.league, g.event_id, g.frozen_at.isoformat()], profiles) for g in games]
    def paired(ids):
        subset = [games[i] for i in ids]
        before = [games[i].probabilities for i in ids]
        after = [tested[i][0] for i in ids]
        return dict(reference=scores(subset, before), candidate=scores(subset, after),
                    flags=dict(Counter(tested[i][1] for i in ids)),
                    actual_draws=sum(g.outcome == 1 for g in subset),
                    changed=int(np.sum(np.argmax(before, axis=1) != np.argmax(after, axis=1))))
    return dict(spec='team-scoreless-replay-v1', cutoff_utc=cutoff.isoformat(), sources=sources,
                all=paired(list(range(len(games)))),
                leagues={lg: paired([i for i,g in enumerate(games) if g.league==lg])
                         for lg in sorted({g.league for g in games})})


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument('--reviewed', action='append', choices=sorted(REVIEWED), default=[])
    args = cli.parse_args()
    print(json.dumps(report(args.root, args.reviewed), indent=2, allow_nan=False))
