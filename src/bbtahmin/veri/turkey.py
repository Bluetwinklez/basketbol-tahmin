"""Turkish men's BSL: TBLStat historical facts and beIN current fixtures.

Historical calendar days stay day precision. Current standings never pretend
to supply exact final tipoff timestamps. Settlement facts stay outside model history.
"""
import json
import re
from http.client import IncompleteRead
from urllib.error import URLError
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..takim_ad import anahtar
from .competitions import fetch, save, write_json

ARCHIVE = 'https://bsl.tblstat.net'
CURRENT = 'https://beinsports.com.tr/lig/basketbol-super-ligi/'
FIXTURE_API = 'https://beinsports.com.tr/api/fixture?'
FINALS = Path('data/competitions/TR_BSL_finals.json')
FULL_TIME = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?')
FINAL_KEYS = ('league', 'home', 'away', 'start_utc', 'home_score', 'away_score')
# Explicit same-club source identities, checked against both public catalogs.
# 12998 is an additional provider listing and deliberately has no guessed merge.
BEIN_IDS = {11774:81,10824:1,10818:78,12031:86,10822:79,12704:92,10817:4,
            10819:9,10813:10,13000:94,10811:11,12999:95,10823:20,12705:93,10812:3,11775:84}
MONTHS = {anahtar(name):i for i,name in enumerate(
    ['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'], 1)}


def catalog(html, year):
    soup = BeautifulSoup(html, 'html.parser'); token = f'{year%100:02d}{(year+1)%100:02d}'
    meta = soup.select_one('meta[name="description"]')
    if meta is None or 'Basketbol Süper Ligi' not in meta.get('content', '') or f'{year}-{str(year+1)[-2:]}' not in meta['content']:
        raise ValueError('Wrong Turkish senior league/season')
    names = {}
    for a in soup.select('a[onclick]'):
        match = re.fullmatch(r"go\('team/(\d+)/"+token+r"'\)", a['onclick'])
        if match:
            name = a.get_text(' ', strip=True)
            if name: names[anahtar(name)] = ('TR_BSL_'+match[1], name)
    if len(names) < 8: raise ValueError('Incomplete Turkish team catalog')
    return names


def team_dates(html, year):
    soup = BeautifulSoup(html, 'html.parser')
    if f'{year}-{str(year+1)[-2:]}' not in soup.title.get_text():
        raise ValueError('Wrong Turkish team season')
    dates = {}
    for a in soup.select('a[onclick]'):
        match = re.fullmatch(r"go\('game/(\d+)'\)", a['onclick'])
        if not match: continue
        tr = a.find_parent('tr'); cells = tr.find_all('td', recursive=False)
        if len(cells) != 4: continue
        text = cells[1].get_text(strip=True)
        if not re.fullmatch(r'\d{2}\.\d{2}\.\d{4}', text): continue
        date = pd.to_datetime(text, format='%d.%m.%Y').tz_localize('UTC')
        if not year <= date.year <= year+1: raise ValueError('Turkish team date outside season')
        dates[match[1]] = date
    return dates


