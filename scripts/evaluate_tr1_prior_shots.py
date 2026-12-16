"""Research-only TR1 comparison using verified, completed prior-season shot totals."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax

from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.football.challenger import fit
from bbtahmin.football.data import key, load

DEV = "2024-25"
HOLDOUTS = ("2025-26", "2026-27")
EXPECTED = {"2023-24": 38, "2024-25": 36, "2025-26": 34}
FIELDS = ("Matches", "Won", "Drawn", "Lost", "Goals for", "Goals against")
OUTCOMES = ("home", "draw", "away")
TFF_FIELDS = ("lblOyun", "Label4", "lblKazanma", "lblPuan", "Label1", "Label2")
ALIASES = {
    "basaksehir": "istanbul basaksehir",
    "rizespor": "caykur rizespor",
    "ankaragucu": "mke ankaragucu",
    "istanbulspor": "istanbulspor as",
    "genclerbirligi s.k.": "genclerbirligi",
}
TFF_CLUBS = {
    3604: "galatasaray", 3592: "fenerbahce", 3596: "trabzonspor",
    3590: "besiktas", 3665: "istanbul basaksehir", 3688: "goztepe",
    3597: "samsunspor", 3631: "caykur rizespor", 3600: "atiker konyaspor",
    132: "kocaelispor", 51: "aytemiz alanyaspor", 3672: "gaziantep fk",
    39: "kasimpasa", 3606: "genclerbirligi", 3610: "eyupspor",
    52: "antalyaspor", 72: "kayserispor", 3611: "fatih karagumruk",
    4824: "bodrum fk", 74: "sivasspor", 121: "hatayspor", 3603: "adana demirspor",
}
TFF_TABLES = {"2024-25": (1730, 38), "2025-26": (1768, 34)}


def prior(season):
    year = int(season[:4]) - 1
    return f"{year}-{(year + 1) % 100:02}"


def archive_table(frame):
    result = defaultdict(lambda: [0] * 6)
    for game in frame.itertuples():
        for team, gf, ga in (
            (game.home, game.home_goals, game.away_goals),
            (game.away, game.away_goals, game.home_goals),
        ):
            values = (1, gf > ga, gf == ga, gf < ga, gf, ga)
            result[team] = [v + int(n) for v, n in zip(result[team], values, strict=True)]
    return {team: tuple(values) for team, values in result.items()}


def tff_table(raw, season):
    """Extract only the final general table, never a results/home/away table."""
    page, _ = TFF_TABLES[season]
    html = raw.decode("cp1254", errors="replace")
    found = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S | re.I):
        club = re.search(fr'm_{page}_\d+_grvACetvel_ctl\d+_lnkTakim" href="[^"]*kulupID=(\d+)"', row)
        if not club:
            continue
        team = TFF_CLUBS[int(club[1])]
        cells = re.findall(r'grvACetvel_ctl\d+_(\w+)">\s*(-?\d+)\s*</span>', row)
        counts = dict(cells)
        if team in found or len(counts) != len(cells) or set(TFF_FIELDS) - counts.keys():
            raise ValueError("Invalid TFF standings row")
        values = tuple(int(counts[field]) for field in TFF_FIELDS)
        if min(values) < 0:
            raise ValueError("Negative TFF standings count")
        found[team] = values
    games = EXPECTED[season]
    if len(found) != games // 2 + 1 or any(r[0] != games or sum(r[1:4]) != games for r in found.values()):
        raise ValueError("Expected complete official double round robin")
    return found


def source_index(raw):
    reader = csv.DictReader(line for line in io.StringIO(raw.decode("utf-8-sig")) if not line.startswith("#"))
    index = {}
    for row in reader:
        season = row["Season"].replace("/", "-")
        if season not in EXPECTED:
            continue
        club = key(row["Club"])
        identity = (season, ALIASES.get(club, club))
        if identity in index:
            raise ValueError("Duplicate shot source identity")
        index[identity] = row
    return index


def lookup_shots(index, standings, season, club, day):
    earlier = prior(season)
    # Prior regular seasons were finished by this conservative calendar bound.
    if earlier not in standings or day <= f"{season[:4]}-07-01":
        return None
    row = index.get((earlier, club))
    totals = standings[earlier].get(club)
    if not row or not totals:
        return None
    try:
        amounts = tuple(int(row[field]) for field in FIELDS)
        games, covered = amounts[0], int(row["Matches with shots on target"])
        shots = int(row["Shots on target"])
    except (TypeError, ValueError):
        return None
    if (amounts != totals or games != EXPECTED[earlier] or shots < 0
            or not (4 * games <= 5 * covered and covered <= games)):
        return None
    return shots / covered


def compare_probabilities(p, edge, beta):
    if edge is None or beta == 0:
        return list(p)
    offset = beta * edge
    return softmax(np.log(np.clip(p, 1e-15, 1)) + [offset, 0, -offset]).tolist()


def replay(frame, season, index, standings):
    target = frame[(frame.season == season) & (frame.status == "final")]
    rows = []
    for day, games in target.sort_values(["date", "event_id"]).groupby("date"):
        model = fit(frame, "TR1", day)
        for g in games.itertuples():
            p = model.predict(g.home, g.away)["probabilities"]
            home = lookup_shots(index, standings, season, g.home, day)
            away = lookup_shots(index, standings, season, g.away, day)
            edge = None if home is None or away is None else home - away
            outcome = 0 if g.home_goals > g.away_goals else 1 if g.home_goals == g.away_goals else 2
            rows.append(dict(event_id=g.event_id, day=day, y=outcome,
                             p=[p[k] for k in OUTCOMES], edge=edge, variant="reference"))
    return rows


def fit_beta(rows):
    available = [r for r in rows if r["edge"] is not None]
    if len(available) < 100:
        raise ValueError("At least 100 eligible development fixtures are required")

    def objective(beta):
        probs = [compare_probabilities(r["p"], r["edge"], beta)[r["y"]] for r in available]
        return float(-np.log(np.clip(probs, 1e-15, 1)).sum() + 10 * beta**2)

    opt = minimize_scalar(objective, bounds=(0., .5), method="bounded", options={"xatol": 1e-9})
    if not opt.success:
        raise ValueError("No converged development coefficient")
    return min((0., float(opt.x), .5), key=objective)


def summary(rows, beta):
    alt = [dict(r, variant="candidate", p=compare_probabilities(r["p"], r["edge"], beta)) for r in rows]
    y = [r["y"] for r in rows]
    base, trial = [metrics(y, [r["p"] for r in part]) for part in (rows, alt)]
    flips = sum(np.argmax(a["p"]) != np.argmax(b["p"]) for a, b in zip(rows, alt, strict=True))
    return dict(eligible=sum(r["edge"] is not None for r in rows),
                first_day=rows[0]["day"], last_day=rows[-1]["day"],
                picks_changed=int(flips), reference=base, candidate=trial,
                paired=paired(rows + alt, "reference", "candidate", replicates=2000))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=Path, required=True)
    parser.add_argument("--tff-2024", type=Path, required=True)
    parser.add_argument("--tff-2025", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inputs = {
        "shots": args.shots.read_bytes(), "tff_2024": args.tff_2024.read_bytes(),
        "tff_2025": args.tff_2025.read_bytes(),
    }
    frame = load().query("league == 'TR1'")
    standings = {
        "2023-24": archive_table(frame.query("season == '2023-24' and status == 'final'")),
        "2024-25": tff_table(inputs["tff_2024"], "2024-25"),
        "2025-26": tff_table(inputs["tff_2025"], "2025-26"),
    }
    index = source_index(inputs["shots"])
    dev = replay(frame, DEV, index, standings)
    beta = fit_beta(dev)
    result = dict(evidence_kind="retrospective_reconstruction", production_changed=False,
                  sha256={name: hashlib.sha256(blob).hexdigest() for name, blob in inputs.items()},
                  beta=beta, seasons={})
    for season in (DEV, *HOLDOUTS):
        rows = dev if season == DEV else replay(frame, season, index, standings)
        result["seasons"][season] = dict(
            role="development" if season == DEV else "test",
            statuses=frame[frame.season == season].status.value_counts().to_dict(),
            validated_prior_teams=sum(
                lookup_shots(index, standings, season, club, f"{season[:4]}-07-02") is not None
                for club in standings[prior(season)]
            ),
            **summary(rows, beta),
        )
    args.output.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
