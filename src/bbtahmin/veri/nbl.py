"""Avustralya NBL maç sonuçları: JaseZiv/nblr_data (nblR paketinin veri deposu, her gün güncellenir).

https://github.com/JaseZiv/nblr_data/releases/download/box_team/box_team.csv — maç başına iki satır (ev/dep).
Takım kodları sezonlara göre değiştiği için (ILL/HAWKS/HWK…) takım adından tek koda indirilir.
Saatler yerel Avustralya saatidir; Sidney saat dilimiyle UTC'ye çevrilir (gün düzeyinde yeterli).
2025-26'dan itibaren depoda maç saati boş geldiği için 2022-23 ve sonrası ESPN skor tablosundan
(aylık sorgu, anahtarsız) alınır; ESPN'de daha eski NBL sezonu yok.
"""
import json
import urllib.request
from pathlib import Path
import pandas as pd
from .schema import normalize
from ..quality import timestamp

ESPN = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nbl/scoreboard?dates={ay}'
ESPN_ILK_SEZON = 2022
ESPN_TZ = 'America/New_York'  # Dated scoreboards roll over at midnight Eastern.

URL = 'https://github.com/JaseZiv/nblr_data/releases/download/box_team/box_team.csv'
ONBELLEK = Path('data/raw/nbl/box_team.csv')
# Adın içinde geçen anahtar → kod (sıra önemli: "South East Melbourne" "Melbourne"dan önce).
KODLAR = [('south east melbourne', 'SEM'), ('melbourne united', 'MEL'), ('adelaide', 'ADL'), ('brisbane', 'BRI'),
          ('breakers', 'NZL'), ('cairns', 'CNS'), ('hawks', 'ILL'), ('perth', 'PER'), ('sydney', 'SYD'),
          ('tasmania', 'TAS'), ('townsville', 'TSV')]
ADLAR = {'SEM': 'South East Melbourne Phoenix', 'MEL': 'Melbourne United', 'ADL': 'Adelaide 36ers',
         'BRI': 'Brisbane Bullets', 'NZL': 'New Zealand Breakers', 'CNS': 'Cairns Taipans', 'ILL': 'Illawarra Hawks',
         'PER': 'Perth Wildcats', 'SYD': 'Sydney Kings', 'TAS': 'Tasmania JackJumpers', 'TSV': 'Townsville Crocodiles'}


def kod(ad):
    a = str(ad).casefold()
    for anahtar, k in KODLAR:
        if anahtar in a:
            return k
    raise ValueError(f'Bilinmeyen NBL takımı: {ad}')


class NBLSourceError(RuntimeError):
    """No complete result set is available from the requested ESPN boards."""


ESPN_PHASES = {(1, 'preseason'): None, (2, 'regular-season'): 'normal',
               (3, 'post-season'): 'playoff'}
# Official NBL confirms this one-off final was not a league playoff.
# Its ESPN event has type 3, but has no Cup note. Do not guess future IDs.
CUP_FINAL_2026 = '401858632'


def _espn_month(board, year, month, now, seen):
    league = next((item for item in board['leagues']
                   if (item.get('id'), item.get('slug')) == ('55', 'nbl')), None)
    events = board['events']
    if league is None or not isinstance(events, list):
        raise ValueError('Geçersiz ESPN NBL skor tablosu')
    if not events and any(str(day).replace('-', '').startswith(month)
                          for day in league.get('calendar', [])):
        raise ValueError('ESPN NBL takviminde maç var, skor tablosu boş')

    rows = []
    for event in events:
        event_id = event['id']
        if not isinstance(event_id, str) or not event_id.isdigit() or event_id in seen:
            raise ValueError(f'Eksik veya tekrarlı ESPN NBL olay kimliği: {event_id}')
        seen.add(event_id)
        game, = event['competitions']
        status = game['status']['type']
        if status['name'] != 'STATUS_FINAL':
            continue
        if status.get('completed') is not True or status.get('state') != 'post':
            raise ValueError(f'Tutarsız ESPN NBL maç durumu: {event_id}')
        season = event['season']
        key = (season['type'], season['slug'])
        if season['year'] != year + 1 or key not in ESPN_PHASES:
            raise ValueError(f'Bilinmeyen ESPN NBL sezon/aşama: {event_id}')
        phase = ESPN_PHASES[key]
        if phase is None:
            # Preseason opponents may not be NBL clubs. Don't map them first.
            continue
        tip = timestamp(event['date'])
        if tip.tz_convert(ESPN_TZ).strftime('%Y%m') != month or not tip < now:
            raise ValueError(f'Geçersiz ESPN NBL maç zamanı: {event_id}')
        teams = {team['homeAway']: team for team in game['competitors']}
        if len(game['competitors']) != 2 or teams.keys() != {'home', 'away'}:
            raise ValueError(f'Geçersiz ESPN NBL ev/deplasman: {event_id}')
        h, a = teams['home'], teams['away']
        home, away = kod(h['team']['displayName']), kod(a['team']['displayName'])
        hs, vs = int(h['score']), int(a['score'])
        if home == away or min(hs, vs) <= 0 or hs == vs:
            raise ValueError(f'Geçersiz ESPN NBL final skoru: {event_id}')
        if event_id == CUP_FINAL_2026:
            if (tip.isoformat(), home, away, hs, vs) != ('2026-02-22T05:30:00+00:00', 'ADL', 'NZL', 107, 111):
                raise ValueError('NBL Ignite Cup final kimliği uyuşmuyor')
            continue
        rows.append(dict(mac_id=f'NBL_E{event_id}', lig='NBL', sezon=f'{year}-{(year + 1) % 100:02d}',
                         tarih_utc=event['date'], ev=home, dep=away, ev_skor=hs, dep_skor=vs,
                         uzatma=len(h.get('linescores') or []) > 4, ev_iy=None, dep_iy=None,
                         tarafsiz_saha=bool(game.get('neutralSite')), asama=phase, kaynak='espn'))
    return rows


