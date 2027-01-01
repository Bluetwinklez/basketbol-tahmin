"""Match archived bulletin odds to frozen forecasts, for scoring only.

A quote is used when the league matches, both teams resolve to exactly one identity each,
the two start times agree within START_TOLERANCE and the snapshot was captured strictly
before both start times. The latest such quote with a complete price is chosen. It is the
last archived pre-tipoff price, which can be many hours old, and not a closing price.
Anything ambiguous or unresolved gets no market and is counted, per league and reason, so that
a game missing from the bulletin is told apart from one that is listed but not matched. The basketball
handicap line is matched by the same rules and counted apart. Nothing here writes to forecasts or
snapshots.
"""
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .football.data import key as football_key
from .odds import MARKET_BLEND_MODEL_WEIGHT, market_blend
from .quality import timestamp
from .takim_ad import aday_adlari, anahtar
from .veri.iddaa import FOOTBALL_LEAGUES, LEAGUES, key

# In the archive to 22 December 2026 the start times of matched games were equal except for one
# 5-minute and one 65-minute difference. The tolerance admits small corrections, not rescheduling.
START_TOLERANCE = pd.Timedelta(minutes=15)
# The same two teams listed this close, but outside the tolerance: reported, never matched.
START_REPORT_WINDOW = pd.Timedelta(hours=36)
# Statuses of a game the bulletin lists (unresolved_team: possibly lists). The others are absent.
IN_BULLETIN = frozenset(('matched', 'no_pre_tipoff_capture', 'no_price', 'incomplete_price', 'ambiguous_event',
                         'unresolved_team', 'start_time_differs'))
RECENT_DAYS = 14
PRICES = {'basketball': ('moneyline', ('home_odds', 'away_odds')),
          'football': ('three_way', ('home_odds', 'draw_odds', 'away_odds'))}

