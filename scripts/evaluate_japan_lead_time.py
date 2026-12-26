"""Would a day-before forecast help in Japan, and could this season's games show it? Research only.

Design check, written after the numbers were first seen. Notes: docs/japan-lead-time.md.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from bbtahmin.ozellik import build_features  # noqa: E402
from scripts.evaluate_basketball_lead_time import (STALE, archive, as_known, compare, decide,  # noqa: E402
                                                   regional_probabilities, swap)

LEAGUES, SEASONS = ("JP_B1", "JP_B2"), ("2024-25", "2025-26", "2026-27")
OUTPUT = ROOT / "docs/kanit/japan_lead_time/result.json"
RUN_HOURS = (6.5, 9, 11, 13, 15)
# A result is taken as public this long after the start. Assumed, not measured.
GAME = pd.Timedelta(minutes=135)
SAMPLES, SEED = 4000, 20261223


def forecasts(league, season):
    games = archive(league)
    games = games[games.sezon <= season].reset_index(drop=True)
    x, test = build_features(games), (games.sezon == season).to_numpy()
    fresh, model = regional_probabilities(games, x, season)
    stale, other = regional_probabilities(games, swap(games, x, season, as_known(games, season, STALE)), season)
    if model != other:
        raise ValueError("The arms use different models")
    rows = games[test]
    return pd.DataFrame(dict(league=league, season=season, start=rows.tarih_utc, home=rows.ev, away=rows.dep,
                             day=rows.tarih_utc.dt.tz_convert("Asia/Tokyo").dt.strftime("%Y-%m-%d"),
                             y=(rows.ev_skor > rows.dep_skor).astype(int), fresh=fresh, stale=stale))


def visible(rows, hours=RUN_HOURS):
    """Share of games with a team's game in the 30 hours before whose result a run the UTC day before can see."""
    last, previous = {}, []
    for row in rows.sort_values("start").itertuples():
        seen = [last[key] for key in ((row.league, row.home), (row.league, row.away)) if key in last]
        if seen and row.start - max(seen) < pd.Timedelta(hours=30):
            previous.append((row.start, max(seen)))
        last[row.league, row.home] = last[row.league, row.away] = row.start
    share = {str(hour): float(np.mean([before + GAME <= start.floor("D") - pd.Timedelta(days=1) + pd.Timedelta(hours=hour)
                                       for start, before in previous])) if previous else None for hour in hours}
    return dict(games=len(previous), result_visible_by_run_hour_utc=share)


def power(rows, games, effect=1.):
    """Chance that a read of this many games passes, redrawing whole match dates."""
    def loss(p):
        return -np.log(np.where(rows.y == 1, p, 1 - p))
    change = loss(rows.fresh) - loss(rows.stale)
    correct = ((rows.fresh >= .5) == rows.y).astype(int) - ((rows.stale >= .5) == rows.y).astype(int)
    change = change - (1 - effect) * change.mean()
    days = pd.DataFrame(dict(day=rows.day, change=change, correct=correct, n=1)).groupby("day").sum()
    total, right, n = (days[name].to_numpy() for name in ("change", "correct", "n"))
    draw = np.random.default_rng(SEED).integers(len(days), size=(SAMPLES, max(2, round(games / n.mean()))))
    size = n[draw].sum(axis=1)
    mean = total[draw].sum(axis=1) / size
    error = np.sqrt(((total[draw] - mean[:, None] * n[draw]) ** 2).sum(axis=1)) / size
    return float(((mean + 1.96 * error < 0) & (right[draw].sum(axis=1) >= 0)).mean())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()
    rows = pd.concat([forecasts(league, season) for league in LEAGUES for season in SEASONS], ignore_index=True)
    groups = {"all": rows, "2024-26": rows[rows.season < "2026"], **dict(list(rows.groupby("season")))}
    result = dict(spec="japan-lead-time-v1", stale_days=STALE,
                  comparisons={name: dict(scores, decision=decide(scores)) for name, scores in
                               ((name, compare(part)) for name, part in groups.items())},
                  previous_day=visible(rows),
                  chance_to_pass={str(n): dict(effect_as_simulated=power(rows, n), half_the_effect=power(rows, n, .5))
                                  for n in (700, 1200, 1900, 3000, 5000)})
    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_text(json.dumps(result, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