def historical(html, year, teams, captured, source_url, dates=None):
    soup = BeautifulSoup(html, 'html.parser')
    if f'{year}-{str(year+1)[-2:]}' not in soup.title.get_text(): raise ValueError('Wrong Turkish result season')
    records = []
    for tr in soup.select('table.gday tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) not in (3,4): continue
        offset = int(len(cells)==4)
        match = re.fullmatch(r'(\d+)\s*-\s*(\d+)(?:\s+(UZ))?', cells[1+offset].get_text(' ', strip=True))
        link = cells[1+offset].find('a', onclick=re.compile(r"go\('game/\d+'\)"))
        if not match or link is None: continue
        gid = re.search(r'game/(\d+)', link['onclick'])[1]
        date = (pd.to_datetime(cells[0].get_text(strip=True), format='%d.%m.%Y').tz_localize('UTC')
                if offset else (dates or {}).get(gid))
        if date is None: continue
        if not year <= date.year <= year+1: raise ValueError('Turkish date outside season')
        hs, ds = int(match[1]), int(match[2])
        if min(hs, ds) <= 0 or hs == ds or date >= pd.Timestamp(captured).floor('D'): continue
        keys = [anahtar(cells[i].get_text(' ', strip=True)) for i in (offset,2+offset)]
        if any(k not in teams for k in keys): raise ValueError('Unknown historical Turkish team')
        home, away = (teams[k][0] for k in keys)
        gid = re.search(r'game/(\d+)', link['onclick'])[1]
        records.append(dict(mac_id='TR_BSL_T'+gid, lig='TR_BSL', sezon=f'{year}-{str(year+1)[-2:]}',
            tarih_utc=date, ev=home, dep=away, ev_skor=hs, dep_skor=ds,
            home_name=teams[keys[0]][1], away_name=teams[keys[1]][1],
            source_url=ARCHIVE+'/game/'+gid, listing_url=source_url, captured_at_utc=captured,
            date_precision='day', regulation_minutes=40, tarafsiz_saha=False, overtime=bool(match[3])))
    return records


def next_data(html, year):
    script = BeautifulSoup(html, 'html.parser').select_one('#__NEXT_DATA__')
    if script is None: raise ValueError('Missing beIN fixture data')
    payload = json.loads(script.get_text())['props']['pageProps']
    if payload.get('slug') != 'basketbol-super-ligi' and payload.get('rewriteId') != 'basketbol-super-ligi':
        raise ValueError('Wrong beIN league')
    if payload['orgData']['activeOrganization']['id'] != 393 or payload['orgData']['activeSeason']['name'] != f'{year}/{year+1}':
        raise ValueError('Wrong beIN competition/season')
    return payload


def identity(home, away, when):
    day = when.tz_convert('Europe/Istanbul').strftime('%Y%m%d')
    return f'TR_BSL_B{day}_{home}_{away}'


def fixtures(payload, year, captured, identities=None):
    result = []
    data = payload['data']
    if not isinstance(data,list) or not data:
        raise ValueError('Empty or invalid beIN fixture list')
    seen = set()
    for row in data:
        if row['league']['id'] != 393 or row['league']['sportId'] != 23: raise ValueError('Mixed beIN competition')
        h, a = row['homeTeam'], row['awayTeam']
        if h['id'] not in BEIN_IDS or a['id'] not in BEIN_IDS: raise ValueError('Unverified beIN team mapping')
        home, away = ('TR_BSL_'+str(BEIN_IDS[t['id']]) for t in (h,a))
        # The rendered 23 Oct 19:00 Istanbul fixture is 16:00 in this feed,
        # cross-checked against the federation's dated weekly programme.
        when = pd.Timestamp(row['matchDate'])
        when = when.tz_localize('UTC') if when.tzinfo is None else when.tz_convert('UTC')
        if not year <= when.year <= year+1: raise ValueError('beIN date outside season')
        provider_id=str(row['id'])
        if not provider_id.isascii() or not provider_id.isdecimal() or provider_id in seen or home == away:
            raise ValueError('Invalid or duplicate beIN fixture identity')
        seen.add(provider_id)
        stable_key=f'{year}:{provider_id}'
        event_id=(identities or {}).get(stable_key, f'TR_BSL_BID{year}_{provider_id}')
        result.append(dict(mac_id=event_id, lig='TR_BSL', sezon=f'{year}-{str(year+1)[-2:]}',
            tarih_utc=when, ev=home, dep=away, home_name=h['name'].strip(), away_name=a['name'].strip(),
            source_url=CURRENT+'fikstur', source_event_id=str(row['id']), captured_at_utc=captured,
            date_precision='timestamp', regulation_minutes=40, tarafsiz_saha=False,
            status='scheduled' if row['liteMatchStatus']=='preMatch' and when>pd.Timestamp(captured) else 'unverified'))
    return result



def next_round_query(payload, current, captured):
    """Select only the next advertised same-stage regular round after an elapsed board."""
    if any(r['tarih_utc'] >= pd.Timestamp(captured) for r in current):
        return None
    org = payload['orgData']
    active = org['activeRound']
    if active['addtoStandings'] is not True:
        return None
    round_number, stage_id = active['round'], active['stageId']
    season_id = org['activeSeason']['id']
    if any(type(v) is not int or v < 1 for v in (round_number, stage_id, season_id)):
        raise ValueError('Invalid beIN round menu identity')
    if any(type(row['round']) is not int or row['round'] != round_number for row in payload['data']):
        raise ValueError('beIN default board does not match active round')
    rounds = org['rounds']
    if not isinstance(rounds, list) or not rounds:
        raise ValueError('Missing beIN round menu')
    future = [r for r in rounds if r['round'] == round_number + 1 and
              r['stageId'] == stage_id and r['addtoStandings'] is True]
    stage = org['activeStage']
    round_count = stage['roundInfo']['roundCount']
    if stage['id'] != stage_id or type(round_count) is not int or not round_number <= round_count <= 100:
        raise ValueError('Invalid beIN regular stage identity or length')
    if round_number == round_count:
        return None  # edge of the regular season; do not guess a playoff route
    if len(future) != 1:
        raise ValueError('Missing or ambiguous next beIN round')
    route = FIXTURE_API + urlencode(dict(a='l', o=393, s=season_id, r=round_number + 1, st=0))
    return route, round_number + 1, stage_id


def next_round_fixtures(raw, year, captured, query, standings, current):
    url, round_number, stage_id = query
    data = json.loads(raw)['Data']
    if (not isinstance(data, list) or not data or
            any(type(row['round']) is not int or row['round'] != round_number or
                type(row['stage']['id']) is not int or row['stage']['id'] != stage_id for row in data)):
        raise ValueError('Wrong or empty beIN next round/stage')
    rows = fixtures({'data': data}, year, captured)
    inventory = {r['team_id'] for r in standings['tables']['general']}
    teams = [r[k] for r in rows for k in ('ev', 'dep')]
    if set(teams) != inventory or len(teams) != len(inventory):
        raise ValueError('Incomplete or duplicate beIN next-round team coverage')
    if {r['source_event_id'] for r in rows} & {r['source_event_id'] for r in current}:
        raise ValueError('beIN repeated a provider ID from the previous round')
    if not any(r['status'] == 'scheduled' for r in rows):
        raise ValueError('No verified upcoming games in the published beIN next round')
    for row in rows:
        row['source_url'] = url
    return sorted(rows, key=lambda r: (r['tarih_utc'], r['mac_id']))

def recent_results(payload, year, captured, *, include_local_today=False):
    clock = pd.Timestamp(captured)
    cutoff = (clock.tz_convert('Europe/Istanbul').normalize().tz_localize(None)
              .tz_localize('UTC') + pd.Timedelta(days=1)
              if include_local_today else clock.floor('D'))
    result = {}
    def walk(value):
        if isinstance(value, list):
            for item in value: walk(item)
        elif isinstance(value, dict):
            if {'homeTeamScore','awayTeamScore','homeTeamLogo','awayTeamLogo','niceDate'} <= value.keys():
                m = re.fullmatch(r'(\d+)\s+(\S+)\s+(\d{4})', value['niceDate'])
                if not m or anahtar(m[2]) not in MONTHS: raise ValueError('Unknown beIN result date')
                date = pd.Timestamp(year=int(m[3]), month=MONTHS[anahtar(m[2])], day=int(m[1]), tz='UTC')
                if not year <= date.year <= year+1: raise ValueError('beIN result outside season')
                ids = [re.search(r'/B(\d+)\.png', value[k]) for k in ('homeTeamLogo','awayTeamLogo')]
                if not all(ids) or any(int(m[1]) not in BEIN_IDS for m in ids): raise ValueError('Unknown beIN result team')
                home, away = ['TR_BSL_'+str(BEIN_IDS[int(m[1])]) for m in ids]
                hs, ds = value['homeTeamScore'], value['awayTeamScore']
                if type(hs) is not int or type(ds) is not int or min(hs,ds)<=0 or hs==ds: raise ValueError('Invalid beIN final score')
                if date >= cutoff: return
                gid = identity(home, away, date)
                row = dict(mac_id=gid, lig='TR_BSL', sezon=f'{year}-{str(year+1)[-2:]}', tarih_utc=date,
                    ev=home, dep=away, ev_skor=hs, dep_skor=ds, home_name=value['homeTeamName'], away_name=value['awayTeamName'],
                    source_url=CURRENT+'puan-durumu', captured_at_utc=captured, date_precision='day',
                    regulation_minutes=40, tarafsiz_saha=False)
                if gid in result and any(result[gid][k]!=row[k] for k in ('ev_skor','dep_skor')): raise ValueError('Conflicting beIN result copies')
                result[gid] = row
            else:
                for item in value.values(): walk(item)
    walk(payload['data'])
    return list(result.values())


def _source_time(value):
    if not isinstance(value, str) or not FULL_TIME.fullmatch(value):
        return None
    when = pd.Timestamp(value)
    return when.tz_localize('UTC') if when.tzinfo is None else when.tz_convert('UTC')


def exact_finals(raw_rows, fixture_rows, standings, captured, source):
    scores = {r['mac_id']: (r['ev_skor'], r['dep_skor']) for r in standings}
    confirmed = []
    for raw, fixture in zip(raw_rows, fixture_rows, strict=True):
        if raw['liteMatchStatus'] != 'matchEnded':
            continue
        when = _source_time(raw.get('matchDate'))
        if when is None or when != _source_time(raw.get('matchStarted')) or when >= pd.Timestamp(captured):
            continue
        values = raw.get('score')
        if not isinstance(values, dict):
            continue
        pair = (values.get('homeScore'), values.get('awayScore'))
        if any(type(n) is not int or n <= 0 for n in pair) or pair[0] == pair[1]:
            continue
        home, away = fixture['ev'], fixture['dep']
        if scores.get(identity(home, away, when)) != pair:
            continue
        confirmed.append(dict(event_id=fixture['mac_id'], league='TR_BSL', home=home, away=away,
                              status='final', start_utc=when.isoformat(), captured_at=captured,
                              source_url=source, home_score=pair[0], away_score=pair[1]))
    return confirmed


def prior_settlement_round(current, standings_week):
    """Only follow a published same-stage round when the HTML moves a week ahead."""
    org = current['orgData']
    stage, active, season = (org.get(k, {}) for k in ('activeStage', 'activeRound', 'activeSeason'))
    sid, wid, season_id = stage.get('id'), active.get('round'), season.get('id')
    if (stage.get('name') != 'Regular Season' or any(type(i) is not int or i <= 0 for i in
            (sid, wid, season_id, standings_week)) or active.get('stageId') != sid
            or standings_week != wid - 1):
        return None
    choices = season.get('beinSportsFixtureWeekList', [])
    if sum(1 for r in choices if (r.get('round'), r.get('stageId')) == (standings_week, sid)) != 1:
        return None
    return FIXTURE_API + urlencode(dict(a='l', o=393, s=season_id, r=standings_week, st=0)), sid


def read_finals():
    if not FINALS.exists():
        return {}
    payload = json.loads(FINALS.read_text(encoding='utf8'))
    if not isinstance(payload, dict) or payload.get('spec') != 'bsl-exact-finals-v1':
        raise ValueError('Invalid BSL settlement snapshot')
    rows = payload['results']
    if not isinstance(rows, list):
        raise ValueError('Invalid BSL settlement results')
    found = {}
    known_teams = {f'TR_BSL_{i}' for i in BEIN_IDS.values()}
    for row in rows:
        event = row['event_id']
        tip, captured = (_source_time(row[k]) for k in ('start_utc', 'captured_at'))
        if (not isinstance(event, str) or not event.startswith('TR_BSL_') or event in found
                or row['status'] != 'final' or row['league'] != 'TR_BSL'
                or row['home'] == row['away'] or any(row[k] not in known_teams for k in ('home', 'away'))
                or any(type(row[k]) is not int or row[k] <= 0 for k in ('home_score', 'away_score'))
                or row['home_score'] == row['away_score'] or tip is None or captured is None or tip >= captured
                or not row['source_url'].startswith((CURRENT+'fikstur', FIXTURE_API))):
            raise ValueError('Invalid or duplicate BSL settlement result')
        found[event] = row
    return found


def standings_rows(payload,year,captured):
    """Validate the table splits before using results or publishing standings."""
    data=payload['data']
    if not isinstance(data,dict) or data.get('statusCode')!='ok' or str(data.get('errCode'))!='0':
        raise ValueError('Invalid beIN standings response status')
    round_number=data['round']
    if type(round_number) is not int or round_number < 0:
        raise ValueError('Invalid beIN standings round')
    tables={}
    fields={'homeTeamName','awayTeamName','homeTeamScore','awayTeamScore','homeTeamLogo','awayTeamLogo','niceDate'}
    for split in ('general','home','away'):
        entries=data[split]
        # An HTTP 200 can omit the same clubs from every split. The mapped
        # competition roster has 16 teams; agreement between splits alone
        # does not prove that this is a complete replacement snapshot.
        if not isinstance(entries,list) or len(entries)!=len(BEIN_IDS):
            raise ValueError(f'Incomplete beIN standings table: {split}')
        rows=[]; team_ids=set()
        for entry in entries:
            provider_id=entry['team']['id']
            if entry['sportId']!=23 or provider_id not in BEIN_IDS or provider_id in team_ids:
                raise ValueError(f'Invalid beIN standings team: {split}')
            team_ids.add(provider_id)
            stats={k:entry[k] for k in ('position','played','won','lost','point')}
            if any(type(n) is not int for n in stats.values()) or stats['position'] < 1 or min(
                    stats['played'],stats['won'],stats['lost']) < 0:
                raise ValueError(f'Invalid beIN standings statistics: {split}')
            matches=entry['lastMatches']
            if (not isinstance(matches,list) or (stats['played'] and not matches)
                    or any(not isinstance(m,dict) or not fields <= m.keys() for m in matches)):
                raise ValueError(f'Incomplete beIN recent results: {split}')
            rows.append(dict(team_id=f'TR_BSL_{BEIN_IDS[provider_id]}',name=entry['team']['name'].strip(),**stats))
        tables[split]=rows
    return dict(league='TR_BSL',season=f'{year}-{str(year+1)[-2:]}',round=round_number,
        captured_at_utc=captured,source_url=CURRENT+'puan-durumu',tables=tables)


def validate_default_round(payload, rows, table):
    """Check a published regular-season board before replacing the last good one."""
    org = payload['orgData']
    stage = org.get('activeStage') or {}
    if stage.get('name') != 'Regular Season':
        # Playoff rounds do not involve all standings teams. Older payloads
        # without stage metadata retain the existing per-fixture checks.
        return
    advertised = org['activeRound']
    round_number, stage_id = advertised['round'], stage['id']
    if (type(round_number) is not int or round_number < 1 or
            type(stage_id) is not int or stage_id < 1 or advertised['stageId'] != stage_id):
        raise ValueError('Invalid beIN default round metadata')
    if any(type(game['round']) is not int or game['round'] != round_number or
           game['stage']['id'] != stage_id for game in payload['data']):
        raise ValueError('Mixed beIN default round/stage')
    roster = {club['team_id'] for club in table['tables']['general']}
    teams = [game[key] for game in rows for key in ('ev', 'dep')]
    if len(teams) != len(roster) or set(teams) != roster:
        raise ValueError('Incomplete or duplicate beIN default round team coverage')


def backfill_finals(missing, latest_round, season_id, year, registry, scores):
    """Read earlier rounds, newest first, until every missing fixture has an exact final."""
    path = Path('data/competitions/TR_BSL.parquet')
    stored = []
    if path.exists():
        g = pd.read_parquet(path).reindex(columns=['mac_id', 'ev_skor', 'dep_skor', 'date_precision', 'source_url'])
        stored = g[(g.date_precision == 'day') & (g.source_url == CURRENT+'puan-durumu')].to_dict('records')
    missing, found = set(missing), []
    for number in range(latest_round - 1, 0, -1):
        if not missing:
            break
        url = FIXTURE_API + urlencode(dict(a='l', o=393, s=season_id, r=number, st=0))
        try:
            raw = json.loads(fetch(url, refresh=True, cache=False))['Data']
            if any(r['round'] != number for r in raw):
                raise ValueError('Wrong beIN round')
            captured = pd.Timestamp.now(tz='UTC').isoformat()
            rows = fixtures({'data': raw}, year, captured, registry)
            finals = exact_finals(raw, rows, stored + scores, captured, url)
        except (URLError, TimeoutError, ConnectionError, IncompleteRead,
                KeyError, TypeError, AttributeError, ValueError) as exc:
            print(f'BSL result backfill stopped at round {number}: {type(exc).__name__}: {exc}', flush=True)
            break
        found += [f for f in finals if f['event_id'] in missing]
        missing -= {f['event_id'] for f in finals}
    return found


def collect(first=2016, last=None):
    now = pd.Timestamp.now(tz='UTC'); active = now.year if now.month>=7 else now.year-1
    last = active if last is None else last
    if not 2002 <= first <= last <= active: raise ValueError('Invalid Turkey season bounds')
    records, teams, sources, errors = [], {}, [], []
    for year in range(first, min(last, active-1)+1):
        token=f'{year%100:02d}{(year+1)%100:02d}'; url=ARCHIVE+'/games/'+token
        cats=catalog(fetch(ARCHIVE+'/teams/'+token),year)
        dates = {}
        team_urls = [ARCHIVE+'/team/'+code.removeprefix('TR_BSL_')+'/'+token for code,_ in cats.values()]
        with ThreadPoolExecutor(max_workers=4) as pool:
            for page in pool.map(fetch, team_urls):
                for gid,date in team_dates(page,year).items():
                    if gid in dates and dates[gid]!=date: raise ValueError('Conflicting Turkish team dates')
                    dates[gid]=date
        r=historical(fetch(url),year,cats,now.isoformat(),url,dates);records+=r;sources.extend([url]+team_urls)
        for key,name in cats.values():
            old=teams.get(key,{})
            teams[key]=dict(name=name,aliases=sorted(set(old.get('aliases',[])+[old.get('name',name)])))
        print('Turkey',year,len(r),flush=True)
    scheduled = []
    standings_snapshot = None
    final_update = None
    registry_path=Path('data/competitions/TR_BSL_fixture_ids.json')
    previous_path=Path('data/competitions/TR_BSL_fixtures.parquet')
    if first <= active <= last:
        captured=now.isoformat()
        source=CURRENT+'fikstur'
        try:
            current=next_data(fetch(source,refresh=True,cache=False),active)
            candidate_fixtures=fixtures(current,active,captured)
            source=CURRENT+'puan-durumu'
            standings=next_data(fetch(source,refresh=True,cache=False),active)
            candidate_table=standings_rows(standings,active,captured)
            candidate_results=recent_results(standings,active,captured)
            close_results=recent_results(standings,active,captured,include_local_today=True)
            prior = prior_settlement_round(current, candidate_table['round'])
            boards = [(current['data'], candidate_fixtures, CURRENT+'fikstur')]
            if prior is not None:
                source, stage_id = prior
                raw = json.loads(fetch(source, refresh=True, cache=False))['Data']
                rows = fixtures({'data': raw}, active, captured)
                expected_teams = {t['team_id'] for t in candidate_table['tables']['general']}
                row_teams = [r[k] for r in rows for k in ('ev', 'dep')]
                if (len(row_teams) != len(expected_teams) or set(row_teams) != expected_teams
                        or any(r['round'] != candidate_table['round'] or r['stage']['id'] != stage_id for r in raw)
                        or {r['source_event_id'] for r in rows} & {r['source_event_id'] for r in candidate_fixtures}):
                    raise ValueError('Invalid BSL prior settlement round')
                boards.append((raw, rows, source))
            source=CURRENT+'fikstur'
            validate_default_round(current,candidate_fixtures,candidate_table)
            query=next_round_query(current,candidate_fixtures,captured)
            if query:
                source=query[0]
                raw=fetch(source,refresh=True,cache=False)
                # Do not qualify anything that tipped while the request was in flight.
                candidate_fixtures=next_round_fixtures(raw,active,pd.Timestamp.now(tz='UTC').isoformat(),
                    query,candidate_table,candidate_fixtures)
        except (URLError,TimeoutError,ConnectionError,IncompleteRead) as exc:
            errors.append(dict(source=source,category='transport',error=f'{type(exc).__name__}: {exc}',
                               retained_previous_snapshot=True))
        except (KeyError,TypeError,AttributeError,ValueError) as exc:
            errors.append(dict(source=source,category='provider_payload',error=f'{type(exc).__name__}: {exc}',
                               retained_previous_snapshot=True))
        else:
            # Local snapshot problems are not source outages.
            registry=json.loads(registry_path.read_text(encoding='utf8')) if registry_path.exists() else {}
            if previous_path.exists():
                previous=pd.read_parquet(previous_path)
                if 'source_event_id' in previous:
                    for item in previous.to_dict('records'):
                        provider=str(item['source_event_id']);season_year=str(item['sezon'])[:4]
                        registry.setdefault(f'{season_year}:{provider}',item['mac_id'])
            for row in candidate_fixtures:
                key=f"{active}:{row['source_event_id']}"
                row['mac_id']=registry.setdefault(key,row['mac_id'])
                for team,name in ((row['ev'],row['home_name']),(row['dep'],row['away_name'])):
                    old=teams.get(team,{})
                    teams[team]=dict(name=name,aliases=sorted(set(old.get('aliases',[])+[old.get('name',name)])))
            final_captured = pd.Timestamp.now(tz='UTC').isoformat()
            old_finals = read_finals()
            merged = dict(old_finals)
            for raw, normalized, board_url in boards:
                for row in normalized:
                    key = f"{active}:{row['source_event_id']}"
                    row['mac_id'] = registry.setdefault(key, row['mac_id'])
                for final in exact_finals(raw, normalized, close_results, final_captured, board_url):
                    event = final['event_id']
                    old = merged.get(event)
                    if old and any(old[k] != final[k] for k in FINAL_KEYS):
                        raise ValueError(f'Conflicting previously confirmed BSL final: {event}')
                    merged.setdefault(event, final)
            prefix = f'{active}:'
            # Fixtures on the boards just read need no second request.
            read = {r['mac_id'] for r in candidate_fixtures} | {r['mac_id'] for _, rows, _ in boards for r in rows}
            missing = {event for key, event in registry.items() if key.startswith(prefix)} - set(merged) - read
            org = current.get('orgData', {})
            number = org.get('activeRound', {}).get('round')
            season_id = org.get('activeSeason', {}).get('id')
            if missing and type(number) is int and type(season_id) is int:
                for final in backfill_finals(missing, number, season_id, active, registry, close_results):
                    merged.setdefault(final['event_id'], final)
            if merged != old_finals:
                final_update = dict(spec='bsl-exact-finals-v1',
                                    results=sorted(merged.values(), key=lambda r: r['event_id']))
            records += candidate_results
            scheduled=candidate_fixtures
            standings_snapshot=candidate_table
            sources += [CURRENT+'fikstur',CURRENT+'puan-durumu']
            if query:
                sources.append(query[0])
            if prior:
                sources.append(prior[0])
    result=save('TR_BSL',records,scheduled,teams,sources,errors,retain_archive=bool(errors))
    if standings_snapshot is not None:
        write_json(registry_path,registry)
        write_json(previous_path.with_name('TR_BSL_standings.json'),standings_snapshot)
    if final_update is not None:
        write_json(FINALS,final_update)
    target=Path('docs/kanit/competitions/TR_BSL_collection.json');report=json.loads(target.read_text(encoding='utf8'))
    report.update(current_sources='beIN publisher fixtures and standings; historical TBLStat numerical facts',
        source_team_identity_map=BEIN_IDS, unknown_provider_teams=[12998],
        current_result_rule='Exact-time settlement uses ended fixtures corroborated by standings; day-only model history stays separate.',
        current_coverage='Publisher fixture week, or next advertised same-stage regular week after it elapses; standings lastMatches can be a rolling window. Historical coverage not guaranteed complete.')
    write_json(target,report)
    return result

