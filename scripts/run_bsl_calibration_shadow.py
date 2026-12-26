"""Freeze BSL calibration pairs and settle only publisher timestamped finals."""
import argparse
import hashlib
import json
from http.client import IncompleteRead
from pathlib import Path

import pandas as pd

from bbtahmin import regional_model, shadow, shadow_models
from bbtahmin.football.data import write_json
from bbtahmin.quality import assess, timestamp
from bbtahmin.veri import turkey

ROOT = Path('docs/kanit/improvement/bsl-calibration-forward-v1')
INPUTS = tuple(Path('data/competitions') / name for name in
               ('TR_BSL.parquet', 'TR_BSL_teams.json', 'TR_BSL_fixture_ids.json'))
POLICY = dict(version='bsl-calibration-forward-v1', league='TR_BSL',
              reference='existing regional selected learner',
              candidate='regularized sigmoid of ensemble, first half of preceding validation season',
              minimum_review_games=100, minimum_review_days=20,
              cohort_rule='fresh public fixtures within seven days, frozen once before start',
              final_rule='same publisher event ID, matchEnded, timestamped start, positive non-tied score',
              promotion_allowed=True, production_default_changed=False)


def utc_provider(value):
    point = pd.Timestamp(value)
    if pd.isna(point):
        raise ValueError('Missing publisher timestamp')
    return point.tz_localize('UTC') if point.tzinfo is None else point.tz_convert('UTC')


def observations(payload, year, captured, registry, source=None):
    # Reuse the established competition and provider-to-canonical team mapping.
    normalized = turkey.fixtures(payload, year, captured.isoformat(), registry)
    raw = {str(row['id']): row for row in payload['data']}
    if len(raw) != len(normalized) or not normalized:
        raise ValueError('Empty or duplicate beIN event identities')
    scheduled, finals = [], []
    for item in normalized:
        provider_id = item['source_event_id']
        row = raw[provider_id]
        fact = dict(event_id=item['mac_id'], provider_event_id=provider_id, league='TR_BSL',
                    home=item['ev'], away=item['dep'], start_utc=item['tarih_utc'].isoformat(),
                    captured_at=captured.isoformat(), source_url=source or item['source_url'])
        status = row['liteMatchStatus']
        if status == 'preMatch' and item['tarih_utc'] > captured:
            scheduled.append(dict(fact, status='scheduled'))
        if status != 'matchEnded':
            continue
        try:
            start = utc_provider(row['matchStarted'])
            home, away = row['score']['homeScore'], row['score']['awayScore']
        except (KeyError, TypeError, ValueError):
            continue  # An unverifiable final is not a synthetic result.
        if start >= captured or start.year not in (year, year + 1):
            continue
        if any(type(n) is not int or n <= 0 for n in (home, away)) or home == away:
            continue
        finals.append(dict(fact, start_utc=start.isoformat(), status='final',
                           home_score=home, away_score=away))
    return scheduled, finals


def round_source(season_id, round_no):
    if type(season_id) is not int or season_id < 1 or type(round_no) is not int or round_no < 1:
        raise ValueError('Invalid publisher season or round')
    return f'https://beinsports.com.tr/api/fixture?a=l&o=393&s={season_id}&r={round_no}&st=0'


def round_observations(text, year, captured, registry, season_id, round_no):
    source = round_source(season_id, round_no)
    rows = json.loads(text)['Data']
    if not isinstance(rows, list) or not rows or any(
        not isinstance(row, dict) or type(row.get('round')) is not int or row['round'] != round_no for row in rows
    ):
        raise ValueError('Missing or wrong beIN round')
    return observations({'data': rows}, year, captured, registry, source)


def current_utc():
    return pd.Timestamp.now(tz='UTC')


def collect(registry, rounds=()):
    source = turkey.CURRENT + 'fikstur'
    html = turkey.fetch(source, refresh=True)
    captured = current_utc()
    year = captured.year if captured.month >= 7 else captured.year - 1
    payload = turkey.next_data(html, year)
    upcoming, finals = observations(payload, year, captured, registry)
    metadata = payload['orgData']
    active = metadata['activeRound']
    season = metadata['activeSeason']
    current = active['round']
    allowed = {entry['round'] for entry in season.get('beinSportsFixtureWeekList', ())
               if entry['stageId'] == active['stageId']}
    selected = ({current - 1, current + 1} & allowed) | set(rounds)
    if not selected <= allowed:
        raise ValueError('Requested round is not in the active season and competition stage')
    seen = {str(row['id']) for row in payload['data']}
    coverage = [dict(round=current, source_url=source, source_rows=len(payload['data']),
                     scheduled=len(upcoming), finals=len(finals))]
    source_errors = []
    for number in sorted(selected - {current}):
        url = round_source(season['id'], number)
        try:
            text = turkey.fetch(url, refresh=True)
            observed_at = current_utc()
            more, ended = round_observations(text, year, observed_at, registry, season['id'], number)
            ids = {str(row['id']) for row in json.loads(text)['Data']}
            if ids & seen:
                raise ValueError('Duplicate publisher ID across rounds')
        except (OSError, IncompleteRead, KeyError, TypeError, ValueError) as exc:
            source_errors.append(dict(round=number, source_url=url, error=type(exc).__name__))
            continue
        seen.update(ids)
        digest = hashlib.sha256(text.encode('utf8')).hexdigest()
        upcoming.extend(dict(row, source_sha256=digest) for row in more)
        finals.extend(dict(row, source_sha256=digest) for row in ended)
        coverage.append(dict(round=number, source_url=url, source_rows=len(ids),
                             scheduled=len(more), finals=len(ended), fetched_sha256=digest))
    return captured, upcoming, finals, coverage, source_errors


