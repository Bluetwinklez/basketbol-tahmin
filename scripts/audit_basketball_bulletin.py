"""Audit one exact competition label in saved Iddaa basketball captures.

This is an offline coverage diagnostic, not an official crosswalk, prediction,
betting tool, or archive importer. It never reads market fields.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path


def utc(value):
    if not isinstance(value, str):
        raise ValueError('Expected an ISO timestamp with timezone')
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError('Timestamp must include a timezone')
    return parsed.astimezone(timezone.utc)


def audit(paths, league, as_of):
    if not isinstance(league, str) or not league.strip():
        raise ValueError('An exact competition label is required')
    cutoff = utc(as_of)
    by_id = defaultdict(list)
    files_read = files_matching = rows_seen = excluded = 0
    # Keep multiple captures, but never count the same file twice.
    for path in sorted({Path(path).resolve() for path in paths}):
        payload = json.loads(path.read_text(encoding='utf8'))
        captured = utc(payload['captured_at_utc'])
        if captured > cutoff:
            continue
        files_read += 1
        matched = False
        seen = set()
        if not isinstance(payload['events'], list):
            raise ValueError(f'{path.name}: invalid event list')
        for row in payload['events']:
            if row.get('league_name') != league:
                continue
            matched = True
            rows_seen += 1
            if utc(row['captured_at_utc']) != captured:
                raise ValueError(f'{path.name}: row capture timestamp differs from snapshot')
            start = utc(row['start_utc'])
            if row['pre_match'] is not (captured < start):
                raise ValueError(f'{path.name}: inconsistent pregame flag')
            competition, event_id, home, away = (row[key] for key in
                ('competition_id', 'event_id', 'home', 'away'))
            if (not all(isinstance(v, str) and v.strip() for v in (competition, event_id, home, away))
                    or home == away):
                raise ValueError(f'{path.name}: malformed provider event identity')
            ident = competition, event_id
            if ident in seen:
                raise ValueError(f'{path.name}: duplicate provider identity')
            seen.add(ident)
            mapped = row['model_league']
            if mapped is not None and (not isinstance(mapped, str) or not mapped.strip()):
                raise ValueError(f'{path.name}: invalid model mapping')
            if not row['pre_match']:
                excluded += 1
                continue
            by_id[ident].append((start, home, away, mapped, captured))
        files_matching += matched
    stable, review = [], []
    for (competition, event_id), observations in sorted(by_id.items()):
        entry = dict(competition_id=competition, event_id=event_id, captures=len(observations))
        tips = sorted({x[0] for x in observations})
        teams = {(x[1], x[2]) for x in observations}
        models = {x[3] for x in observations}
        if len(teams) != 1 or len(tips) != 1 or len(models) != 1:
            reason = ('ordered_teams_changed' if len(teams) != 1 else
                      'start_time_changed' if len(tips) != 1 else 'model_mapping_changed')
            review.append(dict(entry, reason=reason, observed_tips_utc=[v.isoformat() for v in tips]))
        else:
            home, away = next(iter(teams))
            stable.append(dict(entry, home=home, away=away, start_utc=tips[0].isoformat(),
                               model_league=next(iter(models)),
                               first_captured_at_utc=min(x[4] for x in observations).isoformat()))
    return dict(source='iddaa_archived_observations', exact_league_label=league, as_of_utc=cutoff.isoformat(),
                capture_files_read=files_read, matching_capture_files=files_matching,
                observed_rows=rows_seen, not_prematch_rows=excluded, provider_identities=len(by_id),
                stable_unmapped=sum(e['model_league'] is None for e in stable),
                stable_model_mapped=sum(e['model_league'] is not None for e in stable),
                identity_review=review, stable_events=stable)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-dir', type=Path, default=Path('data/observations/odds'))
    parser.add_argument('--league', required=True, help='Exact archived provider league label')
    parser.add_argument('--as-of', required=True, help='Inclusive capture cutoff, ISO timestamp with timezone')
    args = parser.parse_args()
    paths = sorted(args.capture_dir.glob('iddaa_*.json'))
    if not paths:
        parser.error('No saved Iddaa captures found')
    print(json.dumps(audit(paths, args.league, args.as_of), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
