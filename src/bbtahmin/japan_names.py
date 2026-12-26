"""English club names for the Japanese B.League clubs in the 2026-27 games and fixtures.

Display only. Keys are the team codes in data/asia/JP_B1_teams.json and JP_B2_teams.json.
Japanese names are kept so a row's Japanese club name can be looked up. Names come from the
B.LEAGUE English club list (B.PREMIER) and the English Wikipedia B.League page (B.ONE).
"""

# team code -> (Japanese name in the 2026-27 schedule, English club name)
CLUBS = {
    "JP_ac": ("A千葉", "Altiri Chiba"),
    "JP_an": ("秋田", "Akita Northern Happinets"),
    "JP_at": ("A東京", "Alvark Tokyo"),
    "JP_aw": ("青森", "Aomori Wat's"),
    "JP_bn": ("奈良", "Bambitious Nara"),
    "JP_bw": ("信州", "Shinshu Brave Warriors"),
    "JP_cj": ("千葉J", "Chiba Jets"),
    "JP_dd": ("名古屋D", "Nagoya Diamond Dolphins"),
    "JP_eo": ("愛媛", "Ehime Orange Vikings"),
    "JP_ex": ("横浜EX", "Yokohama Excellence"),
    "JP_ez": ("東京Z", "Earthfriends Tokyo Z"),
    "JP_fa": ("香川", "Kagawa Five Arrows"),
    "JP_fb": ("福井", "Fukui Blowinds"),
    "JP_fe": ("FE名古屋", "Fighting Eagles Nagoya"),
    "JP_ff": ("福島", "Fukushima Firebonds"),
    "JP_gb": ("徳島", "Tokushima Gambarous"),
    "JP_gc": ("群馬", "Gunma Crane Thunders"),
    "JP_gs": ("岐阜", "Gifu Swoops"),
    "JP_hb": ("八王子", "Tokyo Hachioji Bee Trains"),
    "JP_hd": ("広島", "Hiroshima Dragonflies"),
    "JP_ib": ("岩手", "Iwate Big Bulls"),
    "JP_ir": ("茨城", "Ibaraki Robots"),
    "JP_ka": ("越谷", "Koshigaya Alphas"),
    "JP_kb": ("川崎", "Kawasaki Brave Thunders"),
    "JP_kh": ("京都", "Kyoto Hannaryz"),
    "JP_ks": ("金沢", "Kanazawa Samuraiz"),
    "JP_kv": ("熊本", "Kumamoto Volters"),
    "JP_lh": ("北海道", "Levanga Hokkaido"),
    "JP_ls": ("滋賀", "Shiga Lakes"),
    "JP_na": ("新潟", "Niigata Albirex BB"),
    "JP_ns": ("神戸", "Kobe Storks"),
    "JP_nv": ("長崎", "Nagasaki Velca"),
    "JP_oe": ("大阪", "Osaka Evessa"),
    "JP_rf": ("福岡", "Rizing Zephyr Fukuoka"),
    "JP_rg": ("琉球", "Ryukyu Golden Kings"),
    "JP_rk": ("鹿児島", "Kagoshima Rebnise"),
    "JP_sb": ("埼玉", "Saitama Broncos"),
    "JP_se": ("仙台", "Sendai 89ers"),
    "JP_sg": ("佐賀", "Saga Ballooners"),
    "JP_sm": ("三河", "SeaHorses Mikawa"),
    "JP_sn": ("三遠", "San-en NeoPhoenix"),
    "JP_sr": ("東京SR", "Tokyo Sunrockers"),
    "JP_ss": ("島根", "Shimane Susanoo Magic"),
    "JP_td": ("立川", "Tachikawa Dice"),
    "JP_tg": ("富山", "Toyama Grouses"),
    "JP_to": ("岡山", "Tryhoop Okayama"),
    "JP_tu": ("東京U", "Tokyo United BC"),
    "JP_ub": ("宇都宮", "Utsunomiya Brex"),
    "JP_vs": ("静岡", "Veltex Shizuoka"),
    "JP_yb": ("横浜BC", "Yokohama B-Corsairs"),
    "JP_yw": ("山形", "Yamagata Wyverns"),
}

ENGLISH = {code: english for code, (_, english) in CLUBS.items()}
_BY_JAPANESE = {japanese: english for japanese, english in CLUBS.values()}


def english_name(japanese):
    """The English club name for a Japanese club name, or the name itself when none is known."""
    return _BY_JAPANESE.get(japanese, japanese)
