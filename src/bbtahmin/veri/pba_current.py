"""Public Sportsmetric PBA conference schedule page; read the rendered HTML only.

This independent publisher fills a current-season gap. Its historical timezones
and completeness are not assumed official or fully verified. Player boxes live on
one page per game and are not refreshed here.
"""
import hashlib,re
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
from .competitions import fetch
from .asia import save

URL='https://www.sportsmetric.ph/pba/mens-basketball/pba-gov-cup-50/schedule'
TITLE="PBA 50th Season Governors' Cup Schedule & Results | Sportsmetric"
SEASON_ID='pba-gov-cup-50'
CAMPAIGN='2025-26'  # Source season 50; matched against RealGM's 2025-2026 cup copies.
TEAM_IDS={'phoenix':'1744','rainorshine':'938','ginebra':'432','blackwater':'1643',
          'magnolia':'1241','converge':'2520','meralco':'935','nlex':'1644','smb':'937',
          'terrafirma':'1620','titan':'2789','tnt':'431','macau':'2827'}
NAMES={'Phoenix Super LPG Fuel Masters':'phoenix','Rain or Shine Elasto Painters':'rainorshine',
       'Barangay Ginebra San Miguel':'ginebra','Blackwater Bossing':'blackwater',
       'Magnolia Chicken Timplados Hotshots':'magnolia','Converge FiberXers':'converge',
       'Meralco Bolts':'meralco','NLEX Road Warriors':'nlex','San Miguel Beermen':'smb',
       'Terrafirma Dyip':'terrafirma','Titan Ultra Giant Risers':'titan',
       'TNT Tropang 5G':'tnt','Macau Giant Pandas':'macau'}
EXTRA_ALIASES={'phoenix':['Phoenix Puls'],'rainorshine':['Rain Shine','Rain or Shine']}
FINAL=re.compile(r'FINAL(?:/\d?OT)? · (.+)')
LIVE=re.compile(r'LIVE · Q[1-4] \d{1,2}:[0-5]\d · (.+)')
UPCOMING=re.compile(r'(.+) · (1[0-2]|[1-9]):([0-5]\d) (AM|PM)')
GAME_LINK=re.compile(r'/games/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})')


def text(node):
    return ' '.join(node.get_text(' ').split())


def parse(html,captured):
    """Return finals, fixtures, teams and ids of started games without a result."""
    page=BeautifulSoup(html,'html.parser')
    if page.title is None or text(page.title)!=TITLE:raise ValueError('Not the expected senior PBA conference')
    captured_time=pd.Timestamp(captured)
    games=[];fixtures=[];teams={};started=[];ids=set();unknown=set()
    for section in page.select('[data-testid="season-schedule"] > section'):
        day=re.fullmatch(r'schedule-day-(\d{4}-\d{2}-\d{2})',section.get('id',''))
        if not day:raise ValueError('Unexpected publisher schedule section')
        date=pd.Timestamp(day[1],tz='UTC')
        if not pd.Timestamp('2026-07-01T00:00Z')<=date<pd.Timestamp('2027-07-01T00:00Z'):raise ValueError('Wrong publisher season/time')
        cards=section.select('a[href^="/games/"]')
        counts=re.findall(r'\b(\d+) GAMES?\b',text(section.select_one('h2').parent))
        if not cards or counts!=[str(len(cards))]:raise ValueError('Publisher day game count mismatch')
        label_date=f'{date:%a}, {date:%b} {date.day}'
        for card in cards:
            link=GAME_LINK.fullmatch(card['href'])
            if not link:raise ValueError('Unexpected publisher game link')
            event=link[1]
            if event in ids:raise ValueError('Duplicate publisher game identity')
            ids.add(event)
            label=card.select_one('.gc-head span.num');rows=card.select('.gc-row')
            if label is None or len(rows)!=2:raise ValueError('Unexpected publisher game card')
            label=text(label);codes=[];names=[];scores=[]
            for row in rows:
                name=row.select_one('p[title]');mark=row.select_one('[data-team-mark]')
                if name is None or mark is None:raise ValueError('Unexpected publisher team row')
                name=name['title'];key=NAMES.get(name)
                if key is None:unknown.add(name);continue
                code='PBA_'+TEAM_IDS[key]
                codes.append(code);names.append(name)
                teams[code]=dict(name=name,aliases=[mark['data-team-mark']]+EXTRA_ALIASES.get(key,[]))
                scores.append([text(s) for s in row.select('.type-score-md')])
            if len(codes)!=2:continue
            if codes[0]==codes[1]:raise ValueError('Publisher game repeats one team')
            venue=card.select_one('.gc-foot span.truncate')
            # The publisher lists the visiting team first ("AWAY at HOME" on game pages).
            base=dict(mac_id='PBA_SM_'+hashlib.sha256(event.encode()).hexdigest()[:20],lig='PBA_GOV',sezon=CAMPAIGN,
                ev=codes[1],dep=codes[0],home_name=names[1],away_name=names[0],gender='Men',regulation_minutes=48,
                tarafsiz_saha=True,neutral_venue_verified=False,source_url=URL,source_event_id=event,source_season_id=SEASON_ID,
                source_start_utc=None,captured_at_utc=captured,available_at_utc=None,
                venue_label=None if venue is None else text(venue))
            final=FINAL.fullmatch(label);live=LIVE.fullmatch(label);upcoming=UPCOMING.fullmatch(label)
            if final and final[1]==label_date:
                if any(len(s)!=1 or not re.fullmatch(r'[1-9]\d*',s[0]) for s in scores) or scores[0]==scores[1]:
                    raise ValueError('Invalid publisher final score')
                if date>=captured_time:raise ValueError('Publisher final is dated in the future')
                # Listed dates are Manila days; no tipoff is advertised for finals.
                games.append(dict(base,tarih_utc=date,date_precision='day',ev_skor=int(scores[1][0]),dep_skor=int(scores[0][0])))
            elif live and live[1]==label_date and date<captured_time:
                started.append(event)  # A running score is never stored; the final comes with a later refresh.
            elif upcoming and upcoming[1]==label_date:
                if any(scores):raise ValueError('Upcoming publisher game carries a score')
                hour=int(upcoming[2])%12+(12 if upcoming[4]=='PM' else 0)
                when=date+pd.Timedelta(hours=hour-8,minutes=int(upcoming[3]))  # Manila is UTC+8.
                if when<=captured_time:started.append(event);continue
                fixtures.append(dict(base,source_start_utc=when.isoformat(),tarih_utc=when,date_precision='timestamp',status='scheduled'))
            else:raise ValueError('Unexpected publisher game status/date: '+label)
    if unknown:raise ValueError('Unknown publisher team names: '+', '.join(sorted(unknown)))
    if len(ids)!=len(page.select('a[href*="/games/"]')):raise ValueError('Publisher game links outside the schedule')
    if not games:raise ValueError('No publisher final results parsed')
    return games,fixtures,teams,started


