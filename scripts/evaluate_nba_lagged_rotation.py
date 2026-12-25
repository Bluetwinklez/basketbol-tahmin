"""Fixed chronological research protocol: lagged NBA roster continuity, no target participants."""
import argparse
import hashlib
import json
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.model import regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.tahmin import en_iyi_model, parametreler

SEASONS = ("2023-24", "2024-25", "2025-26")
WINDOW = 5
EXTRA = ["rotation_overlap_diff", "rotation_concentration_diff", "rotation_known"]


def share(rows):
    if rows.oyuncu_id.isna().any() or not np.isfinite(rows.dakika).all() or (rows.dakika < 0).any():
        return None
    valid = rows.loc[rows.dakika > 0]
    if valid.empty or valid.oyuncu_id.duplicated().any() or not np.isfinite(valid.dakika).all():
        return None
    total = float(valid.dakika.sum())
    if not 230 <= total <= 360:
        return None
    return {str(p): float(m) / total for p, m in zip(valid.oyuncu_id, valid.dakika, strict=True)}


def rotation(history):
    if len(history) != WINDOW or any(row is None for row in history):
        return None
    previous, latest = list(history)[:-1], history[-1]
    expected = defaultdict(float)
    average = defaultdict(float)
    for row in previous:
        for player, minutes in row.items():
            expected[player] += minutes / (WINDOW - 1)
    for row in history:
        for player, minutes in row.items():
            average[player] += minutes / WINDOW
    overlap = sum(min(minutes, latest.get(player, 0.)) for player, minutes in expected.items())
    concentration = sum(minutes ** 2 for minutes in average.values())
    return overlap, concentration


def lagged_features(games, players):
    """Emit every fixture before consuming any game box score of that UTC day."""
    if games.mac_id.duplicated().any() or players.duplicated(["mac_id", "rol", "oyuncu_id"]).any():
        raise ValueError("Duplicate game or player identity")
    if not players.rol.isin(("ev", "dep")).all():
        raise ValueError("Unknown player role")
    shares = {(event, role): share(rows) for (event, role), rows in players.groupby(["mac_id", "rol"])}
    history = defaultdict(lambda: deque(maxlen=WINDOW))
    output = []
    ordered = games.sort_values(["tarih_utc", "mac_id"])
    for _, batch in ordered.groupby(ordered.tarih_utc.dt.floor("D")):
        today = list(batch.itertuples())
        for game in today:
            home, away = [rotation(history[game.sezon, team]) for team in (game.ev, game.dep)]
            known = home is not None and away is not None
            output.append(dict(mac_id=game.mac_id, rotation_known=float(known),
                               rotation_overlap_diff=home[0]-away[0] if known else 0.,
                               rotation_concentration_diff=home[1]-away[1] if known else 0.))
        for game in today:
            for team, role in ((game.ev, "ev"), (game.dep, "dep")):
                history[game.sezon, team].append(shares.get((game.mac_id, role)))
    return pd.DataFrame(output).set_index("mac_id").loc[games.mac_id].reset_index()


def fit_fold(games, rotation_frame, season):
    """Same score-model variant, prior-season validation, identical fixture cohort."""
    if en_iyi_model("NBA", sezon=season) != "skor":
        raise ValueError("Production choice is not the preregistered score model")
    elo, alpha = parametreler("NBA", sezon=season)
    data = games[games.sezon <= season].reset_index(drop=True)
    x = build_features(data, k=elo["k"], advantage=elo["home_advantage"], shrink=elo["shrink"],
                       alpha=alpha, mov=True)
    features = rotation_frame.set_index("mac_id").loc[data.mac_id].reset_index(drop=True)
    if not x.mac_id.equals(data.mac_id):
        raise ValueError("Game/feature order differs")
    x = pd.concat([x, features], axis=1)
    margin = (data.ev_skor-data.dep_skor).to_numpy(float)
    validation_season = sorted(s for s in data.sezon.unique() if s < season)[-1]
    train = (data.sezon < validation_season).to_numpy()
    validation = (data.sezon == validation_season).to_numpy()
    test = (data.sezon == season).to_numpy()
    if not data.loc[train | validation, "tarih_utc"].max() < data.loc[test, "tarih_utc"].min():
        raise ValueError("Training/validation date overlaps test")
    columns = select_columns(x, margin, train, validation, list(FEATURES))
    probs, fits = {}, {}
    for arm, cols in (("base", columns), ("rotation", [*columns, *EXTRA])):
        prediction, details = regression(x, margin, train, validation, test, cols)
        probs[arm] = norm.cdf(prediction / max(details["residual_sigma"], 1e-6))
        fits[arm] = dict(columns=cols, alpha=details["alpha"], residual_sigma=details["residual_sigma"])
    known = x.loc[test, "rotation_known"].to_numpy(bool)
    probs["rotation"][~known] = probs["base"][~known]  # retain every game and unchanged fallback
    rows = []
    for index, game in enumerate(data.loc[test].itertuples()):
        rows.append(dict(event_id=game.mac_id, day=game.tarih_utc.tz_convert("America/New_York").date().isoformat(),
                         season=season, y=int(game.ev_skor < game.dep_skor), known=bool(known[index]),
                         base=float(probs["base"][index]), rotation=float(probs["rotation"][index])))
    return rows, fits


def summarize(rows):
    y = [r["y"] for r in rows]
    arms, records = {}, []
    for arm in ("base", "rotation"):
        p = [[r[arm], 1-r[arm]] for r in rows]
        m = metrics(y, p)["all"]
        arms[arm] = dict(m, correct=round(m["accuracy"]*len(rows)), brier_one_probability=m["brier"]/2)
        records.extend(dict(event_id=r["event_id"], day=r["day"], y=r["y"], variant=arm, p=q)
                       for r, q in zip(rows, p, strict=True))
    changes = paired(records, "base", "rotation", replicates=5000)["changes"]
    return dict(games=len(rows), known=sum(r["known"] for r in rows), arms=arms, changes=changes,
                changed_picks=sum((r["base"] >= .5) != (r["rotation"] >= .5) for r in rows))


def run():
    games = pd.read_parquet("data/maclar.parquet")
    games = games[(games.lig == "NBA") & (games.ev_skor > 0) & (games.dep_skor > 0)
                  & (games.sezon <= SEASONS[-1])].sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    if (games.ev_skor == games.dep_skor).any():
        raise ValueError("NBA final cannot be tied")
    players = pd.read_parquet("data/nba_oyuncu_mac.parquet")
    players = players[players.mac_id.isin(games.mac_id)]
    features = lagged_features(games, players)
    rows, fits = [], {}
    for season in SEASONS:
        fold, fits[season] = fit_fold(games, features, season)
        rows.extend(fold)
    result = summarize(rows)
    return dict(spec="nba-lagged-rotation-research-v1", seasons=list(SEASONS),
                data_sha256={p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
                             for p in ("data/maclar.parquet", "data/nba_oyuncu_mac.parquet")},
                pooled=result, by_season={s: summarize([r for r in rows if r["season"] == s]) for s in SEASONS},
                fits=fits, model_changed=False, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf8") as file:
        json.dump(run(), file, indent=2, allow_nan=False)
