"""Fixed chronological research: NBA venue-to-venue timezone transitions, not actual itineraries."""
import argparse
import hashlib
import json
from zoneinfo import ZoneInfo
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.model import regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.tahmin import en_iyi_model, parametreler

SEASONS = ("2023-24", "2024-25", "2025-26")
EXTRA = ["city_change_diff", "east_shift_diff", "west_shift_diff", "travel_known"]
# Explicit city + state keys from the existing schedule context; no geocoder fallback.
# Only 2013-14 onward is mapped; earlier history remains in both model arms.
ZONES = {}
for zone, cities in {
    "America/New_York": "Washington|DC;Lake Buena Vista|FL;Miami|FL;Orlando|FL;Tampa|FL;Atlanta|GA;Boston|MA;Charlotte|NC;Brooklyn|NY;New York|NY;Cleveland|OH;Philadelphia|PA",
    "America/Indiana/Indianapolis": "Indianapolis|IN",
    "America/Detroit": "Detroit|MI",
    "America/Chicago": "Chicago|IL;New Orleans|LA;Minneapolis|MN;Oklahoma City|OK;Memphis|TN;Austin|TX;Dallas|TX;Houston|TX;San Antonio|TX;Milwaukee|WI",
    "America/Denver": "Denver|CO;Salt Lake City|UT",
    "America/Phoenix": "Phoenix|AZ",
    "America/Los_Angeles": "Inglewood|CA;Los Angeles|CA;Oakland|CA;Sacramento|CA;San Francisco|CA;Las Vegas|NV;Portland|OR",
    "America/Toronto": "Toronto|ON",
    "Europe/Berlin": "Berlin|",
    "Europe/London": "London|",
    "Europe/Paris": "Paris|",
    "America/Mexico_City": "Mexico City|",
}.items():
    for city in cities.split(";"):
        ZONES[tuple(city.split("|"))] = zone


def location(city, state):
    if pd.isna(city):
        return None
    k = (str(city), "" if pd.isna(state) else str(state))
    return (k, ZONES[k]) if k in ZONES else None


def leg(past, destination, tip):
    if past is None or destination is None or past[1] is None:
        return None
    prior, origin = past
    days = (tip.floor("D") - prior.floor("D")).days
    if days < 1:
        raise ValueError("Venue history must precede the UTC day")
    # Compare the two local UTC offsets at the SAME instant, so a DST change alone is no trip.
    weight = 2 ** (-(days - 1) / 2) if days <= 7 else 0.
    hours = (tip.tz_convert(ZoneInfo(destination[1])).utcoffset()
             - tip.tz_convert(ZoneInfo(origin[1])).utcoffset()).total_seconds() / 3600
    return (weight * (origin[0] != destination[0]), weight * max(0., hours),
            weight * max(0., -hours))


def lagged_features(games, contexts):
    if games.mac_id.duplicated().any() or contexts.mac_id.duplicated().any():
        raise ValueError("Duplicate game or context identity")
    locations = {r.mac_id: location(r.venue_address_city, r.venue_address_state)
                 for r in contexts.itertuples(index=False)}
    history = {}
    output = []
    ordered = games.sort_values(["tarih_utc", "mac_id"])
    for _, batch in ordered.groupby(ordered.tarih_utc.dt.floor("D")):
        today = list(batch.itertuples())
        for game in today:
            destination = locations.get(game.mac_id) if game.sezon >= "2013-14" else None
            home, away = [leg(history.get((game.sezon, team)), destination, game.tarih_utc)
                          for team in (game.ev, game.dep)]
            known = home is not None and away is not None
            differences = [a-b for a, b in zip(home, away, strict=True)] if known else [0.,0.,0.]
            output.append(dict(mac_id=game.mac_id, travel_known=float(known),
                               **dict(zip(EXTRA[:3], differences, strict=True))))
        # Missing venues replace old state instead of silently jumping over an unknown leg.
        for game in today:
            if pd.isna(game.ev_skor) or pd.isna(game.dep_skor):
                continue
            destination = locations.get(game.mac_id) if game.sezon >= "2013-14" else None
            for team in (game.ev, game.dep):
                history[game.sezon, team] = game.tarih_utc, destination
    return pd.DataFrame(output).set_index("mac_id").loc[games.mac_id].reset_index()