# Bulletin spellings by ledger code. Each was read from an archived bulletin and checked
# against the frozen fixtures at the same start time. takim_ad.py stays unchanged because
# it is part of the frozen prediction source.
BASKETBALL_ALIASES = {
    'NBA': {'GSW': ['Golden State'], 'LAC': ['LA Clippers'], 'LAL': ['LA Lakers'], 'NOP': ['New Orleans'],
            'NYK': ['New York'], 'OKC': ['Oklahoma'], 'SAS': ['San Antonio']},
    'E': {'ASV': ['Asvel Villeurbanne'], 'DUB': ['BC Dubai'], 'HTA': ['Hap Tel Aviv'], 'RED': ['Kızıl Yıldız'],
          'PAM': ['Valencia Basket'], 'VIR': ['Virtus Bologna'], 'ZAL': ['Zalgiris Kaunas']},
    'ABA': {'ABA_DUB': ['BC Dubai'], 'ABA_MEG': ['BC Mega Bemax'], 'ABA_SBR': ['BK Inter Bratislava'],
            'ABA_BOR': ['Borac Cacak'], 'ABA_BUD': ['Buducnost'], 'ABA_CIB': ['Cibona Zagreb'],
            'ABA_FMP': ['Fmp Beograd'], 'ABA_ILI': ['KD Ilirija'], 'ABA_BOS': ['KK Bosna Royal Sarajevo'],
            'ABA_IGO': ['KK Igokea Aleksandrovac'], 'ABA_SIR': ['KK Siroki'], 'ABA_ZAD': ['KK Zadar'],
            'ABA_KRK': ['Kk Krka'], 'ABA_CZV': ['Kızıl Yıldız'], 'ABA_COL': ['Olimp Ljubljana'],
            'ABA_PAR': ['Partizan'], 'ABA_SPA': ['Spartak Subotica']},
    'KBL': {'KBL_64': ['Daegu Pegasus'], 'KBL_66': ['Goyang Orions'], 'KBL_60': ['KCC Egis'],
            'KBL_50': ['LG Sakers'], 'KBL_10': ['Mobis Phoebus'], 'KBL_35': ['Samsung Thunders']},
    'PBA_GOV': {'PBA_432': ['Barangay Gin'], 'PBA_1241': ['Hotshots Pambansang'], 'PBA_1644': ['Road Warriors'],
                'PBA_937': ['San Miguel'], 'PBA_431': ['Tropang Giga']},
    'TR_BSL': {'TR_BSL_95': ['Bordo Basketbol'], 'TR_BSL_84': ['Denizli Basket'], 'TR_BSL_86': ['Körfez Basket'],
               'TR_BSL_81': ['Petkim Spor']},
    'UKR': {'UKR_4704541': ['BC Khmelnytskyi'], 'UKR_4638193': ['Niko-Basket-TSOP Mykolaiv'],
            'UKR_4680419': ['Kyiv-Basket']},
    'ARG_LNB': {'ARG_LNB_PLATENSE': ['CA Platense'], 'ARG_LNB_SAN_LORENZO': ['CA San Lorenzo De Almagro'],
                'ARG_LNB_FERRO': ['Ferro Carril'], 'ARG_LNB_GIMNASIA': ['Gimnasia De'],
                'ARG_LNB_INSTITUTO': ['Instituto At'], 'ARG_LNB_LA_UNION': ['La Union For'],
                'ARG_LNB_PENAROL': ['Penarol Mar'], 'ARG_LNB_QUIMSA': ['Quimsa Santi'],
                'ARG_LNB_REGATAS': ['Regatas Cor']},
    'FEC': {'FEC_551': ['AEK Larnaca'], 'FEC_89375': ['AO Mykonoy'], 'FEC_8015': ['BC Kalev'],
            'FEC_396': ['BC Oostende'], 'FEC_2710': ['BC Tartu'], 'FEC_57798': ['BK Levicki Patrioti'],
            'FEC_66578': ['Basquet Girona'], 'FEC_698': ['Bnt Fribourg'], 'FEC_670': ['CS Dinamo Bucuresti'],
            'FEC_9118': ['CSM Oradea'], 'FEC_68210': ['Denizli Basket'], 'FEC_64933': ['Dziki Warshawa'],
            'FEC_57936': ['Geneve Lions'], 'FEC_96069': ['Gladiators Trier'], 'FEC_307': ['Iraklis 2022'],
            'FEC_66963': ['KB Bashkimi'], 'FEC_59546': ['KB Trepca'], 'FEC_788': ['KK MZT Skopje'],
            'FEC_258': ['KK Split'], 'FEC_729': ['Keravnos'], 'FEC_58478': ['Kolossos Rhodes'],
            'FEC_72935': ['Lokomotiv Plovdiv 1926'], 'FEC_57868': ['Promitheas'], 'FEC_9123': ['Rilski'],
            'FEC_537': ['Szolnoki Olaj Kk'], 'FEC_66528': ['Wilki Morskie Szczecin'], 'FEC_10098': ['Wurzburg'],
            'FEC_10024': ['Zielona Gora'], 'FEC_96135': ['Absheron BC'], 'FEC_59793': ['Körfez Basket'],
            'FEC_8787': ['Universitate']},
    'ECW': {'ECW_8235': ['AEL'], 'ECW_8365': ['AZS Ajp Gorzow Wiel.'], 'ECW_65990': ['AZS Poznan'],
            'ECW_66544': ['Alba Berlin'], 'ECW_313': ['BC Namur Capitale'], 'ECW_892': ['BK Zabiny Brno'],
            'ECW_65469': ['Beşiktaş'], 'ECW_58413': ['CSU Cluj-Napoca'], 'ECW_85119': ['Castelnuovo Scrivia'],
            'ECW_85957': ['Cb Jairis'], 'ECW_58257': ['Charnay Basket'], 'ECW_82422': ['Chartres'],
            'ECW_3883': ['Dvtk Miskolc'], 'ECW_4106': ['ESB Villeneuve'], 'ECW_9488': ['Elfic Fribourg'],
            'ECW_65468': ['Elitzur Ramla'], 'ECW_66458': ['HBA-Marsky'], 'ECW_891': ['KP Brno'],
            'ECW_58258': ['Landerneau Bretagne'], 'ECW_8232': ['Lattes Montp'], 'ECW_8904': ['Maccabi Ashdod'],
            'ECW_59671': ['Magnolia Basket'], 'ECW_76420': ['Mgs Panseraikos'],
            'ECW_65639': ['Mithra Castors Braine'], 'ECW_813': ['Montana 2003'], 'ECW_65629': ['Nyon Basket'],
            'ECW_65519': ['Olympiacos'], 'ECW_65509': ['Panathinaikos BC'], 'ECW_58428': ['Panathlitikos SF Sy.'],
            'ECW_8008': ['Perfumerias Avenida'], 'ECW_65795': ['Porta XI Ensino'], 'ECW_65571': ['Reyer Venezia'],
            'ECW_2760': ['Saarlouis Royals'], 'ECW_9315': ['San Giovanni'], 'ECW_2827': ['Sleza Wroclaw'],
            'ECW_9985': ['Stars Keltern'], 'ECW_58145': ['Univ. de Ferrol'], 'ECW_58477': ['ZKK Celje'],
            'ECW_70406': ['ZKK Student']},
    # Checked against fixtures at the same start time by scripts/audit_japan_aliases.py.
    'JP_B1': {'JP_sm': ['Aisin Seahorses Mikawa'], 'JP_an': ['Akita Northern Happinets'], 'JP_ac': ['Altiri Chiba'],
              'JP_at': ['Alvark Tokyo'], 'JP_kb': ['Brave Thunders Kawasaki'], 'JP_cj': ['Chiba Jets'],
              'JP_dd': ['Diamond Dolphins'], 'JP_gc': ['Gunma Crane'], 'JP_hd': ['Hiroshima Dr'],
              'JP_ir': ['Ibaraki Rob'], 'JP_kh': ['Kyoto Hannarizu'], 'JP_lh': ['Levanga Hokkaido'],
              'JP_ns': ['Nishinomiya'], 'JP_rg': ['R.G.K.Okinaw'], 'JP_sg': ['Saga Ballooners'],
              'JP_sn': ['San-En Neophoenix'], 'JP_se': ['Sendai 89ers'], 'JP_ss': ['Sh. Susanoo'],
              'JP_bw': ['Shinsh Brave'], 'JP_tg': ['Toyama Grous'], 'JP_ub': ['Utsunomiya Brex'],
              'JP_yb': ['Yokohama B Corsairs'], 'JP_ls': ['Shiga Lake Stars'], 'JP_nv': ['Nagasaki Velca'],
              'JP_oe': ['Osaka Evessa'], 'JP_sr': ['SUN Rockers Shibuya']},
    'JP_B2': {'JP_aw': ['Aomori Watts'], 'JP_bn': ['Bambitious'], 'JP_eo': ['Ehime O.V.'], 'JP_ff': ['Fukushima'],
              'JP_gs': ['Gifu Swoops'], 'JP_ib': ['Iwate Big Bulls'], 'JP_fa': ['Kagawa F.A.'],
              'JP_rk': ['Kagoshima Rebnise'], 'JP_ks': ['Kanazawa Sa'], 'JP_ka': ['Koshigaya Alphas'],
              'JP_kv': ['Kumamoto Vor'], 'JP_na': ['N. Albirex'], 'JP_sb': ['Saitama Broncos'],
              'JP_td': ['Tachikawa Dice'], 'JP_gb': ['Tokushima Gambarous'], 'JP_ex': ['Tokyo Excellence'],
              'JP_to': ['Tryhoop Okayama'], 'JP_vs': ['Veltex Shizuoka'], 'JP_ez': ['Erth Tokyo Z'],
              'JP_fb': ['Fukui Blowwinds'], 'JP_fe': ['Fighting Eag'], 'JP_hb': ['Tokyo Hac'],
              'JP_rf': ['Rizing Fukuoka BB'], 'JP_tu': ['Tokyo United'], 'JP_yw': ['Yamagata Wyverns']},
}
# Football club-form words and founding years carry no identity within one division.
CLUB_FORMS = frozenset('ac acf afc aj as bc ca cd cf cfc cs fc fk gd ogc osc rc rcd sc sco sfk sk ss ssc sv ud us'
                       .split())
