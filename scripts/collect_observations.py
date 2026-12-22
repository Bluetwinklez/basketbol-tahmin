"""Collect actual information-time observations for future validation, not synthetic backfill."""
import json,sys
from pathlib import Path
import pandas as pd
from bbtahmin.player_context import archive_injuries
from bbtahmin.live_feed import capture
from bbtahmin.veri.iddaa import FOOTBALL_LATEST,collect as collect_odds,coverage_problem


def odds(path,sport):
    """Archive a bulletin snapshot; a snapshot without prices is kept but reported as degraded."""
    value=collect_odds(path,sport=sport);problem=coverage_problem(value,sport)
    summary=dict(captured_at_utc=value['captured_at_utc'],events=len(value['events']),rejected=len(value['rejected']))
    return dict(status='degraded',reason=problem,result=summary) if problem else dict(status='captured',result=summary)


def injuries():
    return dict(status='captured',result=archive_injuries(hours=1))


def scoreboard():
    value=capture()
    return dict(status='captured',result=dict(live_games=len(value['live_games']),listed=value['total_listed']))


def main():
    captured=pd.Timestamp.now(tz='UTC');report=dict(started_at_utc=captured.isoformat(),providers={})
    for name,operation in [('nba_injuries',injuries),('espn_scoreboard',scoreboard),
                           ('iddaa_observed_odds',lambda:odds(Path('data/observations/odds/latest.json'),'basketball')),
                           ('iddaa_football_odds',lambda:odds(FOOTBALL_LATEST,'football'))]:
        try:report['providers'][name]=operation()
        except Exception as e:report['providers'][name]=dict(status='failed',error=type(e).__name__+': '+str(e))
    root=Path('data/observations/runs');root.mkdir(parents=True,exist_ok=True)
    path=root/(captured.strftime('%Y%m%dT%H%M%S')+'.json')
    with path.open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
    # GitHub annotations. Upstream error text stays in the JSON above, never in a command line.
    for name,value in report['providers'].items():
        if value['status']=='degraded':print(f"::warning title=Degraded observation::{name}: {value['reason']}; the snapshot was archived")
        elif value['status']=='failed':print(f'::warning title=Failed observation::{name}: see the collection log')
    if all(v['status']=='failed' for v in report['providers'].values()):sys.exit(1)

if __name__=='__main__':main()
