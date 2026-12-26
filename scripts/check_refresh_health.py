"""Read-only CLI for inspecting local source refresh health and known_missing review dates."""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from bbtahmin.refresh_health import summarize_refresh_health


def format_text(summary):
    lines = [
        f"Refresh health ({summary.get('observed_at_utc') or 'no timestamped report'})",
        f"Overall exit code: {summary.get('exit_code')}",
    ]
    for sport, info in sorted(summary.get('sports', {}).items()):
        lines.append(
            f"  - {sport}: status={info.get('status')} "
            f"unexpected={info.get('unexpected_count', 0)} "
            f"known_missing={info.get('known_missing_count', 0)} "
            f"auto_disabled={info.get('auto_disabled_count', 0)}"
        )
    km = summary.get('known_missing', {})
    lines.append(
        f"Known missing: total={km.get('total', 0)} "
        f"expired={km.get('expired_count', 0)} "
        f"expiring_soon={km.get('expiring_soon_count', 0)} "
        f"(earliest review_by={km.get('earliest_review_by') or 'n/a'}, "
        f"days_left={km.get('days_until_earliest_review')})"
    )
    if km.get('expired'):
        lines.append('  Expired entries:')
        for entry in km['expired']:
            target = entry.get('league') or entry.get('source') or entry.get('collector') or 'unknown'
            lines.append(f"    * {entry.get('sport')}:{target} review_by={entry.get('review_by')}")
    if km.get('expiring_soon'):
        lines.append('  Expiring soon:')
        for entry in km['expiring_soon']:
            target = entry.get('league') or entry.get('source') or entry.get('collector') or 'unknown'
            lines.append(f"    * {entry.get('sport')}:{target} review_by={entry.get('review_by')}")
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Inspect local source refresh health (zero network).')
    parser.add_argument('--directory', default='data/refresh', help='Refresh report directory (default: data/refresh)')
    parser.add_argument('--warn-days', type=int, default=7, help='Days ahead to flag expiring review_by entries')
    parser.add_argument('--json', action='store_true', dest='as_json', help='Emit JSON summary')
    parser.add_argument('--fail-on-expiring', action='store_true',
                        help='Return exit code 2 when any known_missing entry expires within --warn-days')
    parser.add_argument('--today', type=date.fromisoformat, default=None,
                        help='Evaluate review_by dates as of this ISO date (default: today)')
    args = parser.parse_args(argv)

    summary = summarize_refresh_health(Path(args.directory), today=args.today, warn_within_days=args.warn_days)
    if summary is None:
        print(f'No refresh health data found in {args.directory}', file=sys.stderr)
        return 1
    if args.as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(format_text(summary))
    code = int(summary.get('exit_code', 0))
    if code != 0:
        return code
    if args.fail_on_expiring and summary.get('known_missing', {}).get('expiring_soon_count', 0) > 0:
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
