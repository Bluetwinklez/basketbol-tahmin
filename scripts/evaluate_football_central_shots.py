"""Research-only Wyscout 2017-18 lagged central shot pace on five leagues."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import zipfile

import numpy as np
import pandas as pd

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.data import key, load, write_json
from bbtahmin.football_rating_stack import Stack, with_log_odds
from scripts.evaluate_improvement_football import season_predictions

SEASON = "2017-18"
CUTOFF = "2018-01-01"
PENALTY = 25.0
LEAGUES = {
    "EN1": "England",
    "DE1": "Germany",
    "ES1": "Spain",
    "IT1": "Italy",
    "FR1": "France",
}
ALIASES = {
    "EN1": {
        n: n + " FC"
        for n in (
            "Arsenal",
            "Burnley",
            "Chelsea",
            "Everton",
            "Liverpool",
            "Southampton",
            "Watford",
        )
    },
    "DE1": {
        "Augsburg": "FC Augsburg",
        "Borussia M'gladbach": "Bor. Mönchengladbach",
        "Freiburg": "SC Freiburg",
        "Hoffenheim": "1899 Hoffenheim",
        "Köln": "1. FC Köln",
        "Mainz 05": "1. FSV Mainz 05",
        "Schalke 04": "FC Schalke 04",
        "Stuttgart": "VfB Stuttgart",
        "Wolfsburg": "VfL Wolfsburg",
    },
    "ES1": {
        "Barcelona": "FC Barcelona",
        "Celta de Vigo": "RC Celta",
        "Deportivo Alavés": "CD Alavés",
        "Eibar": "SD Eibar",
        "Espanyol": "Espanyol Barcelona",
        "Getafe": "Getafe CF",
        "Girona": "Girona FC",
        "Las Palmas": "UD Las Palmas",
        "Leganés": "CD Leganés",
        "Levante": "Levante UD",
        "Málaga": "Málaga CF",
        "Sevilla": "Sevilla FC",
        "Valencia": "Valencia CF",
        "Villarreal": "Villarreal CF",
    },
    "IT1": {
        "Benevento": "Benevento Calcio",
        "Bologna": "Bologna FC",
        "Cagliari": "Cagliari Calcio",
        "Chievo": "Chievo Verona",
        "Crotone": "FC Crotone",
        "Fiorentina": "ACF Fiorentina",
        "Genoa": "Genoa CFC",
        "Internazionale": "Inter",
        "Lazio": "Lazio Roma",
        "Milan": "AC Milan",
        "Napoli": "SSC Napoli",
        "Roma": "AS Roma",
        "SPAL": "SPAL 2013 Ferrara",
        "Sassuolo": "Sassuolo Calcio",
        "Torino": "Torino FC",
        "Udinese": "Udinese Calcio",
    },
    "FR1": {
        "Angers": "Angers SCO",
        "Bordeaux": "Girondins Bordeaux",
        "Caen": "SM Caen",
        "Dijon": "Dijon FCO",
        "Guingamp": "EA Guingamp",
        "Lille": "Lille OSC",
        "Metz": "FC Metz",
        "Monaco": "AS Monaco",
        "Montpellier": "Montpellier HSC",
        "Nantes": "FC Nantes",
        "Nice": "OGC Nice",
        "PSG": "Paris Saint-Germain",
        "Rennes": "Stade Rennais",
        "Saint-Étienne": "AS Saint-Étienne",
        "Strasbourg": "RC Strasbourg",
        "Toulouse": "Toulouse FC",
        "Troyes": "ESTAC Troyes",
    },
}
CONTROL = ["log_home", "log_away", "form_home", "form_away", "rest_home", "rest_away"]
EXTRA = [
    "central_net_home",
    "central_net_away",
    "central_total_home",
    "central_total_away",
]
EXPECTED = {"EN1": 380, "DE1": 306, "ES1": 380, "IT1": 380, "FR1": 380}
DIGESTS = {
    "matches.zip": "c8f92bb7533e5c127e043cee764c991b5c25b4f5e70a65be931baae0b1765ce9",
    "teams.json": "9f7a4a3b3d92c0be33f40613ad6e6eb4316c3b9771ec74c61a22c9b8ece23a4d",
}


EVENT_HASHES = {
    "England": "301599543aa1a7fa457bb8ef33c9fe860bf81dca65d418d618d68abcda3defad",
    "Germany": "2612a6f8cbd8209acf39d5e3c7d2a43689138b1134d09b36e23a4b0422a781f3",
    "Spain": "b55fabec6624e469b9396100de915eaca334d4457de2c61a887a7a67de79a154",
    "Italy": "b41f2d545b5cf80aeab0f9619e3091dbce159ca8e0a6e2d87ae2daee4d040a84",
    "France": "18e6316ab3efd357e99f90847791780e279765ba06b4bd60cf483adba5b9a317",
}


def central_shot(event):
    """Non-set-piece shot from central box proxy; no goal tag or outcome used."""
    if event["eventId"] != 10:
        return False
    positions = event.get("positions")
    if not isinstance(positions, list) or not positions:
        raise ValueError("shot position missing")
    x, y = positions[0].get("x"), positions[0].get("y")
    if (
        type(x) not in (int, float)
        or type(y) not in (int, float)
        or not (0 <= x <= 100 and 0 <= y <= 100)
    ):
        raise ValueError("invalid shot position")
    return x >= 84 and 21 <= y <= 79


def event_counts(path, match_teams, expected_hash):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected_hash:
            raise ValueError("event source hash mismatch")
    counts = defaultdict(lambda: defaultdict(int))
    activity = defaultdict(set)
    ids = set()
    invalid = set()
    for event in json.loads(path.read_bytes()):
        mid, tid, eid = event["matchId"], event["teamId"], event["id"]
        if mid not in match_teams or tid not in match_teams[mid] or eid in ids:
            raise ValueError("invalid or duplicate event identity")
        ids.add(eid)
        if event["matchPeriod"] not in ("1H", "2H"):
            invalid.add(mid)
            continue
        activity[mid].add(tid)
        try:
            counts[mid][tid] += central_shot(event)
        except ValueError:
            invalid.add(mid)
    if set(activity) != set(match_teams):
        raise ValueError("event stream match coverage differs")
    return {
        mid: {tid: counts[mid][tid] for tid in teams}
        for mid, teams in match_teams.items()
        if mid not in invalid and activity[mid] == teams
    }


def team_key(name, league):
    name = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), name)
    return key(ALIASES[league].get(name, name))


def source_data(directory, archive):
    for filename, expected in DIGESTS.items():
        if hashlib.sha256((directory / filename).read_bytes()).hexdigest() != expected:
            raise ValueError("Unexpected source file: " + filename)
    teams = {
        x["wyId"]: x["name"]
        for x in json.loads((directory / "teams.json").read_text(encoding="utf8"))
    }
    by_fixture = {}
    coverage = {}
    with zipfile.ZipFile(directory / "matches.zip") as z:
        for league, country in LEAGUES.items():
            rows = json.loads(z.read("matches_" + country + ".json"))
            games = archive[archive.league == league]
            if len(rows) != EXPECTED[league] or len(games) != EXPECTED[league]:
                raise ValueError("Incomplete season " + league)
            ids = {r["wyId"] for r in rows}
            if len(ids) != len(rows):
                raise ValueError("Duplicate source match ID")
            index = {}
            team_keys = {}
            for r in rows:
                parts = {s["side"]: s for s in r["teamsData"].values()}
                if (
                    set(parts) != {"home", "away"}
                    or r["status"] != "Played"
                    or r["duration"] != "Regular"
                    or len(r["teamsData"]) != 2
                ):
                    raise ValueError("Invalid source match")
                for s in parts.values():
                    team_keys[s["teamId"]] = team_key(teams[s["teamId"]], league)
                k = (
                    r["dateutc"][:10],
                    team_keys[parts["home"]["teamId"]],
                    team_keys[parts["away"]["teamId"]],
                )
                if k in index:
                    raise ValueError("Duplicate source fixture")
                index[k] = (r, parts)
            if len(set(team_keys.values())) != len(team_keys) or set(
                team_keys.values()
            ) != set(games.home) | set(games.away):
                raise ValueError("Team mapping differs " + league)
            match_teams = {
                r["wyId"]: {x["teamId"] for x in r["teamsData"].values()} for r in rows
            }
            shot_counts = event_counts(
                directory / ("events_" + country + ".json"),
                match_teams,
                EVENT_HASHES[country],
            )
            unmatched = []
            mismatches = []
            joined = 0
            valid = 0
            for g in games.itertuples():
                found = index.get((g.date, g.home, g.away))
                if found is None:
                    unmatched.append(g.event_id)
                    continue
                r, parts = found
                joined += 1
                if (parts["home"]["score"], parts["away"]["score"]) != (
                    g.home_goals,
                    g.away_goals,
                ):
                    mismatches.append(g.event_id)
                    continue
                if r["wyId"] in shot_counts:
                    cnt = shot_counts[r["wyId"]]
                    h, a = cnt[parts["home"]["teamId"]], cnt[parts["away"]["teamId"]]
                    data = {"home": (h - a, h + a), "away": (a - h, h + a)}
                    valid += 2
                else:
                    data = {"home": None, "away": None}
                by_fixture[g.event_id] = data
            coverage[league] = dict(
                archive=len(games),
                source=len(rows),
                joined=joined,
                valid_team_shot_observations=valid,
                unmatched=unmatched,
                score_mismatches=mismatches,
            )
    return by_fixture, coverage


def prior_shots(last):
    if len(last) != 3 or any(x is None for x in last):
        return None
    return tuple(sum(x[i] for x in last) / 3 for i in range(2))


def features(games, source):
    # Source rows for the current day are never read until every fixture has been emitted.
    history = defaultdict(list)
    result = []
    for day, group in games.sort_values(["date", "event_id"]).groupby("date"):
        for g in group.itertuples():
            row = {"event_id": g.event_id}
            known = True
            for role, team in (("home", g.home), ("away", g.away)):
                past = history[g.league, team][-3:]
                form = sum(x[1] for x in past) / max(1, len(past))
                rest = (
                    min(14, (pd.Timestamp(day) - pd.Timestamp(past[-1][0])).days)
                    if past
                    else 14
                )
                context = prior_shots([x[2] for x in past])
                known = known and context is not None
                row.update(
                    {
                        f"form_{role}": form,
                        f"rest_{role}": rest,
                        f"central_net_{role}": context[0]
                        if context is not None
                        else 0.0,
                        f"central_total_{role}": context[1]
                        if context is not None
                        else 0.0,
                    }
                )
            row["known"] = known
            result.append(row)
        for g in group.itertuples():
            diff = int(g.home_goals - g.away_goals)
            for role, team, margin in (("home", g.home, diff), ("away", g.away, -diff)):
                if history[g.league, team] and history[g.league, team][-1][0] == day:
                    raise ValueError("Team twice on one day")
                history[g.league, team].append(
                    (day, margin, source.get(g.event_id, {}).get(role))
                )
    return pd.DataFrame(result)


def evaluate(data):
    train = data[(data.date < CUTOFF) & data.known]
    test = data[data.date >= CUTOFF].copy()
    if train.empty or test.empty:
        raise ValueError("Empty chronological split")
    control = Stack(train, CONTROL, PENALTY)
    candidate = Stack(train, CONTROL + EXTRA, PENALTY)
    a = control.predict(test)
    b = a.copy()
    b[test.known] = candidate.predict(test[test.known])
    rows = []
    for variant, probs in [
        ("raw", np.array(test.base.tolist())),
        ("control", a),
        ("central_shots", b),
    ]:
        rows.extend(
            dict(
                event_id=g.event_id,
                day=g.date,
                league=g.league,
                y=int(g.y),
                variant=variant,
                p=p.tolist(),
            )
            for g, p in zip(test.itertuples(), probs, strict=True)
        )

    def summary(subset):
        out = {}
        for name in ("raw", "control", "central_shots"):
            items = [r for r in subset if r["variant"] == name]
            y = np.array([r["y"] for r in items])
            p = np.array([r["p"] for r in items])
            stat = metrics(y, p)
            out[name] = dict(
                stat["all"],
                correct=int((p.argmax(1) == y).sum()),
                confusion=stat["confusion_actual_by_predicted"],
            )
        return dict(
            arms=out,
            comparison=paired(subset, "control", "central_shots", replicates=2000),
        )

    return dict(
        train_known=len(train),
        train_all=int((data.date < CUTOFF).sum()),
        test_all=len(test),
        test_known=int(test.known.sum()),
        exact_fallback=int((~test.known).sum()),
        pooled=summary(rows),
        leagues={l: summary([r for r in rows if r["league"] == l]) for l in LEAGUES},
        rows_sha256=hashlib.sha256(
            json.dumps(rows, sort_keys=True, allow_nan=False).encode()
        ).hexdigest(),
        control=control.coefficients(),
        candidate=candidate.coefficients(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    frame = load()
    games = frame[
        (frame.season == SEASON)
        & frame.league.isin(LEAGUES)
        & (frame.status == "final")
    ].copy()
    source, coverage = source_data(args.source, games)
    base = []
    for league in LEAGUES:
        rows, skipped = season_predictions(
            frame, league, SEASON, variants=("opponent",)
        )
        if skipped or len(rows) != EXPECTED[league]:
            raise ValueError("Missing base predictions " + league)
        base.extend(dict(event_id=r["event_id"], base=r["p"], y=r["y"]) for r in rows)
    data = with_log_odds(
        games.merge(pd.DataFrame(base), on="event_id", validate="1:1").merge(
            features(games, source), on="event_id", validate="1:1"
        )
    )
    if len(data) != sum(EXPECTED.values()):
        raise ValueError("Cohort changed")
    result = dict(
        spec="football-lagged-central-shots-v1",
        season=SEASON,
        cutoff=CUTOFF,
        penalty=PENALTY,
        source_sha256={**DIGESTS, **EVENT_HASHES},
        coverage=coverage,
        model_changed=False,
        **evaluate(data),
    )
    write_json(args.output, result)
    print(
        json.dumps(
            {
                "coverage": coverage,
                "pooled": result["pooled"]["arms"],
                "comparison": result["pooled"]["comparison"]["changes"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
