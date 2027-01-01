"""Check Japanese bulletin spellings against archived fixtures and frozen forecasts."""
import json
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / 'data'
LEAGUES = {'Japonya B.Ligi': 'JP_B1', 'Japonya B2.Ligi': 'JP_B2'}
CANDIDATES = {
    'JP_B1': {
        'JP_sm': ['Aisin Seahorses Mikawa'],
        'JP_an': ['Akita Northern Happinets'],
        'JP_ac': ['Altiri Chiba'],
        'JP_at': ['Alvark Tokyo'],
        'JP_kb': ['Brave Thunders Kawasaki'],
        'JP_cj': ['Chiba Jets'],
        'JP_dd': ['Diamond Dolphins'],
        'JP_gc': ['Gunma Crane'],
        'JP_hd': ['Hiroshima Dr'],
        'JP_ir': ['Ibaraki Rob'],
        'JP_kh': ['Kyoto Hannarizu'],
        'JP_lh': ['Levanga Hokkaido'],
        'JP_ns': ['Nishinomiya'],
        'JP_rg': ['R.G.K.Okinaw'],
        'JP_sg': ['Saga Ballooners'],
        'JP_sn': ['San-En Neophoenix'],
        'JP_se': ['Sendai 89ers'],
        'JP_ss': ['Sh. Susanoo'],
        'JP_bw': ['Shinsh Brave'],
        'JP_tg': ['Toyama Grous'],
        'JP_ub': ['Utsunomiya Brex'],
        'JP_yb': ['Yokohama B Corsairs'],
        'JP_ls': ['Shiga Lake Stars'],
        'JP_nv': ['Nagasaki Velca'],
        'JP_oe': ['Osaka Evessa'],
        'JP_sr': ['SUN Rockers Shibuya'],
    },
    'JP_B2': {
        'JP_aw': ['Aomori Watts'],
        'JP_bn': ['Bambitious'],
        'JP_eo': ['Ehime O.V.'],
        'JP_ff': ['Fukushima'],
        'JP_gs': ['Gifu Swoops'],
        'JP_ib': ['Iwate Big Bulls'],
        'JP_fa': ['Kagawa F.A.'],
        'JP_rk': ['Kagoshima Rebnise'],
        'JP_ks': ['Kanazawa Sa'],
        'JP_ka': ['Koshigaya Alphas'],
        'JP_kv': ['Kumamoto Vor'],
        'JP_na': ['N. Albirex'],
        'JP_sb': ['Saitama Broncos'],
        'JP_td': ['Tachikawa Dice'],
        'JP_gb': ['Tokushima Gambarous'],
        'JP_ex': ['Tokyo Excellence'],
        'JP_to': ['Tryhoop Okayama'],
        'JP_vs': ['Veltex Shizuoka'],
        'JP_ez': ['Erth Tokyo Z'],
        'JP_fb': ['Fukui Blowwinds'],
        'JP_fe': ['Fighting Eag'],
        'JP_hb': ['Tokyo Hac'],
        'JP_rf': ['Rizing Fukuoka BB'],
        'JP_tu': ['Tokyo United'],
        'JP_yw': ['Yamagata Wyverns'],
    },
}


def fixtures():
    pairs = defaultdict(set)
    for league in CANDIDATES:
        rows = pd.read_parquet(DATA / 'asia' / f'{league}_fixtures.parquet',
                               columns=['tarih_utc', 'ev', 'dep'])
        for start, home, away in rows.itertuples(index=False, name=None):
            pairs[league, start].add((home, away))
    for path in (DATA / 'basketball_ledger/forecasts').glob('*.json'):
        for record in json.loads(path.read_bytes())['forecasts']:
            game = record['fixture']
            if game['league'] in CANDIDATES:
                pairs[game['league'], pd.Timestamp(game['start_utc'])].add((game['home'], game['away']))
    return pairs


def main():
    pairs = fixtures()
    games = set()
    for path in (DATA / 'observations/odds').rglob('*.json'):
        for event in json.loads(path.read_bytes())['events']:
            league = LEAGUES.get(event['league_name'])
            if league:
                games.add((league, pd.Timestamp(event['start_utc']), event['home'], event['away']))
    for league, candidates in CANDIDATES.items():
        codes = {name: code for code, names in candidates.items() for name in names}
        counts = defaultdict(Counter)
        for division, start, home, away in games:
            if division != league:
                continue
            teams = (codes.get(home), codes.get(away))
            at_start = pairs.get((league, start), set())
            for name, code in zip((home, away), teams):
                counts[name]['checked'] += 1
                counts[name]['confirmed'] += teams in at_start
                counts[name]['contradictions'] += None not in teams and any(
                    code in pair and pair != teams for pair in at_start)
        print(league, 'checked confirmed contradictions')
        for name, code in codes.items():
            row = counts[name]
            print(code, name, row['checked'], row['confirmed'], row['contradictions'])
        print('Unresolved:', sorted(counts.keys() - codes.keys()))


if __name__ == '__main__':
    main()
