"""Count settled priced games and read the fixed model-market blend against the model alone.

Registration: docs/market-comparison.md. No published forecast, pick or default changes.
"""
import argparse
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.data import write_json
from bbtahmin.live_scorecard import _basketball_games, _football_games
from bbtahmin.market_join import MarketBook, fixed_blend
from bbtahmin.odds import MARKET_BLEND_MODEL_WEIGHT
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, save_new
from scripts.live_scorecard import load_inputs

REPO = Path(__file__).resolve().parents[1]
ROOT = Path("data/market_comparison")
# Registered before the first counted game. A change needs a new output directory and registration.
START = "2026-12-24T00:00:00+00:00"
PRIMARY_GAMES = 500
MODEL_WEIGHT = 0.10
SPORTS = ("basketball", "football")
SEED = 20261222
REPLICATES = 4000


def settled_rows(games, book, start):
    """Settled games from the start time with a bulletin price, by start, league and event ID.

    Odds stored in a forecast are ignored: only an archived capture before the start counts.
    Also returns the number of settled games and the join status counts.
    """
    due = sorted((game for game in games if game.start >= start),
                 key=lambda game: (game.start, game.league, game.event_id))
    rows = []
    for game in due:
        quote = book.quote(game.fixture, game.start)
        if quote is None:
            continue
        market = quote.probabilities()
        rows.append(dict(
            league=game.league, event_id=game.event_id, start_utc=game.start.isoformat(),
            date=game.start.date().isoformat(), outcome=game.outcome,
            forecast_recorded_at_utc=game.frozen_at.isoformat(), price_captured_at_utc=quote.captured_at.isoformat(),
            price_after_forecast=bool(quote.captured_at > game.frozen_at), bulletin_event_id=quote.bulletin_event_id,
            decimal_odds=list(quote.prices), model=list(game.probabilities),
            blend=list(fixed_blend(game.probabilities, market))))
    return rows, len(due), book.coverage()


def date_interval(delta, dates):
    """Mean paired difference with a 95% bootstrap interval that resamples UTC start dates."""
    _, codes = np.unique(np.asarray(dates), return_inverse=True)
    counts, sums = np.bincount(codes), np.bincount(codes, weights=delta)
    draws = np.random.default_rng(SEED).integers(0, len(counts), (REPLICATES, len(counts)))
    samples = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    low, high = np.quantile(samples, [.025, .975])
    return dict(delta=float(delta.mean()), ci95=[float(low), float(high)])


def measure(rows):
    """Log loss of both arms and their paired difference, resampling UTC start dates."""
    if not rows:
        return dict(games=0)
    loss = {arm: -np.log(np.clip([row[arm][row["outcome"]] for row in rows], 1e-15, 1)) for arm in ("model", "blend")}
    after = [row for row in rows if row["price_after_forecast"]]
    return dict(games=len(rows), dates=len({row["date"] for row in rows}),
                prices_captured_after_forecast=len(after),
                leagues=dict(sorted(Counter(row["league"] for row in rows).items())),
                log_loss={arm: float(values.mean()) for arm, values in loss.items()},
                blend_minus_model=date_interval(loss["blend"] - loss["model"], [row["date"] for row in rows]))


def primary_read(path, sport, rows, clock):
    """The one registered read per sport: the first 500 games, written once and never recomputed."""
    if path.exists():
        return checked(json.loads(path.read_text(encoding="utf-8")))
    if len(rows) < PRIMARY_GAMES:
        return None
    chosen = rows[:PRIMARY_GAMES]
    result = measure(chosen)
    return save_new(path, dict(
        spec="market-comparison-primary-read-v1", sport=sport, read_at_utc=clock.isoformat(), start_utc=START,
        model_weight=MODEL_WEIGHT, result=result,
        decision=dict(passed=result["blend_minus_model"]["ci95"][1] < 0), games=chosen))