def fit_fold(games, travel_frame, season):
    """Same score-model variant, prior-season validation, identical fixture cohort."""
    if en_iyi_model("NBA", sezon=season) != "skor":
        raise ValueError("Production choice is not the preregistered score model")
    elo, alpha = parametreler("NBA", sezon=season)
    data = games[games.sezon <= season].reset_index(drop=True)
    x = build_features(data, k=elo["k"], advantage=elo["home_advantage"], shrink=elo["shrink"],
                       alpha=alpha, mov=True)
    features = travel_frame.set_index("mac_id").loc[data.mac_id].reset_index(drop=True)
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
    for arm, cols in (("base", columns), ("travel", [*columns, *EXTRA])):
        prediction, details = regression(x, margin, train, validation, test, cols)
        probs[arm] = norm.cdf(prediction / max(details["residual_sigma"], 1e-6))
        fits[arm] = dict(columns=cols, alpha=details["alpha"], residual_sigma=details["residual_sigma"])
    known = x.loc[test, "travel_known"].to_numpy(bool)
    probs["travel"][~known] = probs["base"][~known]  # retain every game and unchanged fallback
    rows = []
    for index, game in enumerate(data.loc[test].itertuples()):
        rows.append(dict(event_id=game.mac_id, day=game.tarih_utc.tz_convert("America/New_York").date().isoformat(),
                         season=season, y=int(game.ev_skor < game.dep_skor), known=bool(known[index]),
                         base=float(probs["base"][index]), travel=float(probs["travel"][index])))
    return rows, fits


def summarize(rows):
    y = [r["y"] for r in rows]
    arms, records = {}, []
    for arm in ("base", "travel"):
        p = [[r[arm], 1-r[arm]] for r in rows]
        m = metrics(y, p)["all"]
        arms[arm] = dict(m, correct=round(m["accuracy"]*len(rows)), brier_one_probability=m["brier"]/2)
        records.extend(dict(event_id=r["event_id"], day=r["day"], y=r["y"], variant=arm, p=q)
                       for r, q in zip(rows, p, strict=True))
    changes = paired(records, "base", "travel", replicates=5000)["changes"]
    return dict(games=len(rows), known=sum(r["known"] for r in rows), arms=arms, changes=changes,
                changed_picks=sum((r["base"] >= .5) != (r["travel"] >= .5) for r in rows))


def run():
    games = pd.read_parquet("data/maclar.parquet")
    games = games[(games.lig == "NBA") & (games.ev_skor > 0) & (games.dep_skor > 0)
                  & (games.sezon <= SEASONS[-1])].sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    if (games.ev_skor == games.dep_skor).any():
        raise ValueError("NBA final cannot be tied")
    contexts = pd.read_parquet("data/nba_mac_baglami.parquet")
    audit = games[games.sezon >= "2013-14"][["mac_id", "tarih_utc"]].merge(
        contexts[["mac_id", "date"]], on="mac_id", how="left", validate="1:1")
    dates = pd.to_datetime(audit.date, utc=True, errors="coerce", format="mixed")
    if not (dates[dates.notna()].dt.floor("D") == audit.loc[dates.notna(), "tarih_utc"].dt.floor("D")).all():
        raise ValueError("Context and archive UTC dates disagree")
    features = lagged_features(games, contexts)
    rows, fits = [], {}
    for season in SEASONS:
        fold, fits[season] = fit_fold(games, features, season)
        rows.extend(fold)
    result = summarize(rows)
    return dict(spec="nba-lagged-venue-travel-research-v1", seasons=list(SEASONS),
                data_sha256={p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
                             for p in ("data/maclar.parquet", "data/nba_mac_baglami.parquet")},
                context_join=dict(games=len(audit), matched_days=int(dates.notna().sum()),
                                  exact_times=int((dates == audit.tarih_utc).sum())),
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
