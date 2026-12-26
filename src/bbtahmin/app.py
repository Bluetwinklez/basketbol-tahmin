"""Local browser application for the existing daily research workflow.

Loopback only, no extra web framework, one background model job at a time.
The browser cannot choose filesystem paths or execute arbitrary commands.
"""
import copy
import csv
import io
import json
import math
import secrets
import threading
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .check_delta import CheckReader
from .daily import LEAGUES, markdown, run


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def options(payload):
    if not isinstance(payload, dict) or set(payload) - {'leagues', 'hours', 'threshold', 'refresh'}:
        raise ValueError('Unknown run options')
    leagues = payload.get('leagues', list(LEAGUES))
    hours, threshold, refresh = payload.get('hours', 48), payload.get('threshold', .65), payload.get('refresh', False)
    if (not isinstance(leagues, list) or not 1 <= len(leagues) <= len(LEAGUES) or
            any(not isinstance(c, str) or c not in LEAGUES for c in leagues)):
        raise ValueError('Choose at least one supported league')
    if type(hours) is not int or not 1 <= hours <= 168:
        raise ValueError('Fixture horizon must be 1..168 hours')
    if (type(threshold) not in (int, float) or not math.isfinite(threshold) or not .5 <= threshold <= 1):
        raise ValueError('Probability filter must be between 50% and 100%')
    if type(refresh) is not bool:
        raise ValueError('Refresh must be true or false')
    return dict(leagues=list(dict.fromkeys(leagues)), hours=hours, threshold=threshold, update=refresh)


def load_report(directory):
    """Use the local ledger; label the checked-in verification run as a sample."""
    reader = CheckReader()
    for folder, sample in ((Path(directory), False), (Path('docs/kanit/daily_runtime'), True)):
        for path in sorted(folder.glob('check_*.json'), reverse=True):
            try:
                report = reader.read(path)
                if report.get('spec') == 'daily-research-v1':
                    return report, sample
            except (OSError, ValueError, AttributeError, KeyError, TypeError, IndexError):
                continue
    return None, False


def result_rows(report):
    """Attach the frozen forecast to settlements; never synthesize a prediction."""
    rows = []
    for check in (report or {}).get('settlements', []):
        # Ledgers written on Windows store backslash separators; resolve them on every OS.
        record = Path(str(check['record']).replace('\\', '/'))
        predictions = {}
        try:
            from .prospective import verify
            payload = verify(json.loads(record.read_text('utf8')))
            predictions = {item['fixture']['event_id']: item for item in payload['forecasts']}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        for game in check['games']:
            item = predictions.get(game['event_id'], {})
            rows.append(dict(game=game, fixture=item.get('fixture'), prediction=item.get('prediction')))
    return rows


def export_csv(report, rows):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(['league', 'event_id', 'home', 'away', 'status', 'forecast_home', 'forecast_away',
                     'actual_home', 'actual_away', 'winner_correct', 'home_absolute_error', 'away_absolute_error',
                     'total_absolute_error', 'margin_absolute_error', 'total_in_80', 'margin_in_80'])
    for row in rows:
        g, f, p = row['game'], row['fixture'] or {}, row['prediction'] or {}
        # Prevent spreadsheet formula execution from provider-owned names/IDs.
        def cell(value):
            if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                return "'" + value
            return value
        writer.writerow([cell(f.get('league')), cell(g['event_id']), cell(f.get('home_name', g['home'])),
                         cell(f.get('away_name', g['away'])), g['status'], p.get('ev_skor'), p.get('dep_skor'),
                         *[g.get(k) for k in ('actual_home', 'actual_away', 'winner_correct', 'home_absolute_error',
                            'away_absolute_error', 'total_absolute_error', 'margin_absolute_error', 'total_in_80', 'margin_in_80')]])
    return stream.getvalue().encode('utf-8-sig')


def _latest_season_codes(parquet_path):
    if not parquet_path.is_file():
        return None
    import pandas as pd
    frame = pd.read_parquet(parquet_path)
    if frame.empty or 'ev' not in frame.columns or 'dep' not in frame.columns:
        return None
    if 'sezon' in frame.columns and frame['sezon'].notna().any():
        seasons = sorted(frame['sezon'].dropna().astype(str).unique())
        recent = frame[frame['sezon'].astype(str).isin(seasons[-2:])]
        if not recent.empty:
            frame = recent
    return set(frame['ev'].dropna().astype(str)) | set(frame['dep'].dropna().astype(str))


