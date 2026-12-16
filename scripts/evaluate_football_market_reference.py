"""Research-only pairing of archived early market averages and strict daily football forecasts."""
import argparse
import csv
from datetime import datetime
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import load

SEASON = "2025-26"
DIVISION = {"EN1": "E0", "EN2": "E1"}
LABEL = ("home", "draw", "away")
TEAM = {
    "bournemouth": "afc bournemouth", "brighton": "brighton & hove albion",
    "leeds": "leeds united", "man city": "manchester city", "man united": "manchester united",
    "newcastle": "newcastle united", "nott'm forest": "nottingham forest",
    "tottenham": "tottenham hotspur", "west ham": "west ham united",
    "wolves": "wolverhampton wanderers", "birmingham": "birmingham city",
    "blackburn": "blackburn rovers", "charlton": "charlton athletic", "coventry": "coventry city",
    "derby": "derby county", "hull": "hull city", "ipswich": "ipswich town",
    "leicester": "leicester city", "norwich": "norwich city", "oxford": "oxford united",
    "preston": "preston north end", "qpr": "queens park rangers",
    "sheffield weds": "sheffield wednesday", "stoke": "stoke city",
    "swansea": "swansea city", "west brom": "west bromwich albion",
}


def team(name):
    normalized = re.sub(r" (?:afc|fc)$", "", " ".join(name.casefold().split()))
    return TEAM.get(normalized, normalized)


def match_day(raw):
    if re.fullmatch(r"\d{4}-\d\d-\d\d", raw):
        return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", raw):
        return datetime.strptime(raw, "%d/%m/%Y").date().isoformat()
    raise ValueError("Unsupported match date")


def exact_score(row):
    score = tuple(int(row[f]) for f in ("FTHG", "FTAG"))
    label = "H" if score[0] > score[1] else "A" if score[0] < score[1] else "D"
    if row["FTR"] != label or not all(0 <= x <= 30 for x in score):
        raise ValueError("Inconsistent result")
    return score


def early_market(row):
    try:
        x = [float(row[k]) for k in ("AvgH", "AvgD", "AvgA")]
    except (ValueError, TypeError):
        return None
    if not all(isfinite(v) and v > 1.0 for v in x):
        return None
    inverse = [1.0 / v for v in x]
    total = sum(inverse)
    return [v / total for v in inverse]


def read_source(path, league):
    fixtures = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "AvgH", "AvgD", "AvgA"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("Missing early odds or identity columns")
        for row in reader:
            if not any(row.values()):
                continue
            if row["Div"] != DIVISION[league]:
                raise ValueError("Wrong mirror division")
            day = match_day(row["Date"])
            home, away = team(row["HomeTeam"]), team(row["AwayTeam"])
            key = (day, home, away)
            if not "2025-07-01" <= day < "2026-07-01" or not home or not away or home == away:
                raise ValueError("Invalid fixture")
            if key in fixtures:
                raise ValueError("Duplicate mirror fixture")
            fixtures[key] = (exact_score(row), early_market(row))
    return fixtures


def match_market(key, score, market, duplicate=None):
    entry = market.get(key)
    if entry is None:
        return None, "missing_mirror_identity"
    if entry[0] != score:
        return None, "score_conflict"
    if entry[1] is None:
        return None, "invalid_early_odds"
    if duplicate is not None and duplicate.get(key) != entry:
        return None, "mirror_disagreement"
    return entry[1], "matched"


def replay(frame, league, market, duplicate=None):
    local = frame[(frame.league == league) & (frame.status == "final")]
    target = local[local.season == SEASON].sort_values(["date", "event_id"])
    if not len(target) or target.event_id.duplicated().any():
        raise ValueError("Missing or duplicate reference fixtures")
    out = []
    for day, games in target.groupby("date", sort=True):
        ref = fit(local, league, day)
        for game in games.itertuples():
            score = (game.home_goals, game.away_goals)
            probs = ref.predict(game.home, game.away)["probabilities"]
            p = [probs[label] for label in LABEL]
            quote, reason = match_market((day, team(game.home), team(game.away)), score, market, duplicate)
            y = 0 if score[0] > score[1] else 2 if score[0] < score[1] else 1
            blend = [(a + b) / 2 for a, b in zip(p, quote, strict=True)] if quote is not None else p
            out.append(dict(event_id=game.event_id, day=day, y=y, ref=p, market=quote, mix=blend, status=reason))
    return out


def summarize(rows):
    matched = [r for r in rows if r["market"] is not None]

    def compare(group, variants):
        y = [r["y"] for r in group]
        arms = {v: metrics(y, [r[v] for r in group]) for v in variants}
        paired_rows = [dict(r, variant=v, p=r[v]) for r in group for v in variants]
        return {
            "arms": arms,
            "paired_vs_reference": {v: paired(paired_rows, "ref", v, replicates=2000)["changes"]
                                    for v in variants if v != "ref"},
        }

    return {
        "coverage": {"matched": len(matched), "eligible": len(rows)},
        "exclusions": {why: sum(r["status"] == why for r in rows) for why in sorted({r["status"] for r in rows})},
        "all_reference_and_mix_with_fallback": compare(rows, ("ref", "mix")),
        "same_market_eligible_fixtures": compare(matched, ("ref", "market", "mix")) if matched else None,
    }


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    for name in ("epl", "epl-check", "championship", "output"):
        arg.add_argument("--" + name, type=Path, required=True)
    args = arg.parse_args()
    paths = {"epl": args.epl, "epl_check": args.epl_check, "championship": args.championship}
    frame = load()
    en1 = replay(frame, "EN1", read_source(args.epl, "EN1"), read_source(args.epl_check, "EN1"))
    en2 = replay(frame, "EN2", read_source(args.championship, "EN2"))
    result = {
        "evidence_kind": "exploratory_historical_mirrors_unverified_capture_time",
        "production_changed": False, "season": SEASON, "label_order": LABEL,
        "mix_weight": 0.5, "input_sha256": {k: sha256(p.read_bytes()).hexdigest() for k, p in paths.items()},
        "league": {"EN1": summarize(en1), "EN2": summarize(en2)}, "pooled": summarize(en1 + en2),
    }
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