# Keyed by football.data.key. Seen in the live bulletin: Sporting Lizbon, A. de Viseu and Başakşehir.
# The bulletin listed almost no league football when this was written, so the rest are ordinary
# short or Turkish club names not yet confirmed there. Unmatched names are listed in the summary.
FOOTBALL_ALIASES = {
    'PT1': {'sporting clube de portugal': ['Sporting Lizbon', 'Sporting Lisbon'], 'academico de viseu fc': ['A. de Viseu'],
            'vitoria guimaraes': ['Guimaraes', 'V. Guimaraes']},
    'TR1': {'istanbul basaksehir': ['Başakşehir'], 'bb erzurumspor': ['Erzurumspor'], 'caykur rizespor': ['Rizespor'],
            'gaziantep fk': ['Gaziantep'], 'amed': ['Amedspor']},
    'EN1': {'brighton & hove albion fc': ['Brighton'], 'manchester city fc': ['Man. City', 'M. City'],
            'manchester united fc': ['Man. United', 'Manchester Utd', 'M. United'], 'newcastle united fc': ['Newcastle'],
            'nottingham forest fc': ['Nottingham'], 'tottenham hotspur fc': ['Tottenham'], 'leeds united fc': ['Leeds'],
            'coventry city fc': ['Coventry'], 'hull city afc': ['Hull'], 'ipswich town fc': ['Ipswich']},
    'EN2': {'west ham united fc': ['West Ham'], 'wolverhampton wanderers fc': ['Wolverhampton', 'Wolves'],
            'west bromwich albion fc': ['West Brom', 'West Bromwich'], 'queens park rangers fc': ['QPR'],
            'sheffield united fc': ['Sheffield Utd'], 'preston north end fc': ['Preston'], 'norwich city fc': ['Norwich'],
            'birmingham city fc': ['Birmingham'], 'blackburn rovers fc': ['Blackburn'], 'bolton wanderers fc': ['Bolton'],
            'cardiff city fc': ['Cardiff'], 'charlton athletic fc': ['Charlton'], 'derby county fc': ['Derby'],
            'lincoln city fc': ['Lincoln'], 'stoke city fc': ['Stoke'], 'swansea city afc': ['Swansea']},
    'DE1': {'fc bayern munchen': ['Bayern Münih'], 'borussia dortmund': ['Dortmund'], 'eintracht frankfurt': ['Frankfurt'],
            'borussia monchengladbach': ['Mönchengladbach', "B. M'gladbach"], 'bayer 04 leverkusen': ['Leverkusen'],
            'vfb stuttgart': ['Stuttgart'], 'rb leipzig': ['Leipzig']},
    'ES1': {'club atletico de madrid': ['Atl. Madrid'], 'athletic club': ['Athletic Bilbao'],
            'rc deportivo la coruna': ['Deportivo La Coruna'], 'real betis balompie': ['Betis']},
    'FR1': {'paris saint-germain fc': ['PSG', 'Paris SG'], 'stade rennais fc 1901': ['Rennes'],
            'olympique de marseille': ['Marsilya']},
    'IT1': {'fc internazionale milano': ['Inter']},
    'NL1': {'afc ajax': ['Ajax'], 'feyenoord rotterdam': ['Feyenoord'], 'sc cambuur-leeuwarden': ['Cambuur'],
            'nec': ['Nijmegen'], 'fc twente \'65': ['Twente Enschede']},
}