def collect():
    html=fetch(URL,refresh=True);captured=pd.Timestamp.now(tz='UTC').isoformat();games,fixtures,teams,started=parse(html,captured)
    existing=Path('data/asia/PBA_GOV.parquet');duplicate_links=[];new=[];linked=set()
    old=pd.read_parquet(existing) if existing.exists() else pd.DataFrame()
    for r in games:
        matches=[]
        if not old.empty:
            for p in old.itertuples():
                if p.mac_id==r['mac_id']:continue
                if p.sezon!=r['sezon'] or abs(p.tarih_utc-r['tarih_utc'])>pd.Timedelta(days=1) or {p.ev,p.dep}!={r['ev'],r['dep']}:continue
                if {p.ev:p.ev_skor,p.dep:p.dep_skor}!={r['ev']:r['ev_skor'],r['dep']:r['dep_skor']}:
                    raise ValueError(f"Publisher score disagrees with archived game {p.mac_id}")
                matches.append(p.mac_id)
        if len(matches)>1 or linked&set(matches):raise ValueError('Ambiguous cross-source PBA duplicate')
        if matches:
            linked.update(matches)
            duplicate_links.append(dict(publisher_id=r['source_event_id'],publisher_mac_id=r['mac_id'],existing_id=matches[0]))
        else:new.append(r)
    known=set() if old.empty else set(old.mac_id);added=sum(r['mac_id'] not in known for r in new)
    report=dict(source='Independent public Sportsmetric publisher',sources=[URL],captured_at_utc=captured,
        current_model_season=CAMPAIGN,
        identity_evidence='Within source season 50 only, Macau Giant Pandas is linked to RealGM team 2827 (displayed as Macau Black Knights): eleven unique date/opponent/score pairs agree. This is not an inferred cross-season ownership history.',
        current_publisher_final_games=len(games),new_final_games=added,cross_source_duplicates=duplicate_links,
        started_without_result=started,
        player_boxes='Not refreshed: the schedule page carries no player statistics. The stored box file keeps earlier captures.',
        limitations='Current conference publisher data, not an official PBA API. Finals carry day precision only and are withheld from features for the whole day. Completeness and original publication times unknown.')
    if not new and not old.empty:new=old.to_dict('records')
    save('PBA_GOV',new,teams,report,fixtures)
    print('PBA current',added,'new finals;',len(duplicate_links),'already archived;',len(fixtures),'fixtures; player boxes not refreshed',flush=True)


if __name__=='__main__':collect()
