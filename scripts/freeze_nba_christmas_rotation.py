"""One pregame, five-fixture paired NBA rotation research receipt; no production writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

from bbtahmin.model import regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.shadow import save_new
from bbtahmin.tahmin import en_iyi_model, parametreler
from scripts.evaluate_nba_lagged_rotation import EXTRA, lagged_features

SEASON, VALIDATION = "2026-27", "2025-26"
COHORT = (
    ("401909097", "SAS", "NYK", "2026-12-25T17:00:00Z"),
    ("401909098", "MIA", "BOS", "2026-12-25T19:30:00Z"),
    ("401909099", "PHI", "LAL", "2026-12-25T22:00:00Z"),
    ("401909100", "OKC", "MIN", "2026-12-26T01:00:00Z"),
    ("401909101", "DEN", "GSW", "2026-12-26T03:30:00Z"),
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fixtures_at(fixtures, now):
    wanted = {event: (away, home, pd.Timestamp(start)) for event, away, home, start in COHORT}
    found = [f for f in fixtures if f["event_id"] in wanted]
    if len(found) != len(wanted) or len({f["event_id"] for f in found}) != len(wanted):
        raise ValueError("Fixed five-fixture cohort incomplete or duplicated")
    for f in found:
        away, home, start = wanted[f["event_id"]]
        if (f["league"], f["away"], f["home"], pd.Timestamp(f["start_utc"])) != ("NBA", away, home, start):
            raise ValueError("Fixed fixture identity/time differs")
        if f["status"] != "scheduled" or not pd.Timestamp(f["captured_at"]) <= now < start:
            raise ValueError("Not a pregame scheduled fixture")
    return sorted(found, key=lambda f: pd.Timestamp(f["start_utc"]))


def forecast(games, players, fixture):
    query_id = "QUERY_" + fixture["event_id"]
    if (games.mac_id == query_id).any() or (players.mac_id == query_id).any():
        raise ValueError("Target input was present")
    start = pd.Timestamp(fixture["start_utc"])
    if games.tarih_utc.max() >= start.floor("D"):
        raise ValueError("History crosses target UTC day")
    query = dict(mac_id=query_id, lig="NBA", sezon=SEASON, tarih_utc=start,
                 ev=fixture["home"], dep=fixture["away"], ev_skor=np.nan, dep_skor=np.nan,
                 tarafsiz_saha=False)
    data = pd.concat([games, pd.DataFrame([query])], ignore_index=True)
    elo, alpha = parametreler("NBA", sezon=SEASON)
    if en_iyi_model("NBA", sezon=SEASON) != "skor":
        raise ValueError("Registered model changed")
    x = build_features(data,k=elo["k"],advantage=elo["home_advantage"],shrink=elo["shrink"],alpha=alpha,mov=True)
    rotation = lagged_features(data, players)
    if not x.mac_id.equals(data.mac_id) or not rotation.mac_id.equals(data.mac_id):
        raise ValueError("Feature identity/order mismatch")
    x=pd.concat([x,rotation[EXTRA]],axis=1)
    margin=(data.ev_skor-data.dep_skor).to_numpy(float)
    train=(data.sezon<VALIDATION).to_numpy()
    validation=(data.sezon==VALIDATION).to_numpy()
    test=(data.mac_id==query_id).to_numpy()
    if not np.isnan(margin[test]).all() or not np.isfinite(margin[train|validation]).all():
        raise ValueError("Target score or absent training final")
    columns=select_columns(x,margin,train,validation,list(FEATURES))
    result, fits={},{}
    for arm, cols in (("base",columns),("rotation",[*columns,*EXTRA])):
        pred,details=regression(x,margin,train,validation,test,cols)
        result[arm]=float(norm.cdf(pred[0]/max(details["residual_sigma"],1e-6)))
        fits[arm]=dict(columns=cols,alpha=details["alpha"],residual_sigma=details["residual_sigma"])
    known=bool(x.loc[test,"rotation_known"].iloc[0])
    if not known:
        result["rotation"]=result["base"]
    return dict(event_id=fixture["event_id"],home=fixture["home"],away=fixture["away"],
                start_utc=start.isoformat(),rotation_known=known,
                rotation_features={k:float(x.loc[test,k].iloc[0]) for k in EXTRA},
                home_win_probabilities=result),fits


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    now=pd.Timestamp.now(tz="UTC")
    fixture_path=Path("data/schedules/NBA.json")
    fixtures=fixtures_at(json.loads(fixture_path.read_bytes())["fixtures"],now)
    capture=args.capture
    times=json.loads((capture/"source_receipt.json").read_bytes())
    paths={"old_games":Path("data/maclar.parquet"),"old_players":Path("data/nba_oyuncu_mac.parquet"),
           "current_games":capture/"current_games.parquet","current_players":capture/"current_players.parquet",
           "source_receipt":capture/"source_receipt.json","fixtures":fixture_path}
    for key in ("current_games","current_players"):
        if sha(paths[key]) != times["sha256"][key]:
            raise ValueError("Capture hash differs")
    if not pd.Timestamp(times["captured_at_utc"])<=now:
        raise ValueError("Source capture after clock")
    old=pd.read_parquet(paths["old_games"])
    old=old[(old.lig=="NBA")&(old.sezon<SEASON)&(old.ev_skor>0)&(old.dep_skor>0)]
    new=pd.read_parquet(paths["current_games"])
    new_players=pd.read_parquet(paths["current_players"])
    if (len(new)!=times["game_count"] or times["exact_ordered_score_joins"]!=len(new)
            or set(new_players.mac_id)!=set(new.mac_id)):
        raise ValueError("Source history/player identity mismatch")
    if new.sezon.ne(SEASON).any() or (new.ev_skor<=0).any() or (new.dep_skor<=0).any():
        raise ValueError("Invalid current finals")
    games=pd.concat([old,new],ignore_index=True)
    games["tarih_utc"]=pd.to_datetime(games.tarih_utc,utc=True)
    games=games.sort_values(["tarih_utc","mac_id"]).reset_index(drop=True)
    if games.mac_id.duplicated().any() or (games.ev_skor==games.dep_skor).any() or games.tarih_utc.max()>=now:
        raise ValueError("Duplicate, tied, or future game")
    past=pd.read_parquet(paths["old_players"])
    players=pd.concat([past[past.mac_id.isin(old.mac_id)],new_players],ignore_index=True)
    rows,fits=[],{}
    for f in fixtures:
        row,fit=forecast(games,players,f)
        rows.append(row);fits[row["event_id"]]=fit
    recorded=pd.Timestamp.now(tz="UTC")
    if recorded>=min(pd.Timestamp(f["start_utc"]) for f in fixtures):
        raise ValueError("Computation finished after first tip")
    result=dict(spec="nba-christmas-rotation-paired-v1",recorded_at_utc=recorded.isoformat(),
                protocol_sha256=sha("docs/kanit/improvement/basketball/20261224-nba-christmas-rotation-protocol.md"),
                script_sha256=sha(__file__),rotation_code_sha256=sha("scripts/evaluate_nba_lagged_rotation.py"),
                data_sha256={k:sha(v) for k,v in paths.items()},source_capture=times,
                games=len(rows),current_history_games=len(new),latest_prior_start=games.tarih_utc.max().isoformat(),
                known=sum(r["rotation_known"] for r in rows),rows=rows,fits=fits,model_changed=False)
    save_new(args.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!="fits"},indent=2),file=sys.stdout)


if __name__=="__main__":
    main()