def markdown(report):
    lines = ["# Fixed model-market blend comparison", "",
             f"Checked {report['checked_at_utc'][:16].replace('T', ' ')} UTC. Games starting from "
             f"{report['start_utc'][:10]}. Blend: {report['model_weight']:.0%} model, "
             f"{1 - report['model_weight']:.0%} de-margined bulletin price. Each price was captured before "
             "the start, often after the forecast was recorded."]
    for sport, row in report["sports"].items():
        lines += ["", f"## {sport.capitalize()}", "",
                  f"Settled: {row['settled']}. Priced: {row['priced']['games']} of {PRIMARY_GAMES}."]
        primary = row["primary_read"]
        if primary:
            lines.append(f"**Primary read ({primary['read_at_utc'][:10]}): "
                         f"{'passed' if primary['decision']['passed'] else 'not passed'}.** Later numbers are "
                         "descriptive.")
        else:
            lines.append(f"Descriptive only until the one read at {PRIMARY_GAMES} priced games.")
        for title, result in (("All priced games", row["priced"]), ("Primary read", primary and primary["result"])):
            if result and result["games"]:
                change = result["blend_minus_model"]
                lines.append(
                    f"- {title}: {result['games']} games on {result['dates']} dates, "
                    f"{result['prices_captured_after_forecast']} priced after the forecast. Log loss model "
                    f"{result['log_loss']['model']:.5f}, blend {result['log_loss']['blend']:.5f}, blend minus model "
                    f"{change['delta']:+.5f} [{change['ci95'][0]:+.5f}, {change['ci95'][1]:+.5f}].")
        if row["coverage"]:
            lines += ["", "| League | Settled | In bulletin | Priced | Reasons not priced |", "|---|---:|---:|---:|---|"]
            for league, cover in row["coverage"].items():
                reasons = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in cover["reasons"].items())
                lines.append(f"| {league} | {cover['games']} | {cover['in_bulletin']} | {cover['matched']} | "
                             f"{reasons or 'none'} |")
    return "\n".join(lines + ["", "Research only. The published forecasts do not change.", ""])


def run(output=ROOT, *, root=REPO, now=None, start=START):
    """now and start are for tests. The command line always uses the real clock and START."""
    if MARKET_BLEND_MODEL_WEIGHT != MODEL_WEIGHT:
        raise ValueError("The blend weight differs from the registered weight")
    root, output = Path(root), Path(output)
    clock = timestamp(now or pd.Timestamp.now(tz="UTC"))
    inputs = load_inputs(root)
    basketball, football = inputs[:2], inputs[2:5]
    games = dict(basketball=_basketball_games(*basketball)[0], football=_football_games(*football)[0])
    fixtures = dict(basketball=[item["fixture"] for record in basketball[0] for item in record["forecasts"]],
                    football=[record["fixture"] for record in football[0]])
    sports = {}
    for sport in SPORTS:
        book = MarketBook(sport, inputs[5][sport], fixtures[sport])
        rows, settled, coverage = settled_rows(games[sport], book, timestamp(start))
        sports[sport] = dict(settled=settled, priced=measure(rows), coverage=coverage,
                             skipped_snapshots=book.skipped_snapshots,
                             primary_read=primary_read(output / sport / "primary_read.json", sport, rows, clock))
    report = dict(spec="market-comparison-report-v1", checked_at_utc=clock.isoformat(),
                  start_utc=timestamp(start).isoformat(), model_weight=MODEL_WEIGHT,
                  primary_games=PRIMARY_GAMES, sports=sports, production_default_changed=False)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "latest.json", report)
    (output / "latest.md").write_text(markdown(report), encoding="utf-8", newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    report = run(parser.parse_args().output)
    summary = "### Model-market blend comparison\n\n" + "".join(
        f"{sport.capitalize()}: {row['priced']['games']} of {PRIMARY_GAMES} priced, {row['settled']} settled, "
        f"primary read {'done' if row['primary_read'] else 'not yet'}.\n" for sport, row in report["sports"].items())
    print(summary, end="")
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(summary)


if __name__ == "__main__":
    main()
