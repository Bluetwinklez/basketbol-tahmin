"""Compare refresh failures without treating unobserved sources as recovered."""
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


MATCH_FIELDS = {'collector', 'source', 'league', 'stage'}
OBSERVED = ('partial', 'succeeded')
# Fewer unexplained overdue games in one league only warn.
OVERDUE_FAIL_COUNT = 5


def load_known_missing(path):
    entries = json.loads(path.read_text(encoding='utf8'))
    if not isinstance(entries, list):
        raise ValueError('known_missing must be a list')
    allowed = MATCH_FIELDS | {'sport', 'reason', 'review_by'}
    for index, entry in enumerate(entries, 1):
        if (not isinstance(entry, dict) or entry.keys() - allowed
                or not {'sport', 'reason', 'review_by'} <= entry.keys()
                or not {'collector', 'source', 'league'} & entry.keys()
                or any(not isinstance(value, str) or not value.strip() for value in entry.values())
                or entry['sport'] not in ('football', 'basketball')):
            raise ValueError(f'Invalid known_missing entry {index}')
        try:
            if date.fromisoformat(entry['review_by']).isoformat() != entry['review_by']:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f'Invalid review_by in known_missing entry {index}') from exc
    return entries


def classify_errors(sport, errors, entries):
    known, unexpected = [], []
    for error in errors:
        matched = any(entry['sport'] == sport and all(error.get(key) == entry[key]
                      for key in MATCH_FIELDS & entry.keys()) for entry in entries)
        (known if matched else unexpected).append(error)
    return dict(known_missing=known, unexpected=unexpected)


def unexplained_overdue(report):
    counts = Counter()
    for row in report.get('overdue', []):
        if not row['known']:
            counts[row['league']] += row['count']
    return counts


def refresh_exit_code(results, entries, today):
    return int(any(report['status'] == 'failed' or report['unexpected']
                   or any(n >= OVERDUE_FAIL_COUNT for n in unexplained_overdue(report).values())
                   for report in results.values())
               or any(date.fromisoformat(entry['review_by']) < today for entry in entries))


def saved_reports(directory):
    for path in sorted(directory.glob('*.json'), reverse=True):
        if re.fullmatch(r'[0-9]{8}T[0-9]{6}Z', path.stem):
            observed_at = datetime.strptime(path.stem, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
            yield observed_at, json.loads(path.read_text(encoding='utf8'))


def auto_disabled(reports, sport, league, now, *, threshold, retry_days, repaired_at=None):
    """Use consecutive observed attempts, newest first. Skips leave the retry clock alone.

    Attempts before repaired_at used a reader that has since been replaced, so they do not count.
    """
    failures, last_failure = 0, None
    for observed_at, report in reports:
        if repaired_at is not None and observed_at < repaired_at:
            break
        source = report.get(sport, {})
        if source.get('status') not in OBSERVED or any(
                skip['league'] == league for skip in source.get('skipped_auto_disabled', [])):
            continue
        if not any(error.get('league') == league for error in source.get('errors', [])):
            break
        if last_failure is None:
            last_failure = observed_at
            if now - last_failure >= timedelta(days=retry_days):
                return None
        failures += 1
    if failures >= threshold:
        return dict(league=league, failure_count=failures, last_failure=last_failure.date().isoformat())
    return None

def transitions(previous, current):
    def failures(report):
        found = {}
        for error in report.get('errors', []):
            identity = tuple(str(error.get(k, '')) for k in
                             ('collector', 'source', 'league', 'season', 'stage', 'repository'))
            if identity in found:
                raise ValueError('Duplicate refresh failure identity')
            found[identity] = error
        return found
    result = {}
    for sport in sorted(set(previous) | set(current)):
        old, new = previous.get(sport, {}), current.get(sport, {})
        before, after = failures(old), failures(new)
        observed = new.get('status') in OBSERVED
        comparable = old.get('status') in OBSERVED
        skipped = {item['league'] for item in new.get('skipped_auto_disabled', [])}
        gone = sorted(before.keys()-after.keys())
        result[sport] = dict(
            status=new.get('status', 'not_observed'),
            new_failures=[after[k] for k in sorted(after.keys()-before.keys())] if comparable else [],
            continuing_failures=[after[k] for k in sorted(after.keys() & before.keys())],
            no_longer_reported=[before[k] for k in gone if observed and before[k].get('league') not in skipped],
            unresolved_unobserved=[before[k] for k in gone if not observed or before[k].get('league') in skipped],
            baseline_failures=list(after.values()) if not comparable else [],
            comparison_available=observed and comparable)
    return dict(sports=result, note='Failure transitions only, not proof of complete data, source freshness or official result verification. A missing sport or failed whole-sport refresh cannot clear previous failures.')


def summarize_refresh_health(directory, today=None, *, warn_within_days=7):
    """Build a read-only summary from the latest refresh report and known_missing registry."""
    directory = Path(directory)
    if not directory.is_dir():
        return None
    today = today or datetime.now(timezone.utc).date()
    known_path = directory / 'known_missing.json'
    entries = load_known_missing(known_path) if known_path.is_file() else []
    latest = next(saved_reports(directory), None)
    if latest is None and not entries:
        return None
    observed_at, report = latest if latest is not None else (None, {})
    sports = {}
    for sport, payload in report.items():
        if not isinstance(payload, dict):
            continue
        errors = payload.get('errors', [])
        known = payload.get('known_missing', [])
        unexpected = payload.get('unexpected', [])
        skipped = payload.get('skipped_auto_disabled', [])
        sports[sport] = dict(
            status=payload.get('status', 'unknown'),
            error_count=len(errors),
            known_missing_count=len(known),
            unexpected_count=len(unexpected),
            unexpected=unexpected,
            skipped_auto_disabled=skipped,
            error=payload.get('error'),
        )
    expired = [entry for entry in entries if date.fromisoformat(entry['review_by']) < today]
    expiring_soon = [
        entry for entry in entries
        if today <= date.fromisoformat(entry['review_by']) <= today + timedelta(days=warn_within_days)
    ]
    review_dates = sorted(entry['review_by'] for entry in entries)
    earliest = review_dates[0] if review_dates else None
    days_until = (date.fromisoformat(earliest) - today).days if earliest else None
    code = (refresh_exit_code(report, entries, today)
            if report and all(isinstance(v, dict) and 'status' in v and 'unexpected' in v for v in report.values())
            else int(bool(expired)))
    return dict(
        spec='refresh-health-summary-v1',
        observed_at_utc=observed_at.isoformat() if observed_at is not None else None,
        exit_code=code,
        sports=sports,
        known_missing=dict(
            total=len(entries),
            expired_count=len(expired),
            expired=expired,
            expiring_soon_count=len(expiring_soon),
            expiring_soon=expiring_soon,
            earliest_review_by=earliest,
            days_until_earliest_review=days_until,
        ),
        note='Operational collector status from saved refresh logs; does not certify data completeness or model accuracy.',
    )
