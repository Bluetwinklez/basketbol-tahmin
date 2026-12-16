"""Re-score legacy day-only football forecasts separately from the live scorecard."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import re
import subprocess

import numpy as np

from bbtahmin.experiment_metrics import losses
from bbtahmin.football.daily import digest
from bbtahmin.football.fixture_confirmation import read_settlement_evidence, settlement_finals
from bbtahmin.live_scorecard import _football_games
from bbtahmin.quality import timestamp


PIN = '0229af1185609dd0923d856a14f55e7c7a935a4e'
CLASSES = ('home', 'draw', 'away')
REPO = 'Bluetwinklez/basketbol-tahmin'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def verify_frozen(raw, want_hash, row):
    if hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest() != want_hash:
        raise ValueError('Forecast does not match the committed freeze manifest')
    data = json.loads(raw)
    payload = {k: v for k, v in data.items() if k != 'payload_sha256'}
    if (data['spec'] != 'football-prospective-v1' or digest(payload) != data['payload_sha256']
            or data['fixture'] != row['fixture'] or data['prediction'] != row['prediction']
            or timestamp(data['recorded_at_utc']) != timestamp(row['recorded_at_utc'])):
        raise ValueError('Frozen checksum or exact daily-ledger identity mismatch')
    return data


def compatible(row, final, cutoff):
    fixture = row['fixture']
    result = row['result']
    pid = str(final['provider_event_id'])
    if (row['status'] != 'publisher_final' or row.get('fixture_review')
            or fixture.get('verified_start_utc') or fixture.get('date_precision') != 'day'
            or final['status'] != 'final' or not re.fullmatch('[0-9]+', pid)
            or final['source_url'] != f'https://www.espn.com/soccer/game/_/gameId/{pid}'
            or any(final[k] != fixture[k] for k in ('league', 'event_id', 'home', 'away'))
            or not all(re.fullmatch('[0-9]+', str(final.get(k))) for k in ('provider_home_id','provider_away_id'))
            or str(final['provider_home_id']) == str(final['provider_away_id'])
            or final['season_year'] != int(fixture['season'][:4])):
        raise ValueError('Fixture identity, date-only evidence or publisher mismatch')
    start, seen, frozen = map(timestamp, (final['start_utc'], final['captured_at'], row['recorded_at_utc']))
    if (start.date().isoformat() != fixture['date'] or not frozen < start < seen <= cutoff):
        raise ValueError('Rescheduled or cutoff-violating fixture')
    goals = (final['home_score'], final['away_score'])
    if (any(type(g) is not int or g < 0 for g in goals)
            or goals != (result['actual_home'], result['actual_away'])):
        raise ValueError('Final scores disagree')
    outcome = 'home' if goals[0] > goals[1] else 'away' if goals[0] < goals[1] else 'draw'
    if result['actual_outcome'] != outcome:
        raise ValueError('Reported outcome disagrees with final')
    return start, outcome


def publication(frozen_at, start, matches):
    stamps = sorted(timestamp(t) for t in matches)
    if not stamps or stamps[0] < timestamp(frozen_at):
        raise ValueError('Missing matching remote blob or inconsistent publication clock')
    return stamps[0], stamps[0] < start


def use_provider(provider_set, spent, held):
    if len(provider_set) != 1:
        raise ValueError('Audit cohort lacks a unique acceptable fixture')
    provider = next(iter(provider_set))
    if provider in spent or provider in held:
        raise ValueError(f'Duplicate or held provider identity: {provider}')
    spent.add(provider)
    return provider


def summarise(pairs):
    y, p = zip(*pairs)
    values = losses(y, p)
    acc, ll, bs = values.mean(axis=0)
    probs = np.asarray(p)
    return dict(games=len(y), correct=int(values[:, 0].sum()), accuracy=float(acc),
                brier=float(bs), log_loss=float(ll), actual_draws=y.count(1),
                draw_picks=int((probs.argmax(axis=1) == 1).sum()))


def audit(root, receipts):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args])

    if git('rev-parse', 'HEAD').decode().strip() != PIN or git('status', '--porcelain', '--', 'data', 'docs/kanit'):
        raise ValueError('Use a clean pinned evidence checkout')
    if (len(receipts) != 2 or len({r['commit'] for r in receipts}) != 2
            or len({r['run_id'] for r in receipts}) != 2):
        raise ValueError('Expected the two distinct original push receipts')
    for receipt in receipts:
        if (receipt['repo'] != REPO or receipt['event'] != 'push'
                or not re.fullmatch('[0-9a-f]{40}', receipt['commit'])
                or receipt['url'] != f"https://github.com/{REPO}/actions/runs/{receipt['run_id']}"):
            raise ValueError('Expected exact repository push evidence')
        git('cat-file', '-e', receipt['commit']+'^{commit}')
    report = read(root / 'data/football_ledger/latest.json')
    cutoff = timestamp(report['checked_at_utc'])
    book = read_settlement_evidence(root / 'data/football_fixture_checks/settlement_finals.json')
    registry = read(root / 'data/football/fixture_reviews.json')['reviews']
    held_keys = {f"{r['league']}:{r['provider_event_id']}" for r in registry.values() if r.get('provider_event_id')}
    approved = settlement_finals(book, held_ids=registry, held_provider_keys=held_keys, now=cutoff)
    finals = {(f['league'], f['event_id']): f for f in approved}
    aliases = defaultdict(set)
    for provider, observations in book['fixtures'].items():
        for f in observations:
            if timestamp(f['captured_at']) <= cutoff:
                aliases[(f['league'], f['event_id'])].add(provider)
    manifest = read(root / 'docs/kanit/improvement/baseline.json')['portable_forecast_files']
    folder = root / 'data/football_ledger/forecasts'
    base_games, _, availability, _ = _football_games(
        [read(p) for p in sorted(folder.glob('*.json'))], report, book)
    excluded = sum(c['no_verified_kickoff'] for c in availability.values())
    base_keys = {(g.league, g.event_id) for g in base_games}
    spent_providers = {p for k in base_keys for p in aliases[k]}
    for row in report['forecasts']:
        f = row['fixture']
        pid = (f.get('independent_fixture') or {}).get('provider_event_id')
        if pid and (f['league'], f['event_id']) in base_keys:
            spent_providers.add(f"{f['league']}:{pid}")
    base_pairs = [(g.outcome, g.probabilities) for g in base_games]
    annotated = []
    groups = {name: [] for name in ('pregame_receipt', 'unattested_at_kickoff')}
    league_groups = defaultdict(list)
    for row in report['forecasts']:
        f = row['fixture']
        eid, league = f['event_id'], f['league']
        key = (league, eid)
        if (row['status'] != 'publisher_final' or f.get('verified_start_utc')
                or row.get('fixture_review') or eid in registry):
            continue
        provider_set = aliases[key]
        if key in base_keys or key not in finals:
            raise ValueError(f'Audit cohort is already scored or has no approved final: {eid}')
        provider = use_provider(provider_set, spent_providers, held_keys)
        final = finals[key]
        if provider != f"{league}:{final['provider_event_id']}":
            raise ValueError(f'Alias does not name accepted provider: {eid}')
        path = folder / f'{eid}.json'
        rel = path.relative_to(root).as_posix()
        raw = git('show', f'{PIN}:{rel}')
        data = verify_frozen(raw, manifest[rel], row)
        start, outcome = compatible(row, final, cutoff)
        matches = []
        for receipt in receipts:
            match = subprocess.run(['git', '-C', str(root), 'show', f"{receipt['commit']}:{rel}"],
                                   capture_output=True, check=False)
            if match.returncode == 0:
                if match.stdout != raw:
                    raise ValueError(f'Published blob differs from current frozen bytes: {eid}')
                matches.append(receipt['observed_at'])
        observed, timely = publication(data['recorded_at_utc'], start, matches)
        label = 'pregame_receipt' if timely else 'unattested_at_kickoff'
        probs = data['prediction']['probabilities']
        pair = (CLASSES.index(outcome), tuple(probs[c] for c in CLASSES))
        groups[label].append(pair)
        league_groups[(label, league)].append(pair)
        annotated.append([league, eid, str(final['provider_event_id']), label,
                          observed.isoformat(), start.isoformat(), outcome,
                          CLASSES[int(np.argmax(pair[1]))]])
    if len(annotated) != excluded:
        raise ValueError('Coverage audit does not reconcile with published exclusion count')
    strong, weak = groups.values()
    base = summarise(base_pairs)
    published = read(root / 'docs/kanit/live_scorecard/scorecard.json')['sports']['football']['total']['model']
    for name in ('accuracy', 'brier', 'log_loss'):
        if not np.isclose(published[name], base[name], atol=1e-12, rtol=0):
            raise ValueError('Published baseline not reproduced')
    if published['n'] != base['games']:
        raise ValueError('Published denominator not reproduced')
    return dict(spec='football-freeze-coverage-audit-v1', base_commit=PIN,
                common_cutoff_utc=cutoff.isoformat(), original_scorecard=base,
                excluded_no_time=excluded, push_receipts=receipts,
                pregame_receipt=summarise(strong), unattested_at_kickoff=summarise(weak),
                all_diagnostic=summarise(strong+weak),
                sensitivity_verified=summarise(base_pairs+strong),
                sensitivity_internal_only=summarise(base_pairs+strong+weak),
                leagues={k: {league:summarise(items) for (label, league), items in sorted(league_groups.items())
                             if label == k} for k in groups},
                columns=['league','fixture_id','espn_id','cohort','observed_at','kickoff','outcome','pick'],
                rows=sorted(annotated))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path, help='Clean checkout of the pinned evidence commit')
    p.add_argument('receipts', type=Path)
    p.add_argument('--summary', action='store_true', help='Omit the per-match audit rows')
    args = p.parse_args()
    result = audit(args.root.resolve(), read(args.receipts))
    if args.summary:
        del result['rows'], result['columns']
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
