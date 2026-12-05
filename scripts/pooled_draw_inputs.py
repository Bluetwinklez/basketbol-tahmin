"""Rebuild pooled draw research inputs from the production opponent algorithm."""

import json
from pathlib import Path

from bbtahmin.football.challenger import fit
from bbtahmin.football.data import load
from scripts.evaluate_football_draw import LEAGUES
from scripts.evaluate_football_refit_cadence import cutoffs

LABELS = ("home", "draw", "away")
SEASONS = ("2024-25", "2025-26", "2026-27")


def replay():
    frame = load()
    target = frame.loc[
        frame.league.isin(LEAGUES)
        & frame.season.isin(SEASONS)
        & (frame.date <= "2026-12-05")
    ].copy()
    target["forecast_day"] = target.date.map(lambda d: cutoffs(d, 1)["daily"])
    target["training_day"] = target.forecast_day.str[:7] + "-01"
    rows, skipped = [], []
    for (league, cutoff), group in target.groupby(
        ["league", "training_day"], sort=True
    ):
        model = fit(frame, league, cutoff, "opponent")
        for g in group.sort_values(["date", "event_id"]).itertuples():
            identity = dict(
                event_id=g.event_id,
                league=league,
                season=g.season,
                day=g.date,
                home=g.home,
                away=g.away,
                forecast_day=g.forecast_day,
                training_day=cutoff,
            )
            if g.status != "final":
                skipped.append(dict(**identity, reason=g.status))
                continue
            pred = model.predict(g.home, g.away)
            if pred["issues"]:
                skipped.append(dict(**identity, reason="; ".join(pred["issues"])))
                continue
            h, a = int(g.home_goals), int(g.away_goals)
            rows.append(
                dict(
                    **identity,
                    h=h,
                    a=a,
                    y=0 if h > a else 2 if a > h else 1,
                    p=[float(pred["probabilities"][x]) for x in LABELS],
                    lh=float(pred["expected_home_goals"]),
                    la=float(pred["expected_away_goals"]),
                    source=g.source_url,
                )
            )
    return rows, skipped


def write_lines(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)


if __name__ == "__main__":
    import sys

    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    data, excluded = replay()
    write_lines(dest / "archive-inputs.jsonl", data)
    write_lines(dest / "archive-skips.jsonl", excluded)
    print("Retained", len(data), "excluded", len(excluded))