@dataclass(frozen=True)
class Quote:
    """The latest pre-tipoff price found for one frozen fixture."""
    prices: tuple[float, ...]
    captured_at: pd.Timestamp
    age_minutes: float
    bulletin_event_id: str

    def probabilities(self):
        implied = 1 / np.array(self.prices)
        return tuple((implied / implied.sum()).tolist())


def fixed_blend(model, market):
    """Blend with the 10% model weight fixed in odds.py before any live comparison.

    Two classes use odds.market_blend. Three classes use the same rule in its general form,
    a normalized weighted geometric mean (log pool), with the same weight and clipping.
    The weight was measured on NBA closing odds only; it is not validated for football.
    """
    if len(model) == 2:
        home = market_blend(model[0], market[0])
        return home, 1 - home
    clipped = np.clip([model, market], 1e-4, 1 - 1e-4)
    pooled = np.exp(MARKET_BLEND_MODEL_WEIGHT * np.log(clipped[0])
                    + (1 - MARKET_BLEND_MODEL_WEIGHT) * np.log(clipped[1]))
    return tuple((pooled / pooled.sum()).tolist())


def _football_name(value):
    words = anahtar(football_key(str(value))).split()
    kept = [word for word in words if word not in CLUB_FORMS and not word.isdigit()]
    return ' '.join(kept or words)


