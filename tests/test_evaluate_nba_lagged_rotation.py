import pandas as pd

from scripts.evaluate_nba_lagged_rotation import lagged_features


def fixtures():
    games, players = [], []
    for i in range(1, 8):
        event = str(i)
        games.append(dict(mac_id=event, sezon="2025-26", ev="H", dep="A",
                          tarih_utc=pd.Timestamp(f"2026-01-{i:02d}T01:00:00Z")))
        for role in ("ev", "dep"):
            for j in range(5):
                players.append(dict(mac_id=event, rol=role, oyuncu_id=f"{role}{j}", dakika=48.))
    return pd.DataFrame(games), pd.DataFrame(players)


def test_same_day_minutes_cannot_change_features():
    games, players = fixtures()
    before = lagged_features(games, players)
    assert before.rotation_known.tolist() == [0, 0, 0, 0, 0, 1, 1]
    players.loc[(players.mac_id == "6") & (players.rol == "ev"), "oyuncu_id"] += "new"
    after = lagged_features(games, players)
    assert before.iloc[:6].equals(after.iloc[:6])
    assert after.iloc[6].rotation_overlap_diff < 0


def test_missing_prior_game_and_new_season_force_unknown():
    games, players = fixtures()
    players = players[~((players.mac_id == "5") & (players.rol == "ev"))]
    assert not lagged_features(games, players).rotation_known.any()
    games, players = fixtures()
    games.loc[games.mac_id == "6", "sezon"] = "2026-27"
    assert not lagged_features(games, players).iloc[5].rotation_known