def list_teams(sport, league):
    """Return local archive teams for a supported sport and league (zero network)."""
    if sport not in ('basketball', 'football'):
        raise ValueError('Sport must be basketball or football')
    if not isinstance(league, str) or not league.strip():
        raise ValueError('Choose a supported league')
    if sport == 'football':
        from .football.data import LEAGUES as FOOTBALL_LEAGUES, load
        if league not in FOOTBALL_LEAGUES:
            raise ValueError(f'Unsupported football league: {league}')
        frame = load()
        sub = frame[frame['league'] == league]
        if 'season' in sub.columns and sub['season'].notna().any():
            seasons = sorted(sub['season'].dropna().astype(str).unique())
            recent = sub[sub['season'].astype(str).isin(seasons[-2:])]
            if len(recent) >= 2:
                sub = recent
        names = {}
        for _, row in sub.iterrows():
            for key_col, name_col in (('home', 'home_name'), ('away', 'away_name')):
                code = str(row.get(key_col, '')).strip()
                label = str(row.get(name_col, '') or code).strip()
                if code:
                    names[code] = label
        teams = [dict(code=code, name=name) for code, name in sorted(names.items(), key=lambda kv: kv[1].casefold())]
        return dict(sport='football', league=league, league_name=FOOTBALL_LEAGUES[league], teams=teams)

    if league not in LEAGUES:
        raise ValueError(f'Unsupported basketball league: {league}')
    from .tahmin import LIG_ADI, aktif_kodlar
    from .takim_ad import euro_adlari
    from .veri.teams import ALIASES

    teams_map = {}
    if league in ('E', 'NBA'):
        import pandas as pd
        from .runtime_history import load as load_history
        history = load_history()
        now = pd.Timestamp.now(tz='UTC')
        codes = aktif_kodlar(history, league, now, gun=450)
        if not codes:
            sub = history[history['lig'] == league]
            if not sub.empty:
                latest_season = sorted(sub['sezon'].dropna().astype(str).unique())[-1]
                sub = sub[sub['sezon'].astype(str) == latest_season]
                codes = set(sub['ev'].dropna().astype(str)) | set(sub['dep'].dropna().astype(str))
        euro = euro_adlari() if league == 'E' else {}
        for code in sorted(codes):
            if league == 'NBA':
                aliases = ALIASES.get(code, [])
                label = max(aliases, key=len) if aliases else code
            else:
                candidates = euro.get((league, code), set())
                label = max(candidates, key=len) if candidates else code
            teams_map[code] = label
    else:
        for base in (Path('data/asia'), Path('data/competitions')):
            json_path = base / f'{league}_teams.json'
            if json_path.is_file():
                raw = json.loads(json_path.read_text('utf8'))
                active = _latest_season_codes(base / f'{league}.parquet')
                for code, info in raw.items():
                    if active and code not in active:
                        continue
                    label = info.get('name', code) if isinstance(info, dict) else str(info)
                    teams_map[str(code)] = str(label)
                if not teams_map:
                    for code, info in raw.items():
                        label = info.get('name', code) if isinstance(info, dict) else str(info)
                        teams_map[str(code)] = str(label)
                break
    teams = [dict(code=code, name=name) for code, name in sorted(teams_map.items(), key=lambda kv: kv[1].casefold())]
    return dict(sport='basketball', league=league, league_name=LIG_ADI.get(league, league), teams=teams)


def _parse_odds(value, field_name):
    if type(value) not in (int, float) or not math.isfinite(value) or not 1.0 < float(value) <= 1000.0:
        raise ValueError(f'{field_name} must be a decimal odd between 1.01 and 1000')
    return float(value)