def _main_line(event):
    """The handicap line added to the home score, exactly as the collector stored it first.

    The collector keeps only the full-game handicap market. A missing or malformed line is None
    and never makes the snapshot unreadable, so the winner-price join is unaffected.
    """
    try:
        line = float(event['handicaps'][0]['home_line'])
    except (IndexError, KeyError, TypeError, ValueError):
        return None
    return line if np.isfinite(line) else None


def _basketball_name(value, league):
    # The bulletin marks women's teams with a trailing (K).
    return anahtar(re.sub(r'\(K\)\s*$', '', str(value)) if league == 'ECW' else value)


class MarketBook:
    """Archived quotes for one sport, matched to fixtures on request."""

    def __init__(self, sport, snapshots, fixtures):
        self.sport = sport
        self.names = self._team_names(fixtures)
        self.events = defaultdict(list)
        self.counts = defaultdict(Counter)
        self.line_counts = Counter()
        self.ages = []
        self.log = []
        self.first_capture = None
        self.unresolved = defaultdict(set)
        self.skipped_snapshots = 0
        for snapshot in snapshots:
            try:
                rows = list(self._rows(snapshot))
            except (KeyError, TypeError, ValueError, AttributeError):
                self.skipped_snapshots += 1
                continue
            for row in rows:
                self.events[row['league']].append(row)

    def _name(self, league, value):
        return _football_name(value) if self.sport == 'football' else _basketball_name(value, league)

    def _team_names(self, fixtures):
        """Map league and normalized name to every code that claims it; two claims are ambiguous."""
        codes = defaultdict(lambda: defaultdict(set))
        for fixture in fixtures:
            provider = fixture.get('independent_fixture') or {}
            for side in ('home', 'away'):
                names = codes[fixture['league']][fixture[side]]
                names.update(value for value in (fixture.get(f'{side}_name'), provider.get(f'{side}_name')) if value)
        result = {}
        aliases = FOOTBALL_ALIASES if self.sport == 'football' else BASKETBALL_ALIASES
        for league, teams in codes.items():
            known = aday_adlari(league, teams) if self.sport == 'basketball' else {}
            lookup = result[league] = defaultdict(set)
            for code, names in teams.items():
                for value in names | {code} | set(known.get(code, ())) | set(aliases.get(league, {}).get(code, ())):
                    normalized = self._name(league, value)
                    if normalized:
                        lookup[normalized].add(code)
        return result

    def _resolve(self, league, value):
        matches = self.names[league].get(self._name(league, value), ())
        return next(iter(matches)) if len(matches) == 1 else None

    def _rows(self, snapshot):
        captured = timestamp(snapshot['captured_at_utc'])
        if self.first_capture is None or captured < self.first_capture:
            self.first_capture = captured
        field, sides = PRICES[self.sport]
        leagues = FOOTBALL_LEAGUES if self.sport == 'football' else LEAGUES
        for event in snapshot['events']:
            # Recomputed from the published name: older snapshots predate some league spellings.
            league = leagues.get(key(event['league_name']))
            if league not in self.names:
                continue
            quote = event.get(field)
            prices = tuple(float(quote[side]) for side in sides) if quote else None
            if prices and not all(np.isfinite(price) and price > 1 for price in prices):
                prices = None
            yield dict(league=league, event_id=str(event['event_id']), start=timestamp(event['start_utc']),
                       captured=captured, prices=prices, incomplete=bool(event.get('incomplete_price')),
                       line=_main_line(event) if self.sport == 'basketball' else None,
                       names=(event['home'], event['away']),
                       teams=tuple(self._resolve(league, event[side]) for side in ('home', 'away')))

    def _find(self, fixture, start, field='prices'):
        wanted = (fixture['home'], fixture['away'])
        near = [row for row in self.events.get(fixture['league'], ())
                if abs(row['start'] - start) <= START_TOLERANCE]
        same = [row for row in near if row['teams'] == wanted]
        if not same:
            # An unresolved name can only belong to this fixture if the other side does not contradict it.
            partial = [row for row in near if None in row['teams']
                       and all(team in (None, code) for team, code in zip(row['teams'], wanted))]
            for row in partial:
                self.unresolved[fixture['league']].update(
                    name for name, team in zip(row['names'], row['teams']) if team is None)
            if partial:
                return None, 'unresolved_team'
            return None, self._absence(fixture['league'], wanted, start)
        before = [row for row in same if row['captured'] < min(start, row['start'])]
        if not before:
            return None, 'no_pre_tipoff_capture'
        priced = [row for row in before if row[field] is not None]
        if not priced:
            if field == 'line':
                return None, 'no_line'
            return None, 'incomplete_price' if any(row['incomplete'] for row in before) else 'no_price'
        captured = max(row['captured'] for row in priced)
        latest = [row for row in priced if row['captured'] == captured]
        if len({(row['event_id'], row[field]) for row in latest}) > 1:
            return None, 'ambiguous_event'
        row = latest[0]
        if field == 'line':
            return row['line'], 'matched'
        return Quote(row['prices'], captured, (start - captured).total_seconds() / 60, row['event_id']), 'matched'

    def _absence(self, league, wanted, start):
        """Why no listed event is this fixture, using only captures before its start."""
        rows = [row for row in self.events.get(league, ()) if row['captured'] < start]
        if any(row['teams'] == wanted and abs(row['start'] - start) <= START_REPORT_WINDOW
               and row['captured'] < row['start'] for row in rows):
            return 'start_time_differs'
        if self.first_capture is None or start <= self.first_capture:
            return 'no_capture_before_start'
        return 'no_bulletin_event' if rows else 'league_not_in_bulletin'

    def quote(self, fixture, start):
        """Return the latest eligible Quote for a frozen fixture, or None, and count the outcome."""
        found, status = self._find(fixture, start)
        self.counts[fixture['league']][status] += 1
        self.log.append((fixture['league'], start, status))
        if found:
            self.ages.append(found.age_minutes)
        return found

    def line(self, fixture, start):
        """Return the latest eligible home handicap line for a frozen fixture, or None.

        Same matching as quote. Outcomes are counted apart, so the winner-price counts do not change.
        """
        found, status = self._find(fixture, start, 'line')
        self.line_counts[status] += 1
        return found

    def coverage(self):
        """Per league: requested games, those the bulletin lists, matches and reasons.

        The recent figures cover starts within RECENT_DAYS of the latest requested start, so that
        a new break is not hidden by the older totals.
        """
        since = max((start for _, start, _ in self.log), default=None)
        since = since and since - pd.Timedelta(days=RECENT_DAYS)

        def row(statuses):
            return dict(games=len(statuses), in_bulletin=sum(status in IN_BULLETIN for status in statuses),
                        matched=statuses.count('matched'))

        result = {}
        for league, counts in sorted(self.counts.items()):
            games = [(start, status) for name, start, status in self.log if name == league]
            result[league] = dict(row([status for _, status in games]),
                                  recent=row([status for start, status in games if start > since]),
                                  reasons={k: v for k, v in sorted(counts.items()) if k != 'matched'})
        return result

    def summary(self):
        total = Counter()
        for counts in self.counts.values():
            total.update(counts)
        return dict(
            total=dict(sorted(total.items())),
            by_league={league: dict(sorted(counts.items())) for league, counts in sorted(self.counts.items())},
            quote_age_minutes=(dict(median=float(np.median(self.ages)), maximum=float(max(self.ages)))
                               if self.ages else None),
            coverage=self.coverage(),
            unresolved_names={league: sorted(names) for league, names in sorted(self.unresolved.items())},
            skipped_snapshots=self.skipped_snapshots,
        )