def run(root=ROOT, rounds=()):
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
    registry = json.loads(INPUTS[-1].read_text(encoding='utf8'))
    captured, upcoming, finals, coverage, source_errors = collect(registry, rounds)
    directory, experiment = shadow.register(root, dict(POLICY,
        version='bsl-calibration-forward-v2-rounds',
        capture_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    all_directories = sorted((Path(root)/'experiments').iterdir())
    prior = {}
    for exp_dir in all_directories:
        for path in (exp_dir/'forecasts').glob('*.json'):
            saved = shadow.checked(json.loads(path.read_text(encoding='utf8')))
            item = saved['fixture']
            prior[(item['league'], item['provider_event_id'])] = item
    new, skipped = 0, []
    for fixture in sorted(upcoming, key=lambda row: (row['start_utc'], row['event_id'])):
        start = timestamp(fixture['start_utc'])
        if start > captured + pd.Timedelta(days=7):
            continue
        previous = prior.get((fixture['league'], fixture['provider_event_id']))
        if previous:
            if any(previous[k] != fixture[k] for k in ('home','away','start_utc')):
                skipped.append(dict(event_id=fixture['event_id'], reason='Fixture changed; original retained'))
            continue
        cutoff = pd.Timestamp.now(tz='UTC')
        if cutoff >= start:
            skipped.append(dict(event_id=fixture['event_id'],reason='Game started before fit'))
            continue
        reference = regional_model.predict('TR_BSL', fixture['home'], fixture['away'], start,
                                           information_time=cutoff, calibration_challenger=True)
        challenger = dict(reference, model='bsl-regional-sigmoid-ensemble-v1',
                          ev_kazanir=reference['tum_modeller']['calibrated_ensemble'])
        history = regional_model.load('TR_BSL')
        if any(hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest
               for path,digest in hashes.items()):
            raise ValueError('Input changed while fitting; no pair recorded for this game')
        clock = pd.Timestamp.now(tz='UTC')
        if clock >= start:
            skipped.append(dict(event_id=fixture['event_id'],reason='Game started during fit'))
            continue
        pair = {}
        for label, model in [('reference', reference), ('candidate', challenger)]:
            health = assess(model, history, now=cutoff)
            pair[label] = shadow_models.basketball(dict(model,
                selection_eligible=health['diagnostic_gate_passed']), clock)
            pair[label].update(training_cutoff_utc=model['training_cutoff'],
                               available_inputs_cutoff_utc=cutoff.isoformat())
        shadow.freeze(directory, experiment, fixture, pair, hashes, now=clock)
        prior[(fixture['league'], fixture['provider_event_id'])] = fixture
        new += 1
    # Settle both protocol versions with verifiable same-publisher finals.
    settlement_clock = current_utc()
    for experiment_dir in sorted((Path(root)/'experiments').iterdir()):
        records = [shadow.checked(json.loads(p.read_text(encoding='utf8')))
                   for p in (experiment_dir/'forecasts').glob('*.json')]
        fixtures = {r['fixture']['provider_event_id']: r for r in records}
        protocol = shadow.checked(json.loads((experiment_dir/'protocol.json').read_text(encoding='utf8')))
        for result in finals:
            record = fixtures.get(result['provider_event_id'])
            if record is None:
                continue
            try:
                shadow.validate_final(record, result, settlement_clock, protocol.get('policy', {}))
            except (KeyError, TypeError, ValueError) as exc:
                skipped.append(dict(event_id=result['event_id'], reason=f'Rejected final: {exc}'))
                continue
            key = shadow.checksum([result['league'], result['provider_event_id']])
            evidence = experiment_dir/'finals'/(key+'.json')
            if evidence.exists():
                original = shadow.checked(json.loads(evidence.read_text(encoding='utf8')))
                if any(original[k] != result[k] for k in ('home','away','start_utc','home_score','away_score')):
                    skipped.append(dict(event_id=result['event_id'], reason='Publisher revised final; report held for review'))
                    # Do not score either final until the conflict receives review.
                    marker=experiment_dir/'held_finals'/(key+'.json')
                    if not marker.exists():
                        shadow.save_new(marker, result)
                continue
            shadow.save_new(evidence, result)
    reports=[]
    for experiment_dir in sorted((Path(root)/'experiments').iterdir()):
        preserved=[{k:v for k,v in shadow.checked(json.loads(p.read_text(encoding='utf8'))).items()
                    if k!='sha256'} for p in sorted((experiment_dir/'finals').glob('*.json'))
                   if not (experiment_dir/'held_finals'/p.name).exists()]
        report=shadow.evaluate(experiment_dir,preserved,now=settlement_clock,active=experiment_dir==directory)
        reports.append(dict(experiment_id=experiment_dir.name,**report))
    summary=dict(new_forecasts=new, scheduled_source_rows=len(upcoming),
                 published_timestamped_finals=len(finals), coverage=coverage, source_errors=source_errors,
                 experiments=reports, skipped=skipped)
    write_json(Path(root)/'latest.json',summary)
    return summary


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT)
    parser.add_argument('--round', type=int, action='append', default=[],
                        help='Also check a known round in the active competition stage')
    args=parser.parse_args()
    print(json.dumps(run(args.output, args.round),ensure_ascii=False,indent=2))
