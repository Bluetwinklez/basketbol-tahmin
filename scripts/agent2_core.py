"""Vectorized daily EuroLeague query, one fit per target season."""
import numpy as np
import pandas as pd
from scipy.stats import norm
from bbtahmin.model import fit_predict, regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.tahmin import en_iyi_model, parametreler


def core_fold(games, season):
    mov, alpha = parametreler("E", sezon=season)
    target = games[games.sezon == season].copy()
    target["mac_id"] = "QUERY_" + target.mac_id
    target[["ev_skor", "dep_skor"]] = np.nan
    target["tarafsiz_saha"] = False
    data = pd.concat([games[games.sezon <= season], target], ignore_index=True)
    x = build_features(data, k=mov["k"], advantage=mov["home_advantage"], shrink=mov["shrink"], alpha=alpha)
    eligible = data[data.sezon < season].groupby("sezon").size()
    calibration = eligible[eligible >= 150].index.max()
    train, val = (data.sezon < calibration).to_numpy(), (data.sezon == calibration).to_numpy()
    test = data.mac_id.str.startswith("QUERY_").to_numpy()
    margin = (data.ev_skor-data.dep_skor).fillna(0).to_numpy()
    total = (data.ev_skor+data.dep_skor).fillna(0).to_numpy()
    cols = select_columns(x, margin, train, val, list(FEATURES))
    pm, rm = regression(x, margin, train, val, test, cols)
    pt, rt = regression(x, total, train, val, test, cols)
    name = en_iyi_model("E", sezon=season)
    p = {"mov_elo": x.loc[test,"elo_p"].to_numpy(), "skor": norm.cdf(pm/max(rm["residual_sigma"],1e-6))}
    if name in {"logistic", "topluluk", "hist_gradient_boosting"}:
        method = "logistic" if name == "topluluk" else name
        p[method], _ = fit_predict(method, x, margin>0, train, val, test, cols)
    if name == "topluluk":
        p[name] = np.mean([p["logistic"],p["mov_elo"],p["skor"]],axis=0)
    errors = [dict(sigma=max(item["residual_sigma"],1e-6), bias=item["residual_mean"]) for item in (rm,rt)]
    return p, [pm,pt], errors, {"selected":name}
