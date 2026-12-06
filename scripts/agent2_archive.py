"""Season-blocked, paired basketball research. Run from repository root."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import expit, logit
from scipy.stats import norm
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import fit_fold
from bbtahmin.ozellik import build_features
from bbtahmin.tahmin import tahmin_et
from scripts.agent2_core import core_fold
from scripts.evaluate_improvement_basketball import load

PROTOCOL = json.loads(Path("scripts/agent2_basketball_protocol.json").read_text("utf-8-sig"))
OUT = Path(".runtime/agent2")
Z = norm.ppf(.9)


def strengths(previous):
    if previous.empty:
        return {}
    errors = previous.actual_margin - previous.margin
    signed = pd.concat([pd.DataFrame({"team": previous.home, "error": errors}),
                        pd.DataFrame({"team": previous.away, "error": -errors})])
    grouped = signed.groupby("team").error
    return (grouped.sum() / (grouped.count() + 20)).to_dict()


def coefficient(past):
    if len(past) < 100 or not past.signal.any():
        return 0.
    offset = logit(past.p.clip(1e-15, 1-1e-15))
    def loss(beta):
        eta = offset + beta * past.signal
        return np.mean(np.logaddexp(0, eta) - past.y * eta)
    optimum = minimize_scalar(loss, bounds=(0, 1), method="bounded").x
    return min([0., optimum, 1.], key=loss)


def interval(frame, prior):
    lo, hi = frame.lo.copy(), frame.hi.copy()
    reason = "insufficient_prior"
    if len(prior) >= 100:
        low, high = (prior.actual_total - prior.total).quantile([.1, .9])
        reason = "prior_width_cap"
        if high - low <= (prior.hi - prior.lo).mean() + 3:
            lo, hi = (frame.total + low).clip(lower=0), frame.total + high
            reason = "calibrated"
    return lo, hi, reason


def evaluate(code):
    games, hashes = load(code)
    games = games.loc[(games.tarih_utc < pd.Timestamp("2026-12-06", tz="UTC")) &
                      (games.ev_skor > 0) & (games.dep_skor > 0)].reset_index(drop=True)
    features = build_features(games)
    frames, skipped, checks = [], {}, []
    targets = PROTOCOL["target_seasons"][code]
    for season, target in games.groupby("sezon", sort=True):
        prior_games = games[games.sezon < season]
        if len(prior_games) and prior_games.tarih_utc.max().floor("D") >= target.tarih_utc.min().floor("D"):
            raise ValueError("overlapping training season")
        try:
            probs, scores, errors, info = core_fold(games, season) if code == "E" else fit_fold(games, features, season)
        except ValueError as error:
            skipped[season] = [len(target), str(error)]
            continue
        total = np.maximum(0, scores[1] + errors[1]["bias"])
        margin = np.clip(scores[0], -total, total)
        frame = pd.DataFrame(dict(event_id=target.mac_id, home=target.ev, away=target.dep,
            day=target.tarih_utc.dt.strftime("%Y-%m-%d"), season=season, league=code,
            model=info["selected"], p=probs[info["selected"]], margin=margin, total=total,
            lo=np.maximum(0, total-Z*errors[1]["sigma"]), hi=total+Z*errors[1]["sigma"],
            margin_lo=margin-Z*errors[0]["sigma"], margin_hi=margin+Z*errors[0]["sigma"],
            actual_margin=target.ev_skor-target.dep_skor, actual_total=target.ev_skor+target.dep_skor,
            y=(target.ev_skor>target.dep_skor).astype(int)))
        past = pd.concat(frames) if frames else pd.DataFrame()
        prior = frames[-1] if frames and frames[-1].season.iloc[0][:4] == str(int(season[:4])-1) else pd.DataFrame()
        strength = strengths(prior)
        frame["signal"] = frame.home.map(strength).fillna(0) - frame.away.map(strength).fillna(0)
        frame["beta"] = coefficient(past) if code != "ARG_LNB" else 0.
        frame["candidate_p"] = frame.p.where(frame.beta*frame.signal == 0,
            expit(logit(frame.p.clip(1e-15, 1-1e-15))+frame.beta*frame.signal))
        frame["candidate_lo"], frame["candidate_hi"], frame["interval_policy"] = (
            interval(frame, prior) if code == "ARG_LNB" else (frame.lo, frame.hi, "reference"))
        if season == targets[-1]:
            for idx in target.index[:2]:
                game = target.loc[idx]
                actual = tahmin_et(code, [(game.ev, game.dep)], game.tarih_utc)[0]
                r = frame.loc[idx]
                a = [actual["ev_kazanir"], actual["fark"], actual["toplam"], *actual["fark_80"], *actual["toplam_80"]]
                b = [r.p, r.margin, r.total, r.margin_lo, r.margin_hi, r.lo, r.hi]
                checks.append(dict(event_id=game.mac_id, date=game.tarih_utc.isoformat(), daily=a,
                    replay=b, daily_model=actual["model"], daily_home=a[0]>=.5, replay_home=b[0]>=.5,
                    match=bool(np.allclose(a,b,atol=1e-8,rtol=0))))
        frames.append(frame)
    data = pd.concat(frames)
    data[data.season.isin(targets)].to_csv(OUT/f"{code}.csv", index=False)
    (OUT/f"{code}-audit.json").write_text(json.dumps(dict(inputs=hashes, checks=checks, skipped=skipped),
        indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=1):
        for league in ["ARG_LNB", "KBL", "E"]:
            evaluate(league)
            print(league, flush=True)

