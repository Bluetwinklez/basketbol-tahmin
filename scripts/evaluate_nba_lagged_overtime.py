"""Fixed chronological research: lagged NBA overtime burden, not measured fatigue."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.model import regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.tahmin import en_iyi_model, parametreler

SEASONS = ("2023-24", "2024-25", "2025-26")
EXTRA = ["ot_workload_diff", "ot_known"]


def valid_period(game, context):
    if context is None or pd.isna(context.status_period) or pd.isna(context.date):
        return None
    dt = pd.to_datetime(context.date, utc=True, errors="coerce")
    p = context.status_period
    if pd.isna(dt) or dt.floor("D") != game.tarih_utc.floor("D"):
        return None
    if p not in (4, 5, 6, 7, 8) or pd.isna(game.uzatma) or bool(game.uzatma) != (p > 4):
        return None
    return 5.0 * (p - 4)


def burden(history, tip):
    if not history:
        return None
    recent = [(int((tip.floor("D")-d.floor("D")).days),v) for d,v in history]
    if any(days < 1 for days,_ in recent):
        raise ValueError("Prior results must precede the UTC day")
    recent = [(days,v) for days,v in recent if days <= 7]
    if any(v is None for _,v in recent):
        return None
    return sum(v * 2**(-(days-1)/2) for days,v in recent)


def lagged_features(games, contexts):
    if games.mac_id.duplicated().any() or contexts.mac_id.duplicated().any():
        raise ValueError("Duplicate game or context identity")
    lookup = {r.mac_id:r for r in contexts.itertuples(index=False)}
    history = {}
    output = []
    ordered = games.sort_values(["tarih_utc", "mac_id"])
    for _,batch in ordered.groupby(ordered.tarih_utc.dt.floor("D")):
        today = list(batch.itertuples())
        for game in today:
            home,away = [burden(history.get((game.sezon,t), []),game.tarih_utc) for t in (game.ev, game.dep)]
            known = home is not None and away is not None
            output.append(dict(mac_id=game.mac_id,ot_known=float(known),ot_workload_diff=home-away if known else 0.))
        # The current day's scores and overtime indicators enter history only after the whole batch.
        for game in today:
            if pd.isna(game.ev_skor) or pd.isna(game.dep_skor):
                continue
            minutes = valid_period(game,lookup.get(game.mac_id))
            for team in (game.ev,game.dep):
                k = (game.sezon,team)
                history[k] = [(d,v) for d,v in history.get(k,[]) if (game.tarih_utc.floor("D")-d.floor("D")).days <= 7]
                history[k].append((game.tarih_utc,minutes))
    return pd.DataFrame(output).set_index("mac_id").loc[games.mac_id].reset_index()

def fit_fold(games, overtime_frame, season):
    """Same score-model variant, prior-season validation, identical fixture cohort."""
    if en_iyi_model("NBA", sezon=season) != "skor":
        raise ValueError("Production choice is not the preregistered score model")
    elo, alpha = parametreler("NBA", sezon=season)
    data = games[games.sezon <= season].reset_index(drop=True)
    x = build_features(data, k=elo["k"], advantage=elo["home_advantage"], shrink=elo["shrink"],
                       alpha=alpha, mov=True)
    features = overtime_frame.set_index("mac_id").loc[data.mac_id].reset_index(drop=True)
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
    for arm, cols in (("base", columns), ("overtime", [*columns, *EXTRA])):
        prediction, details = regression(x, margin, train, validation, test, cols)
        probs[arm] = norm.cdf(prediction / max(details["residual_sigma"], 1e-6))
        fits[arm] = dict(columns=cols, alpha=details["alpha"], residual_sigma=details["residual_sigma"])
    known = x.loc[test, "ot_known"].to_numpy(bool)
    probs["overtime"][~known] = probs["base"][~known]  # retain every game and unchanged fallback
    rows = []
    for index, game in enumerate(data.loc[test].itertuples()):
        rows.append(dict(event_id=game.mac_id, day=game.tarih_utc.tz_convert("America/New_York").date().isoformat(),
                         season=season, y=int(game.ev_skor < game.dep_skor), known=bool(known[index]),
                         base=float(probs["base"][index]), overtime=float(probs["overtime"][index])))
    return rows, fits


def summarize(rows):
    y = [r["y"] for r in rows]
    arms, records = {}, []
    for arm in ("base", "overtime"):
        p = [[r[arm], 1-r[arm]] for r in rows]
        m = metrics(y, p)["all"]
        arms[arm] = dict(m, correct=round(m["accuracy"]*len(rows)), brier_one_probability=m["brier"]/2)
        records.extend(dict(event_id=r["event_id"], day=r["day"], y=r["y"], variant=arm, p=q)
                       for r, q in zip(rows, p, strict=True))
    changes = paired(records, "base", "overtime", replicates=5000)["changes"]
    return dict(games=len(rows), known=sum(r["known"] for r in rows), arms=arms, changes=changes,
                changed_picks=sum((r["base"] >= .5) != (r["overtime"] >= .5) for r in rows))


def run():
    games = pd.read_parquet("data/maclar.parquet")
    games = games[(games.lig == "NBA") & (games.ev_skor > 0) & (games.dep_skor > 0)
                  & (games.sezon <= SEASONS[-1])].sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    if (games.ev_skor == games.dep_skor).any():
        raise ValueError("NBA final cannot be tied")
    contexts = pd.read_parquet("data/nba_mac_baglami.parquet")
    lookup = {r.mac_id:r for r in contexts.itertuples(index=False)}
    periods = [valid_period(g, lookup.get(g.mac_id)) for g in games.itertuples()]
    coverage = dict(games=len(games), known=sum(v is not None for v in periods),
                    overtime=sum(v is not None and v > 0 for v in periods),
                    missing_or_conflicting=sum(v is None for v in periods))
    features = lagged_features(games, contexts)
    rows, fits = [], {}
    for season in SEASONS:
        fold, fits[season] = fit_fold(games, features, season)
        rows.extend(fold)
    result = summarize(rows)
    return dict(spec="nba-lagged-overtime-research-v1", seasons=list(SEASONS),
                data_sha256={p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
                             for p in ("data/maclar.parquet", "data/nba_mac_baglami.parquet")},
                context_join=coverage,
                pooled=result, by_season={s: summarize([r for r in rows if r["season"] == s]) for s in SEASONS},
                fits=fits, model_changed=False, rows_sha256=hashlib.sha256(
                    json.dumps(rows, sort_keys=True, allow_nan=False).encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run()
    temporary = args.output.with_suffix(".part")
    temporary.write_text(json.dumps(payload, indent=2, allow_nan=False)+"\n", encoding="utf8")
    temporary.replace(args.output)