def simulate_matchup(payload):
    """Run a read-only, zero-network matchup simulation without touching any ledger."""
    if not isinstance(payload, dict):
        raise ValueError('Simulation payload must be a JSON object')
    sport = payload.get('sport')
    if sport not in ('basketball', 'football'):
        raise ValueError('Sport must be basketball or football')
    allowed = ({'sport', 'league', 'home', 'away', 'date', 'home_odds', 'away_odds'}
               if sport == 'basketball' else {'sport', 'league', 'home', 'away', 'date', 'model_variant'})
    if set(payload) - allowed:
        raise ValueError('Unknown simulation options')
    league = payload.get('league')
    home = payload.get('home')
    away = payload.get('away')
    if not isinstance(home, str) or not home.strip() or not isinstance(away, str) or not away.strip():
        raise ValueError('Choose both home and away teams')
    home, away = home.strip(), away.strip()
    if home.casefold() == away.casefold():
        raise ValueError('Home and away teams must be different')

    now_utc = datetime.now(timezone.utc)
    today_midnight = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)

    if sport == 'basketball':
        if league not in LEAGUES:
            raise ValueError(f'Unsupported basketball league: {league}')
        raw_date = payload.get('date')
        if raw_date in (None, ''):
            kickoff = now_utc + timedelta(hours=1)
        elif isinstance(raw_date, str):
            try:
                parsed = datetime.fromisoformat(raw_date.replace('Z', '+00:00'))
            except ValueError as exc:
                raise ValueError('Invalid ISO date/time') from exc
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            else:
                parsed = parsed.astimezone(timezone.utc)
            if parsed < today_midnight:
                raise ValueError('Simulation date must be today or in the future (UTC)')
            kickoff = parsed
        else:
            raise ValueError('Invalid ISO date/time')

        home_odds_raw = payload.get('home_odds')
        away_odds_raw = payload.get('away_odds')
        market_comparison = None
        if home_odds_raw not in (None, '') or away_odds_raw not in (None, ''):
            if home_odds_raw in (None, '') or away_odds_raw in (None, ''):
                raise ValueError('Provide both home_odds and away_odds to compare against market odds')
            home_odds = _parse_odds(home_odds_raw, 'home_odds')
            away_odds = _parse_odds(away_odds_raw, 'away_odds')
            inv_home, inv_away = 1.0 / home_odds, 1.0 / away_odds
            denom = inv_home + inv_away
            no_vig_home, no_vig_away = inv_home / denom, inv_away / denom
            market_comparison = dict(home_odds=home_odds, away_odds=away_odds,
                                     overround=denom - 1.0, no_vig_home=no_vig_home, no_vig_away=no_vig_away)

        from .tahmin import LIG_ADI, tahmin_et
        from .market_estimates import total_estimates
        kickoff_iso = kickoff.isoformat()
        prediction = tahmin_et(league, [(home, away)], kickoff_iso)[0]
        if market_comparison is not None:
            p_home = float(prediction['ev_kazanir'])
            market_comparison['home_edge'] = p_home - market_comparison['no_vig_home']
            market_comparison['away_edge'] = (1.0 - p_home) - market_comparison['no_vig_away']
        return dict(
            spec='matchup-simulation-v1',
            sport='basketball',
            league=league,
            league_name=LIG_ADI.get(league, league),
            home=home,
            away=away,
            kickoff_utc=kickoff_iso,
            read_only=True,
            prediction=prediction,
            total_estimates=total_estimates(prediction),
            market_comparison=market_comparison,
            note='Read-only on-demand simulation from local archive. Not recorded in prospective ledger.',
        )

    from .football.data import LEAGUES as FOOTBALL_LEAGUES, key as team_key, load
    from .football.challenger import DEFAULT_VARIANT, VARIANTS, fit
    if league not in FOOTBALL_LEAGUES:
        raise ValueError(f'Unsupported football league: {league}')
    if team_key(home) == team_key(away):
        raise ValueError('Home and away teams must be different')
    variant = payload.get('model_variant', DEFAULT_VARIANT)
    if variant not in VARIANTS:
        raise ValueError(f'Model variant must be one of: {", ".join(VARIANTS)}')
    raw_date = payload.get('date')
    if raw_date in (None, ''):
        date_str = now_utc.date().isoformat()
    elif isinstance(raw_date, str):
        try:
            parsed_date = datetime.strptime(raw_date[:10], '%Y-%m-%d').date()
        except ValueError as exc:
            raise ValueError('Date must be YYYY-MM-DD') from exc
        if parsed_date < now_utc.date():
            raise ValueError('Simulation date must be today or in the future (UTC)')
        date_str = parsed_date.isoformat()
    else:
        raise ValueError('Date must be YYYY-MM-DD')

    model = fit(load(), league, date_str, variant)
    prediction = model.predict(home, away)
    probs = prediction['probabilities']
    double_chance = {
        '1X': float(probs['home'] + probs['draw']),
        'X2': float(probs['draw'] + probs['away']),
        '12': float(probs['home'] + probs['away']),
    }
    return dict(
        spec='matchup-simulation-v1',
        sport='football',
        league=league,
        league_name=FOOTBALL_LEAGUES[league],
        home=home,
        away=away,
        date=date_str,
        model_variant=variant,
        read_only=True,
        prediction=prediction,
        double_chance=double_chance,
        note='Read-only on-demand regulation-time simulation from local archive. Not recorded in prospective ledger.',
    )


