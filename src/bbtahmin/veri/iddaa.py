"""Experimental read-only adapter for Iddaa's website JSON backend.

This is NOT a documented third-party developer API or a Nesine integration.
The upstream schema can change. No login, paid key or betting action is used.
Source discovery: borakilicoglu/iddaa-mcp; implementation is independent.
"""
import json
import math
import os
import re
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

from .public_bytes import read_limited

BASE = 'https://sportsbookv2.iddaa.com/sportsbook/'
ENDPOINTS = {'events': 'events?st=2&type=0&version=0',
             'football_events': 'events?st=1&type=0&version=0',
             'competitions': 'competitions', 'markets': 'get_market_config'}
LATEST = Path('data/bulten/latest.json')
LEAGUES = {'abd amerika basketbol ligi':'NBA','abd amerikan basketbol ligi':'NBA','nba':'NBA','euroleague':'E',
           'eurocup':'U','avustralya nbl':'NBL','cin cba':'CBA',
           'eurocup kadinlar':'ECW','vtb birlesik ligi':'VTB','fiba avrupa kupasi':'FEC'}
LEAGUES.update({'ukrayna fbu super ligi':'UKR','turkiye basketbol super ligi':'TR_BSL'})
LEAGUES.update({'aba liga':'ABA','aba liga, grup a':'ABA','aba liga, grup b':'ABA'})
LEAGUES.update({'g. kore guney kore basketbol ligi':'KBL','japonya b.ligi':'JP_B1','japonya b2.ligi':'JP_B2',
    'filipinler pba, governors cup, group a':'PBA_GOV','filipinler pba, governors cup, group b':'PBA_GOV',
    'filipinler pba, governors cup':'PBA_GOV','filipinler pba, commissioners cup':'PBA_COM',
    'filipinler pba, philippine cup':'PBA_PHI'})
# Spellings seen in archived snapshots since 23 October 2026.
LEAGUES.update({'europe kupasi':'FEC','eurocup, kadinlar':'ECW','aba liga, group a':'ABA','aba liga, group b':'ABA',
    'guney kore basketbol ligi':'KBL','arjantin lnb':'ARG_LNB','ukrayna fbu superligi':'UKR',
    'abd nba sezon ici turnuva':'NBA','abd kolej basketbol ligi':'NCAAM','filipinler pba, governors kupas, playoffs':'PBA_GOV'})
# Football names seen in the live competition list on 22 December 2026. Split-round, cup,
# women's and youth names, and names that do not identify one division, stay unmapped.
FOOTBALL_LEAGUES = {'ingiltere premier lig':'EN1','ingiltere championship':'EN2','ispanya la liga':'ES1',
    'ispanya la liga 2':'ES2','italya serie a':'IT1','italya serie b':'IT2','almanya bundesliga':'DE1',
    'almanya 2. bundesliga':'DE2','fransa ligue 1':'FR1','fransa ligue 2':'FR2','hollanda eredivisie':'NL1',
    'portekiz premier lig':'PT1','turkiye super lig':'TR1','yunanistan super lig':'GR1'}
FOOTBALL_LATEST = Path('data/observations/football_odds/latest.json')
# Below this many pre-match events an empty market can be a quiet day, not a parser failure.
MIN_EVENTS_FOR_COVERAGE = 20


def key(value):
    value = str(value).replace('ı','i').replace('İ','i')
    return ' '.join(unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower().split())


def market_label(value):
    """Market name without case, accents, punctuation, spacing or {0}-style placeholders."""
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',key(re.sub(r'\{\d+\}',' ',str(value)))).split())


def _get(endpoint,limit=4_000_000):
    request = urllib.request.Request(BASE+endpoint,headers={'User-Agent':'bbtahmin/0.2 research',
                                                           'Accept':'application/json'})
    with urllib.request.urlopen(request,timeout=20) as response:
        raw = read_limited(response,limit,'Bulletin response')
    payload = json.loads(raw)
    if not isinstance(payload,dict) or payload.get('isSuccess') is not True or 'data' not in payload:
        raise ValueError('Bulletin upstream returned an unsuccessful response')
    return payload['data']


