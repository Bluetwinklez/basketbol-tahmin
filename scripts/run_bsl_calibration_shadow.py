"""Freeze BSL calibration pairs and settle only publisher timestamped finals."""
import argparse
import hashlib
import json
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


def observations(payload, year, captured, registry):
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
                    captured_at=captured.isoformat(), source_url=item['source_url'])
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


def run(root=ROOT):
    source = turkey.CURRENT + 'fikstur'
    html = turkey.fetch(source, refresh=True)
    captured = pd.Timestamp.now(tz='UTC')
    year = captured.year if captured.month >= 7 else captured.year - 1
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in INPUTS}
    registry = json.loads(INPUTS[-1].read_text(encoding='utf8'))
    raw = turkey.next_data(html, year)
    upcoming, finals = observations(raw, year, captured, registry)
    directory, experiment = shadow.register(root, dict(POLICY,
        capture_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    new, skipped = 0, []
    for fixture in sorted(upcoming, key=lambda row: (row['start_utc'], row['event_id'])):
        start = timestamp(fixture['start_utc'])
        if start > captured + pd.Timedelta(days=7):
            continue
        previous = shadow.forecast_path(directory, fixture)
        if previous.exists():
            saved = shadow.checked(json.loads(previous.read_text(encoding='utf8')))
            if any(saved['fixture'][k] != fixture[k] for k in ('league','home','away','start_utc')):
                skipped.append(dict(event_id=fixture['event_id'],reason='Fixture changed; original retained'))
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
        new += 1
    # The fixture page covers one round. Retain timestamped finals matching a
    # frozen event so a later round change does not undo the comparison.
    for experiment_dir in sorted((Path(root)/'experiments').iterdir()):
        records = [shadow.checked(json.loads(p.read_text(encoding='utf8')))
                   for p in (experiment_dir/'forecasts').glob('*.json')]
        ids = {r['fixture']['provider_event_id'] for r in records}
        for result in finals:
            if result['provider_event_id'] not in ids:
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
        report=shadow.evaluate(experiment_dir,preserved,active=experiment_dir==directory)
        reports.append(dict(experiment_id=experiment_dir.name,**report))
    summary=dict(new_forecasts=new, scheduled_source_rows=len(upcoming),
                 published_timestamped_finals=len(finals), experiments=reports, skipped=skipped)
    write_json(Path(root)/'latest.json',summary)
    return summary


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT)
    args=parser.parse_args()
    print(json.dumps(run(args.output),ensure_ascii=False,indent=2))