def espn_topla(ilk=ESPN_ILK_SEZON, son=None, *, now=None):
    """Get completed ESPN NBL league games, or fail without a partial return."""
    clock = pd.Timestamp.now(tz='UTC') if now is None else timestamp(now)
    month_now = clock.tz_convert(ESPN_TZ).strftime('%Y%m')
    end = clock.year if son is None else son
    rows, seen = [], set()
    for year in range(ilk, end + 1):
        months = [f'{year}{m:02d}' for m in range(9, 13)] + [f'{year + 1}{m:02d}' for m in range(1, 6)]
        for month in months:
            if month > month_now:
                break
            request = urllib.request.Request(ESPN.format(ay=month), headers={'User-Agent': 'bbtahmin/0.1'})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    payload = json.load(response)
                rows.extend(_espn_month(payload, year, month, clock, seen))
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                raise NBLSourceError(f'ESPN NBL {month}: {exc}') from exc
    return rows


def topla(yenile=True):
    if yenile or not ONBELLEK.exists():
        ONBELLEK.parent.mkdir(parents=True, exist_ok=True)
        istek = urllib.request.Request(URL, headers={'User-Agent': 'bbtahmin/0.1'})
        with urllib.request.urlopen(istek, timeout=120) as y:
            ONBELLEK.write_bytes(y.read())
    d = pd.read_csv(ONBELLEK, low_memory=False)
    ev, dep = d[d.home_away == 'home'].set_index('match_id'), d[d.home_away == 'away'].set_index('match_id')
    ortak = ev.index.intersection(dep.index)
    satirlar, atlanan = [], 0
    for m in ortak:
        h, a = ev.loc[m], dep.loc[m]
        if isinstance(h, pd.DataFrame):
            h, a = h.iloc[0], a.iloc[0]
        if pd.isna(h.score) or pd.isna(a.score) or h.score == a.score:
            atlanan += 1          # oynanmamış ya da hatalı (berabere) satır
            continue
        ceyrek = [h.get(f'p{i}_score') for i in range(1, 5)]
        uzatma = bool(all(pd.notna(c) for c in ceyrek) and sum(ceyrek) < h.score)
        iy = lambda r: r.p1_score + r.p2_score if pd.notna(r.p1_score) and pd.notna(r.p2_score) else None
        bas, son = str(h.season).split('-')
        tarih = pd.Timestamp(h.match_time).tz_localize('Australia/Sydney', ambiguous='NaT', nonexistent='shift_forward')
        satirlar.append(dict(mac_id=f'NBL_{m}', lig='NBL', sezon=f'{bas}-{son[-2:]}', tarih_utc=tarih.tz_convert('UTC'),
                             ev=kod(h['name']), dep=kod(a['name']), ev_skor=h.score, dep_skor=a.score, uzatma=uzatma,
                             ev_iy=iy(h), dep_iy=iy(a), tarafsiz_saha=False, asama='normal', kaynak=URL))
    eski = [s for s in satirlar if pd.notna(s['tarih_utc']) and int(s['sezon'][:4]) < ESPN_ILK_SEZON]
    yeni = espn_topla()
    tablo = normalize(eski + yeni)
    return tablo, dict(lig='NBL', mac=len(tablo), atlanan=atlanan, espn=len(yeni))