def _price(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and result>1 else None
    except (TypeError,ValueError):
        return None


def _incomplete(outcomes,base):
    """Keep what was listed when a winner market is not fully priced.

    The bulletin shows 1.00 for a heavy favourite instead of a real price, so such a market
    has no usable probabilities. It is archived separately and never used as odds.
    """
    listed={}
    for name,outcome in outcomes.items():
        try:
            value=float(outcome.get('odd'))
        except (TypeError,ValueError):
            value=None
        listed[name]=value if value is not None and math.isfinite(value) else None
    return dict(base,listed_odds=listed)


def _moneyline(row,market_id,outcomes,label,base):
    if market_id=='1_2' and label=='mac sonucu uzt dahil' and set(outcomes)=={'1','2'}:
        home,away=(_price(outcomes[s].get('odd')) for s in ('1','2'))
        if home and away:
            row['moneyline']=dict(base,home_odds=home,away_odds=away,
                                  home_alternative_price=_price(outcomes['1'].get('wodd')),
                                  away_alternative_price=_price(outcomes['2'].get('wodd')))
        else:
            row['incomplete_price']=_incomplete(outcomes,base)


def _total(row,market,market_id,outcomes,label,base):
    if market_id=='2_114' and label=='toplam sayi alt ust uzt dahil' and set(outcomes)=={'Alt','Üst'}:
        try:
            line=float(market.get('sov'))
        except (TypeError,ValueError):
            return
        under,over=(_price(outcomes[s].get('odd')) for s in ('Alt','Üst'))
        if under and over and math.isfinite(line) and line>0:
            row['totals'].append(dict(base,line=line,under_odds=under,over_odds=over,
                                      push_possible=line.is_integer()))


def _handicap(row,market,market_id,outcomes,label,base):
    """Handicap line added to the home score; negative when the home team is the favourite.

    Archived because the winner market shows no price for a heavy favourite, while this
    market stays priced. Nothing reads it as a winner price.
    """
    if market_id=='2_113' and label=='handikapli mac sonucu uzt dahil h' and set(outcomes)=={'1','2'}:
        try:
            line=float(market.get('sov'))
        except (TypeError,ValueError):
            return
        home,away=(_price(outcomes[s].get('odd')) for s in ('1','2'))
        if home and away and math.isfinite(line):
            row['handicaps'].append(dict(base,home_line=line,home_odds=home,away_odds=away,
                                         push_possible=line.is_integer()))


def _three_way(row,market_id,outcomes,label,base):
    """Football 1X2, settled on 90 minutes plus stoppage time."""
    if market_id=='1_1' and label=='mac sonucu' and set(outcomes)=={'1','0','2'}:
        home,draw,away=(_price(outcomes[s].get('odd')) for s in ('1','0','2'))
        if home and draw and away:
            row['three_way']=dict(base,home_odds=home,draw_odds=draw,away_odds=away,
                                  home_alternative_price=_price(outcomes['1'].get('wodd')),
                                  draw_alternative_price=_price(outcomes['0'].get('wodd')),
                                  away_alternative_price=_price(outcomes['2'].get('wodd')))
        else:
            row['incomplete_price']=_incomplete(outcomes,base)


def normalize(events,competitions,markets,captured_at,sport='basketball'):
    football=sport=='football'
    if sport not in ('basketball','football'):
        raise ValueError('Unknown bulletin sport')
    sport_id,leagues,endpoint=(1,FOOTBALL_LEAGUES,'football_events') if football else (2,LEAGUES,'events')
    captured = pd.Timestamp(captured_at)
    if captured.tzinfo is None:
        raise ValueError('Capture time must include a timezone')
    captured = captured.tz_convert('UTC')
    catalog = {str(c['i']):c for c in competitions}
    result, rejected = [], []
    for event in events:
        try:
            if event.get('sid')!=sport_id:
                continue
            start = pd.to_datetime(event['d'],unit='s',utc=True)
            if pd.isna(start) or not event.get('hn') or not event.get('an'):
                raise ValueError('Missing teams or start time')
            competition = catalog.get(str(event['ci']),{})
            league_name = competition.get('n','Unknown')
            row = dict(event_id=str(event['i']),home=event['hn'],away=event['an'],
                       start_utc=start.isoformat(),league_name=league_name,
                       model_league=leagues.get(key(league_name)),competition_id=str(event['ci']),
                       source='iddaa-web-experimental',captured_at_utc=captured.isoformat(),
                       pre_match=bool(start>captured),minimum_combination_count=int(event.get('mbc',0)),
                       promotion_flag=event.get('kOdd'),incomplete_price=None)
            row.update(dict(three_way=None) if football else dict(moneyline=None,totals=[],handicaps=[]))
            for market in event.get('m',[]):
                market_id=f"{market.get('t')}_{market.get('st')}"
                definition=markets.get(market_id,{})
                if definition.get('st')!=sport_id or market.get('s')!=1:
                    continue
                outcomes={o.get('n'):o for o in market.get('o',[])}
                label=market_label(definition.get('n'))
                base=dict(market_id=market_id,market_name=definition.get('n'),price_field='odd',
                          includes_overtime=not football,
                          minimum_combination_count=int(market.get('mbc',row['minimum_combination_count'])))
                if football:
                    _three_way(row,market_id,outcomes,label,base)
                else:
                    _moneyline(row,market_id,outcomes,label,base)
                    _total(row,market,market_id,outcomes,label,base)
                    _handicap(row,market,market_id,outcomes,label,base)
            result.append(row)
        except (KeyError,TypeError,ValueError,OverflowError) as error:
            rejected.append(dict(event_id=str(event.get('i')),reason=str(error)))
    if len({r['event_id'] for r in result})!=len(result):
        raise ValueError('Duplicate upstream event IDs')
    return dict(source_url=BASE+ENDPOINTS[endpoint],experimental=True,
                captured_at_utc=captured.isoformat(),events=result,rejected=rejected)


def coverage_problem(snapshot,sport='basketball'):
    """Explain why a snapshot looks like a parser or feed failure, or return None."""
    events=[e for e in snapshot['events'] if e['pre_match']]
    if len(events)<MIN_EVENTS_FOR_COVERAGE:
        return None
    fields=('three_way',) if sport=='football' else ('moneyline','totals')
    empty=[f for f in fields if not any(e[f] for e in events)]
    return f"no {' or '.join(empty)} prices in {len(events)} pre-match events" if empty else None


def collect(path=LATEST,sport='basketball'):
    # A full football weekend lists far more events than basketball.
    events=(_get(ENDPOINTS['football_events'],16_000_000) if sport=='football' else _get(ENDPOINTS['events']))
    competitions=_get(ENDPOINTS['competitions'])
    markets=_get(ENDPOINTS['markets'])
    if not isinstance(events,dict) or not isinstance(events.get('events'),list) or not isinstance(competitions,list) or not isinstance(markets,dict) or not isinstance(markets.get('m'),dict):
        raise ValueError('Upstream bulletin schema changed')
    # Mark capture AFTER all responses: an earlier capture would misdate knowledge.
    snapshot=normalize(events['events'],competitions,markets['m'],pd.Timestamp.now(tz='UTC'),sport)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    timestamp=pd.Timestamp(snapshot['captured_at_utc']).strftime('%Y%m%dT%H%M%S%fZ')
    content=json.dumps(snapshot,ensure_ascii=False,indent=2)
    archive=path.parent/f'iddaa_{timestamp}.json'
    archive.write_text(content,'utf8')
    temporary=path.with_suffix('.part');temporary.write_text(content,'utf8');os.replace(temporary,path)
    return snapshot


def load(path=LATEST,now=None):
    path=Path(path)
    if not path.exists():
        raise ValueError('No bulletin snapshot; run python -m bbtahmin bulten --guncelle')
    snapshot=json.loads(path.read_text('utf8'))
    now=pd.Timestamp.now(tz='UTC') if now is None else pd.Timestamp(now)
    captured=pd.Timestamp(snapshot['captured_at_utc'])
    if now.tzinfo is None or captured.tzinfo is None or captured>now:
        raise ValueError('Invalid or future bulletin capture time')
    snapshot['age_minutes']=(now-captured).total_seconds()/60
    snapshot['stale']=snapshot['age_minutes']>15
    return snapshot