class AppState:
    def __init__(self, directory='rapor/daily', runner=run):
        self.directory, self.runner = str(directory), runner
        self.football_directory = str(Path(directory).parent/'football')
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='basketball-research')
        self.report, self.sample = load_report(directory)
        self.job = dict(status='idle', message='Ready', started_at=None, finished_at=None)

    def snapshot(self):
        with self.lock:
            report, sample, job = copy.deepcopy(self.report), self.sample, dict(self.job)
        if report:
            from .market_estimates import total_estimates
            for entry in report.get('upcoming', []):
                entry['total_estimates'] = total_estimates(entry['prediction'])
        age = None
        if report:
            try:
                age = max(0., (datetime.now(timezone.utc) - datetime.fromisoformat(report['checked_at_utc'])).total_seconds()/60)
            except (ValueError, TypeError):
                pass
        return dict(report=report, results=result_rows(report), sample=sample, report_age_minutes=age,
                    now_utc=utc_now(), job=job, leagues=list(LEAGUES))

    def submit(self, payload):
        config = options(payload)
        with self.lock:
            if self.job['status'] == 'running':
                raise RuntimeError('A run is already in progress')
            self.job = dict(status='running', message='Refreshing sources and checking fixtures' if config['update']
                            else 'Loading local fixtures and checking forecasts', started_at=utc_now(), finished_at=None)
        self.pool.submit(self._work, config)

    def _work(self, config):
        try:
            report = self.runner(output=self.directory, **config)
            partial = bool(report['skipped'] or any(s['status'] == 'failed' for s in report['sources'].values()))
            with self.lock:
                self.report, self.sample = report, False
                self.job.update(status='partial' if partial else 'succeeded',
                                message='Completed with unresolved inputs' if partial else 'Forecast and result check complete',
                                finished_at=utc_now())
        except Exception as exc:
            with self.lock:
                self.job.update(status='failed', message=f'{type(exc).__name__}: {exc}', finished_at=utc_now())

    def submit_football(self, payload):
        if not isinstance(payload, dict) or set(payload)-{'refresh','days'}:
            raise ValueError('Unknown football options')
        refresh,days=payload.get('refresh',False),payload.get('days',7)
        if type(refresh) is not bool or type(days) is not int or not 1<=days<=14:
            raise ValueError('Choose refresh true/false and 1..14 days')
        with self.lock:
            if self.job['status']=='running': raise RuntimeError('A run is already in progress')
            self.job=dict(status='running',message='Processing football sources',started_at=utc_now(),finished_at=None)
        self.pool.submit(self._football_work,refresh,days)

    def _football_work(self, refresh, days):
        try:
            from .football.data import collect
            from .football.daily import run as football_run
            if refresh:
                collect(current_only=True)
                from .football.fixture_confirmation import refresh as confirm_fixtures
                confirm_fixtures()
            report=football_run(days,self.football_directory)
            with self.lock:
                self.job.update(status='partial' if report['source_errors'] or report['skipped'] else 'succeeded',
                                message='Football report saved',finished_at=utc_now())
        except Exception as exc:
            with self.lock:
                self.job.update(status='failed',message=f'{type(exc).__name__}: {exc}',finished_at=utc_now())

    def football_snapshot(self):
        report=None
        path=Path(self.football_directory)/'latest.json'
        sample=False
        if not path.exists():
            path=Path('data/football_ledger/latest.json');sample=True
        error=None
        if path.exists():
            try:
                report=json.loads(path.read_text('utf8'))
                if not isinstance(report,dict): raise ValueError('report is not an object')
            except (OSError,ValueError):
                report=None;error='The saved football report could not be read.'
        with self.lock: job=dict(self.job)
        from .football.data import LEAGUES as FOOTBALL_LEAGUES
        return dict(report=report,job=job,sample=sample,leagues=FOOTBALL_LEAGUES,error=error)

    def close(self):
        self.pool.shutdown(wait=True)


class AppServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=8765, directory='rapor/daily', state=None):
        self.state = state or AppState(directory)
        super().__init__(('127.0.0.1', port), Handler)

    def server_close(self):
        super().server_close()
        self.state.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        port = self.server.server_port
        hosts = (f'127.0.0.1:{port}', f'localhost:{port}')
        return self.headers.get('Host') in hosts

    def send(self, data, content_type='application/json; charset=utf-8', status=200, filename=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if filename:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.allowed():
            return self.send(dict(error='Invalid local host'), status=403)
        request = urlsplit(self.path)
        path = request.path
        assets = {'/football': ('football.html', 'text/html; charset=utf-8'),
                  '/football.js': ('football.js', 'text/javascript; charset=utf-8'),
                  '/performance': ('performance.html', 'text/html; charset=utf-8'),
                  '/performance.js': ('performance.js', 'text/javascript; charset=utf-8'),
                  '/simulate': ('simulate.html', 'text/html; charset=utf-8'),
                  '/simulate.js': ('simulate.js', 'text/javascript; charset=utf-8'),
                  '/': ('index.html', 'text/html; charset=utf-8'),
                  '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                  '/app.css': ('app.css', 'text/css; charset=utf-8')}
        if path in assets:
            name, kind = assets[path]
            raw = files('bbtahmin').joinpath('ui', name).read_text('utf8')
            if name in ('index.html', 'football.html', 'simulate.html'):
                raw = raw.replace('__CSRF_TOKEN__', self.server.state.token)
            return self.send(raw.encode('utf8'), kind)
        if path == '/api/teams':
            params = parse_qs(request.query)
            sport = (params.get('sport') or [''])[0]
            league = (params.get('league') or [''])[0]
            try:
                return self.send(list_teams(sport, league))
            except ValueError as exc:
                return self.send(dict(error=str(exc)), status=400)
        if path == '/api/health':
            from .football.data import LEAGUES as FOOTBALL_LEAGUES
            return self.send(dict(
                status='ok',
                now_utc=utc_now(),
                scorecard_available=Path('docs/kanit/live_scorecard/scorecard.json').is_file(),
                experiments_available=Path('docs/kanit/experiment_status/status.json').is_file(),
                refresh_health_available=Path('data/refresh').is_dir(),
                basketball_leagues_count=len(LEAGUES),
                football_leagues_count=len(FOOTBALL_LEAGUES),
            ))
        if path == '/api/performance':
            scorecard_path = Path('docs/kanit/live_scorecard/scorecard.json')
            try:
                scorecard = json.loads(scorecard_path.read_text('utf8'))
                if isinstance(scorecard, dict) and scorecard.get('spec') == 'live-scorecard-v1':
                    return self.send(scorecard)
            except (OSError, ValueError):
                pass
            return self.send(dict(error='No live scorecard available'), status=404)
        if path in ('/api/performance/export.json', '/api/performance/export.md'):
            scorecard_path = Path('docs/kanit/live_scorecard/scorecard.json')
            if path.endswith('.json'):
                try:
                    scorecard = json.loads(scorecard_path.read_text('utf8'))
                    if isinstance(scorecard, dict) and scorecard.get('spec') == 'live-scorecard-v1':
                        return self.send(scorecard, filename='live-scorecard.json')
                except (OSError, ValueError):
                    pass
                return self.send(dict(error='No live scorecard available'), status=404)
            md_path = Path('docs/kanit/live_scorecard/scorecard.md')
            try:
                if md_path.is_file():
                    return self.send(md_path.read_bytes(), 'text/markdown; charset=utf-8', filename='live-scorecard.md')
            except OSError:
                pass
            return self.send(dict(error='No live scorecard markdown available'), status=404)
        if path == '/api/experiments':
            status_path = Path('docs/kanit/experiment_status/status.json')
            try:
                status_doc = json.loads(status_path.read_text('utf8'))
                if isinstance(status_doc, dict) and status_doc.get('spec') == 'paired-forward-status-v1':
                    return self.send(status_doc)
            except (OSError, ValueError):
                pass
            return self.send(dict(error='No paired experiment status available'), status=404)
        if path == '/api/refresh-health':
            from .refresh_health import summarize_refresh_health
            try:
                summary = summarize_refresh_health(Path('data/refresh'))
                if summary is not None:
                    return self.send(summary)
            except (OSError, ValueError):
                pass
            return self.send(dict(error='No source refresh health report available'), status=404)
        match_routes = {
            '/api/performance/matches': ('list', None),
            '/api/performance/match': ('detail', None),
            '/api/performance/match/predictions.jsonl': ('predictions', 'verified-pair.jsonl'),
            '/api/performance/match/final.jsonl': ('final', 'verified-final.jsonl'),
        }
        if path in match_routes:
            from .match_detail import api, EvidenceError, NATIVE_ERRORS
            mode, filename = match_routes[path]
            try:
                response = api(Path.cwd(), request.query, mode)
            except EvidenceError as error:
                return self.send(dict(code=error.code, error=str(error)), status=error.status)
            except NATIVE_ERRORS:
                return self.send(dict(code='record_corrupt',
                                      error='The saved record could not be verified.'), status=409)
            if filename:
                return self.send(response, 'application/x-ndjson; charset=utf-8', filename=filename)
            return self.send(response)
        if path == '/api/football/coverage':
            from .football.data import load
            from .football.coverage import league_coverage
            return self.send(league_coverage(load()))
        if path == '/api/football':
            return self.send(self.server.state.football_snapshot())
        if path in ('/api/football/export.json','/api/football/export.csv','/api/football/export.md'):
            football = self.server.state.football_snapshot()
            report = football['report']
            if not report:
                return self.send(dict(error='No football report available'), status=404)
            from .football.exports import export_csv as football_csv, markdown as football_markdown
            if path.endswith('.csv'):
                return self.send(football_csv(report), 'text/csv; charset=utf-8', filename='football-results.csv')
            if path.endswith('.md'):
                return self.send(football_markdown(report), 'text/markdown; charset=utf-8', filename='football-report.md')
            return self.send(football, filename='football-report.json')
        snapshot = self.server.state.snapshot()
        if path == '/api/state':
            return self.send(snapshot)
        report = snapshot['report']
        if path in ('/api/export.json', '/api/export.csv', '/api/export.md'):
            if not report:
                return self.send(dict(error='No report available'), status=404)
            if path.endswith('.csv'):
                return self.send(export_csv(report, snapshot['results']), 'text/csv; charset=utf-8', filename='basketball-results.csv')
            if path.endswith('.md'):
                return self.send(markdown(report).encode('utf8'), 'text/markdown; charset=utf-8', filename='basketball-report.md')
            return self.send(snapshot, filename='basketball-report.json')
        return self.send(dict(error='Not found'), status=404)

    def do_POST(self):
        port = self.server.server_port
        origin = self.headers.get('Origin')
        # Consume a bounded request before an early rejection. Closing a socket
        # with unread POST bytes can reset the connection on Windows, hiding
        # the intended 403 response from the client. Never drain unbounded data.
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            size = 0
        payload_bytes = b''
        if 0 < size <= 8192:
            self.connection.settimeout(3)
            try:
                payload_bytes = self.rfile.read(size)
            except OSError:
                return self.send(dict(error='Incomplete request body'), status=400)
        if (not self.allowed() or origin not in (None, f'http://127.0.0.1:{port}', f'http://localhost:{port}') or
                not secrets.compare_digest(self.headers.get('X-App-Token', ''), self.server.state.token)):
            return self.send(dict(error='Invalid local request'), status=403)
        path=urlsplit(self.path).path
        if path not in ('/api/run', '/api/football/run', '/api/simulate'):
            return self.send(dict(error='Not found'), status=404)
        try:
            if not 0 < size <= 8192 or self.headers.get_content_type() != 'application/json':
                raise ValueError('A JSON request of at most 8 KB is required')
            payload = json.loads(payload_bytes)
            if path == '/api/simulate':
                return self.send(simulate_matchup(payload), status=200)
            if path == '/api/football/run': self.server.state.submit_football(payload)
            else: self.server.state.submit(payload)
        except (ValueError, TypeError) as exc:
            return self.send(dict(error=str(exc)), status=400)
        except RuntimeError as exc:
            return self.send(dict(error=str(exc)), status=409)
        return self.send(dict(status='running'), status=202)


def serve(port=8765, directory='rapor/daily', open_browser=True):
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError('Port must be between 0 and 65535')
    server = AppServer(port, directory)
    url = f'http://127.0.0.1:{server.server_port}'
    print(f'Basketball Research app: {url}\nPress Ctrl+C to stop. Existing forecast files are preserved.', flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

