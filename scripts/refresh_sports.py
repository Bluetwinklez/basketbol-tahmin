"""Scheduled independent source refresh; preserve ledgers and surface failures."""
import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

from bbtahmin.daily import LEAGUES, overdue_summary, run as basketball_run
from bbtahmin.football.data import collect, write_json, source_refresh_session
from bbtahmin.football.daily import run as football_run
from bbtahmin.football.calendar import collect as calendar_collect
from bbtahmin.refresh_health import (auto_disabled, classify_errors, load_known_missing,
                                    refresh_exit_code, saved_reports, unexplained_overdue)


# The PBA reader was replaced in pull request 258. Earlier failures say nothing about the new one.
PBA_REPAIRED_AT=pd.Timestamp('2026-12-22T20:14:00Z')


def report_overdue(results):
    """Show overdue forecasts in the job summary and warn about unexplained ones."""
    rows = [row for report in results.values() for row in report.get('overdue', [])]
    path = os.environ.get('GITHUB_STEP_SUMMARY')
    if rows and path:
        lines = ['### Overdue forecasts', '', '| League | Reason | Known | Games |', '|---|---|---|---|']
        lines += [f"| {r['league']} | {r['reason']} | {'yes' if r['known'] else 'no'} | {r['count']} |" for r in rows]
        with open(path, 'a', encoding='utf8') as stream:
            stream.write('\n'.join(lines) + '\n')
    for report in results.values():
        for league, count in sorted(unexplained_overdue(report).items()):
            print(f'::warning::{league}: {count} overdue forecasts without a known reason')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--sport',choices=['football','basketball','all'],default='all')
    parser.add_argument('--backfill',action='store_true',help='Refresh historical seasons as well as the active season')
    args=parser.parse_args()
    with source_refresh_session():
        return refresh(args)


def refresh(args):
    directory=Path('data/refresh')
    entries=load_known_missing(directory/'known_missing.json')
    results={}
    for sport in ('football','basketball'):
        if args.sport not in (sport,'all'): continue
        skipped=[]
        overdue=[]
        try:
            if sport=='football':
                from refresh_screenshot_leagues import run as screenshot_refresh
                errors=[]
                def attempt(name, action):
                    try:
                        result=action()
                        errors.extend(dict(e, source=e.get('source', name), collector=name)
                                      for e in result.get('errors',[]))
                        return result
                    except Exception as exc:
                        errors.append(dict(source=name,error=f'{type(exc).__name__}: {exc}',retained_previous=True))
                        return None
                attempt('screenshots',lambda: screenshot_refresh(args.backfill))
                attempt('football',lambda: collect(current_only=not args.backfill))
                for code in ('BR2','BR1','AR1','CO1','US1','JP1','CN1'):
                    attempt(code,lambda code=code: calendar_collect(current_only=not args.backfill,code=code))
                # A source outage must not prevent settlement of existing forecasts.
                attempt('football_ledger',lambda: football_run(output='data/football_ledger'))

            else:
                skip=auto_disabled(saved_reports(directory),sport,'PBA_GOV',pd.Timestamp.now(tz='UTC'),
                                   threshold=3,retry_days=7,repaired_at=PBA_REPAIRED_AT)
                if skip:
                    skipped.append(skip)
                backfill_errors=[]
                if args.backfill:
                    from bbtahmin.veri import turkey,ukraine,argentina
                    for name,collector,first in [('TR_BSL',turkey.collect,2010),('UKR',ukraine.collect,2016),('ARG_LNB',argentina.collect,2022)]:
                        try:
                            collector(first=first)
                            if name=='UKR':
                                path=Path('docs/kanit/competitions/UKR_collection.json')
                                report=json.loads(path.read_text(encoding='utf8'))
                                backfill_errors.extend(dict(e,league=name,stage='historical_backfill')
                                                       for e in report.get('errors',[]))
                        except Exception as exc:
                            backfill_errors.append(dict(league=name,error=str(exc),stage='historical_backfill'))
                report=basketball_run(leagues=list(LEAGUES),output='data/basketball_ledger',update=True,hours=168,
                                      skip_sources={item['league'] for item in skipped})
                overdue=overdue_summary(report.get('overdue',[]))
                errors=backfill_errors+[dict(league=c,**s) for c,s in report['sources'].items() if s['status']=='failed']
                errors+=[dict(league=w['league'],error=w['reason'],stage='model_history') for w in report.get('warnings',[])]
            results[sport]=dict(status='partial' if errors else 'succeeded',errors=errors)
        except Exception as exc:
            results[sport]=dict(status='failed',error=f'{type(exc).__name__}: {exc}')
        results[sport].update(classify_errors(sport,results[sport].get('errors',[]),entries))
        if overdue:
            results[sport]['overdue']=overdue
        if skipped:
            results[sport]['skipped_auto_disabled']=skipped
    finished=pd.Timestamp.now(tz='UTC')
    write_json(directory/(finished.strftime('%Y%m%dT%H%M%SZ')+'.json'),results)
    print(json.dumps(results,indent=2));report_overdue(results);return refresh_exit_code(results,entries,finished.date())


if __name__=='__main__': sys.exit(main())

