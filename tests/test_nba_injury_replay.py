import pandas as pd
import pytest

from bbtahmin.eksik_ozellik import DUZENLI_DK, eksik_ozellikleri
from scripts.evaluate_nba_injury_replay import (cover, listed, name_index, pregame_report,
                                                report_player, roster_state)

TIP = pd.Timestamp("2026-11-05T00:30:00Z")  # 4 November in New York


def game(**changes):
    values = dict(mac_id="g", sezon="2026-27", tarih_utc=TIP, ev="DAL", dep="BOS", ev_skor=100, dep_skor=90)
    return pd.DataFrame([values | changes])


def report(captured, player="Doncic,Luka", status="Out", published=None, day="2026-11-04", team="DAL"):
    captured = pd.Timestamp(captured)
    published = pd.Timestamp(published) if published else captured - pd.Timedelta(minutes=5)
    return dict(published_at_utc=published.isoformat(), captured_at_utc=captured.isoformat(),
                records=[dict(mac="BOS@DAL", takim=team, oyuncu=player, durum=status, neden="", game_date=day)])


def find(*reports):
    return pregame_report(reports, next(game().itertuples(index=False)))


@pytest.fixture
def index():
    return name_index(pd.DataFrame([
        (1, "Luka Dončić"), (2, "Bobby Portis"), (3, "Hansen Yang"), (4, "Gary Trent Jr."),
        (5, "Sam Same"), (6, "Sam Same"), (7, "Chris Cenac Jr.")], columns=["oyuncu_id", "ad"]))


def test_report_captured_after_tipoff_is_never_used():
    assert not find(report("2026-11-05T00:30:01Z"))["known"]
    before = find(report("2026-11-04T20:00:00Z", "Early,Al"), report("2026-11-05T00:31:00Z", "Late,Bo"))
    assert [r["oyuncu"] for r in before["players"]] == ["Early,Al"]


def test_capture_time_decides_even_when_publication_was_earlier():
    assert not find(report("2026-11-05T00:40:00Z", published="2026-11-05T00:15:00Z"))["known"]


def test_report_captured_exactly_at_tipoff_is_not_pregame():
    assert not find(report("2026-11-05T00:30:00Z"))["known"]
    assert find(report("2026-11-05T00:29:59Z"))["known"]


def test_latest_pregame_report_wins_and_other_dates_do_not_match():
    chosen = find(report("2026-11-04T23:00:00Z", "New,Al"), report("2026-11-04T15:00:00Z", "Old,Bo"))
    assert [r["oyuncu"] for r in chosen["players"]] == ["New,Al"]
    assert not find(report("2026-11-04T23:00:00Z", day="2026-11-05"))["known"]
    assert not find(report("2026-11-02T23:00:00Z"))["known"]  # older than 48 hours


def test_uncovered_games_are_listed(index):
    covered, uncovered = cover(game(), [report("2026-11-05T01:00:00Z")], index)
    assert covered == {} and uncovered == ["g"]
    covered, uncovered = cover(game(), [report("2026-11-04T18:30:00Z")], index)
    assert uncovered == [] and covered["g"]["absent"] == {"DAL": {1}, "BOS": set()}
    assert covered["g"]["lead"] == 6 and covered["g"]["day"] == "2026-11-04" and not covered["g"]["both"]


@pytest.mark.parametrize("name,expected", [
    ("Doncic,Luka", 1), ("PortisJr.,Bobby", 2), ("Yang,Hansen", 3), ("Hansen,Yang", 3),
    ("TrentJr.,Gary", 4), ("CenacJr.,Christopher", 7), ("Same,Sam", None), ("Nobody,New", None)])
def test_name_matching(index, name, expected):
    assert report_player(name, index) == expected


def test_only_out_counts_as_absent(index):
    rows = [report(TIP, status=s)["records"][0] for s in ("Doubtful", "Questionable", "Probable", "Available")]
    assert listed(rows, "DAL", index) == (set(), [])
    assert listed(report(TIP)["records"], "DAL", index) == ({1}, [])
    assert listed(report(TIP)["records"], "BOS", index) == (set(), [])
    assert listed(report(TIP, "Nobody,New")["records"], "DAL", index) == (set(), ["Nobody,New"])


def test_roster_state_matches_feature_module():
    teams, rows, games = "ABC", [], []
    for i in range(24):
        home, away = teams[i % 3], teams[(i + 1) % 3]
        games.append(dict(mac_id=f"m{i:02}", sezon="2025-26" if i < 12 else "2026-27", ev=home, dep=away,
                          tarih_utc=pd.Timestamp("2025-11-01T20:00Z") + pd.Timedelta(days=i * 15),
                          ev_skor=100, dep_skor=90))
        for role, team in (("ev", home), ("dep", away)):
            for j in range(5):
                if (i + j) % 4 == 0:
                    continue
                # Player A0 is traded to C halfway through the second season.
                side = "A0" if team == "C" and i > 18 and j == 0 else f"{team}{j}"
                if team == "A" and i > 18 and j == 0:
                    continue
                rows.append(dict(mac_id=f"m{i:02}", rol=role, oyuncu_id=side, dakika=36. - 5 * j, pm=float(j)))
    games, players = pd.DataFrame(games), pd.DataFrame(rows)
    feature = eksik_ozellikleri(games, players).set_index("mac_id").eksik_dk_top
    state = roster_state(games, players, set(games.mac_id))
    present = players.groupby(["mac_id", "rol"]).oyuncu_id.agg(set)
    for g in games.itertuples():
        missing = sum(m for team, role in ((g.ev, "ev"), (g.dep, "dep"))
                      for p, m in state[g.mac_id][team][0].items()
                      if m >= DUZENLI_DK and p not in present[(g.mac_id, role)])
        assert missing / 48 == pytest.approx(feature[g.mac_id])
    assert feature.max() > 0
