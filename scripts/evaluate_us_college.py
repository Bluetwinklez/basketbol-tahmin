"""Score US college basketball (men) once, as fixed in docs/us-college.md.

The repository and its logs are public. Only aggregates are written or printed, and only as the last
step; any other failure is reported by type and code position, because its message could quote a game.
"""
import argparse
import json
import math
import os
import re
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from bbtahmin import competition_model  # noqa: E402
from bbtahmin.evaluation import metrics, paired  # noqa: E402
from bbtahmin.target_picks import TOLERANCE, wilson  # noqa: E402
from bbtahmin.veri import ncaa  # noqa: E402

SPEC, PROTOCOL = "us-college-v1", "docs/us-college.md"
NEWEST_COMPLETED, CURRENT = "2025-26", "2026-27"
MIN_GAMES, MIN_ALL, MIN_RECENT, TARGET = 500, 100, 20, .70
THRESHOLDS = (.75, .80, .85)
REPLICATES, SEED = 10000, 20261222
# Smaller cells show their count only: one game's loss would give away its probability.
MIN_CELL = 10
HIDDEN = ("—", "—")
PARTS = {10: "november_and_earlier", 11: "november_and_earlier", 12: "december", 1: "january", 2: "february"}
LATE = "march_and_later"

COUNTS = {"kept", "neutral", "time_to_be_decided", "not_final", "exhibition", "not_division_one"}
KEYS = COUNTS | set(PARTS.values()) | {
    LATE, "spec", "protocol", "run_date_utc", "api_calls", "source", "scored_seasons", "serve_bar", "list_bar",
    "passed", "conditions", "enough_games", "log_loss_beats_baseline", "picks_not_below_always_home",
    "completed_picks", "recent_picks", "completed", "current", "recent", "by_season", "by_part", "market", "cutoff",
    "n", "model", "baseline", "always_home_correct", "model_correct", "accuracy", "log_loss", "brier",
    "log_loss_difference", "delta", "interval_95", "day_blocks", "picks", "minimum", "hits", "hit_rate", "wilson_95",
    "calibration", "lower", "upper", "mean_probability", "home_win_rate", "neutral_not_scored",
    "starts_00_to_03_utc", "team_games_sharing_utc_day"}
LISTS = {"scored_seasons": 9, "interval_95": 2, "wilson_95": 2, "picks": len(THRESHOLDS), "calibration": 10}
SEASON = re.compile(r"20\d\d-\d\d")
DATE = re.compile(r"20\d\d-\d\d-\d\d")


def home_rate(frame):
    """Home win rate of non-neutral games on earlier UTC days, for every row."""
    day = frame.tarih_utc.dt.floor("D")
    home = ~frame.tarafsiz_saha.astype(bool)
    daily = pd.DataFrame(dict(wins=(frame.ev_skor > frame.dep_skor) & home, games=home)).astype(int).groupby(day).sum()
    before = daily.cumsum() - daily
    return day.map(before.wins / before.games.where(before.games > 0))


def score(frame, market):
    """walk_forward output with baseline, market probability and strata. Stays in memory."""
    rows = competition_model.walk_forward(ncaa.CODE, frame)
    if not len(rows):
        raise ncaa.SourceError("Too few games to score a season")
    facts = pd.DataFrame(dict(
        mac_id=frame.mac_id, baseline=home_rate(frame), neutral=frame.tarafsiz_saha.astype(bool),
        day=frame.tarih_utc.dt.strftime("%Y-%m-%d"), hour=frame.tarih_utc.dt.hour,
        part=frame.tarih_utc.dt.month.map(lambda month: PARTS.get(month, LATE)),
        market=frame.mac_id.map(market).astype(float)))
    return rows.merge(facts, on="mac_id", validate="one_to_one")


def correct(rows):
    return int(((rows.p >= .5) == rows.y).sum())


def measures(rows, column="p"):
    return metrics(rows.y, rows[column]) if len(rows) >= MIN_CELL else dict(n=len(rows))


def picks(rows, minimum=THRESHOLDS[0]):
    """Games whose favourite has at least the minimum probability; a tie favours the home side."""
    part = rows[np.maximum(rows.p, 1 - rows.p) >= minimum - TOLERANCE]
    n = len(part)
    if n < MIN_CELL:
        return dict(minimum=minimum, n=n)
    hits = correct(part)
    return dict(minimum=minimum, n=n, hits=hits, hit_rate=hits / n, wilson_95=wilson(hits / n, n))


def calibration(rows):
    band = np.minimum((rows.p * 10 + TOLERANCE).astype(int), 9)
    result = []
    for i, part in rows.groupby(band):
        cell = dict(lower=int(i) / 10, upper=(int(i) + 1) / 10, n=len(part))
        if len(part) >= MIN_CELL:
            cell.update(mean_probability=float(part.p.mean()), home_win_rate=float(part.y.mean()))
        result.append(cell)
    return result


def report(rows):
    result = dict(n=len(rows), model=measures(rows), baseline=measures(rows, "baseline"),
                  picks=[picks(rows, minimum) for minimum in THRESHOLDS])
    if len(rows) >= MIN_CELL:
        result.update(model_correct=correct(rows), always_home_correct=int(rows.y.sum()))
    return result


def compare(rows):
    """Log loss, model minus baseline, with the paired interval over UTC match dates."""
    records = rows[["mac_id", "y", "day", "p"]]
    compared = paired(records.assign(p=rows.baseline), records, replicates=REPLICATES, seed=SEED)
    loss = compared["changes"]["log_loss"]
    return dict(delta=loss["delta"], interval_95=loss["day_block_95_interval"], day_blocks=compared["day_blocks"])


def judge(rows):
    """Both bars and the descriptive tables, from non-neutral scored games."""
    completed, current = rows[rows.sezon <= NEWEST_COMPLETED], rows[rows.sezon == CURRENT]
    recent = rows[rows.sezon >= NEWEST_COMPLETED]
    if len(completed) < MIN_CELL:
        raise ncaa.SourceError("Too few scored games in completed seasons")
    difference = compare(completed)
    serve = dict(enough_games=len(completed) >= MIN_GAMES,
                 log_loss_beats_baseline=difference["interval_95"][1] < 0,
                 picks_not_below_always_home=correct(completed) >= int(completed.y.sum()))
    every, late = picks(completed), picks(recent)
    listed = dict(completed_picks=every["n"] >= MIN_ALL and every["wilson_95"][0] >= TARGET,
                  recent_picks=late["n"] >= MIN_RECENT and late["hit_rate"] >= TARGET)
    priced = completed[completed.market.notna()]
    return dict(
        serve_bar=dict(passed=all(serve.values()), conditions=serve),
        list_bar=dict(passed=all(listed.values()), conditions=listed),
        completed=dict(**report(completed), log_loss_difference=difference, calibration=calibration(completed)),
        current=report(current), recent=dict(n=len(recent), picks=[late]),
        by_season={season: report(part) for season, part in rows.groupby("sezon")},
        by_part={part: report(games) for part, games in completed.groupby("part")},
        market=dict(n=len(priced), model=measures(priced), market=measures(priced, "market")))


def shared_days(frame):
    """Team games on a UTC day on which the same team already played."""
    day = frame.tarih_utc.dt.floor("D")
    sides = pd.concat([pd.DataFrame(dict(team=frame[side], day=day)) for side in ("ev", "dep")])
    return int(sides.duplicated().sum())


def evaluate(frame, counts, market, calls, today):
    rows = score(frame, market)
    scored = rows[~rows.neutral].reset_index(drop=True)
    return dict(
        spec=SPEC, protocol=PROTOCOL, run_date_utc=today, api_calls=calls, source=counts,
        scored_seasons=sorted(scored.sezon.unique()), neutral_not_scored=int(rows.neutral.sum()),
        cutoff=dict(starts_00_to_03_utc=int((scored.hour < 3).sum()), team_games_sharing_utc_day=shared_days(frame)),
        **judge(scored))


def check_output(value, key=None):
    """Refuse every field that is not a known aggregate. The message does not name the field."""
    refused = ncaa.SourceError("Refused an output field that is not a listed aggregate")
    if isinstance(value, dict):
        # Every group that holds measurements states its size; a small one may state nothing more.
        size = value.get("n")
        measured = set(value) - {"n", "minimum", "lower", "upper"}
        if type(size) is int and size < MIN_CELL and any(
                not isinstance(value[name], (dict, list)) for name in measured):
            raise refused
        for name, item in value.items():
            if not isinstance(name, str) or not (name in KEYS or SEASON.fullmatch(name)):
                raise refused
            check_output(item, name)
    elif isinstance(value, list):
        if key not in LISTS or len(value) > LISTS[key] or any(isinstance(item, list) for item in value):
            raise refused
        for item in value:
            check_output(item, key)
    elif isinstance(value, str):
        fixed = {"spec": SPEC, "protocol": PROTOCOL}
        pattern = {"scored_seasons": SEASON, "run_date_utc": DATE}.get(key)
        if value != fixed.get(key) and not (pattern and pattern.fullmatch(value)):
            raise refused
    elif type(value) not in (bool, int, float) or not math.isfinite(value):
        raise refused


def percent(value):
    return f"{100 * value:.1f}%"


def line(name, row):
    if "log_loss" not in row["model"]:
        return f"| {name} | {row['n']} | — | — | — | — | — |"
    model, pick = row["model"], row["picks"][0]
    listed = f"{pick['hits']}/{pick['n']} ({percent(pick['hit_rate'])})" if "hits" in pick else f"{pick['n']} picks"
    return (f"| {name} | {row['n']} | {percent(model['accuracy'])} | {percent(row['always_home_correct'] / row['n'])} | "
            f"{model['log_loss']:.4f} | {row['baseline']['log_loss']:.4f} | {listed} |")


def summary(result):
    """Markdown built only from the checked result."""
    check_output(result)
    low, high = result["completed"]["log_loss_difference"]["interval_95"]
    text = ["# US college basketball (men), retrospective", "",
            f"Protocol: {PROTOCOL}. Run on {result['run_date_utc']}, {result['api_calls']} API calls.", ""]
    for bar, name in (("serve_bar", "Serve bar"), ("list_bar", "List bar")):
        conditions = ", ".join(f"{key.replace('_', ' ')}: {'yes' if value else 'no'}"
                               for key, value in result[bar]["conditions"].items())
        text.append(f"- {name}: **{'passed' if result[bar]['passed'] else 'failed'}** ({conditions})")
    text += [f"- Log loss, model minus baseline: {result['completed']['log_loss_difference']['delta']:.4f} "
             f"[{low:.4f}, {high:.4f}]", "",
             "| Games | n | Accuracy | Always home | Log loss | Baseline | Picks at 75% |",
             "|---|---:|---:|---:|---:|---:|---:|",
             line("Completed seasons", result["completed"])]
    text += [line(season, row) for season, row in result["by_season"].items()]
    text += [line(part.replace("_", " "), row) for part, row in result["by_part"].items()]
    text += ["", "| Minimum probability, completed seasons | Picks | Correct | 95% interval |", "|---|---:|---:|---:|"]
    for row in result["completed"]["picks"]:
        shown = (percent(row["hit_rate"]), " to ".join(percent(v) for v in row["wilson_95"])) if "hits" in row else HIDDEN
        text.append(f"| {percent(row['minimum'])} | {row['n']} | {shown[0]} | {shown[1]} |")
    text += ["", "| Home probability | Games | Mean | Home wins |", "|---|---:|---:|---:|"]
    for row in result["completed"]["calibration"]:
        shown = (percent(row["mean_probability"]), percent(row["home_win_rate"])) if "home_win_rate" in row else HIDDEN
        text.append(f"| {percent(row['lower'])} to {percent(row['upper'])} | {row['n']} | {shown[0]} | {shown[1]} |")
    market = result["market"]
    if "log_loss" in market["model"]:
        text += ["", f"On {market['n']} games with both moneylines: model {percent(market['model']['accuracy'])}, log loss "
                 f"{market['model']['log_loss']:.4f}; market {percent(market['market']['accuracy'])}, "
                 f"{market['market']['log_loss']:.4f}. The lines are possibly closing lines, which flatters the market."]
    text += ["", f"Neutral games not scored: {result['neutral_not_scored']}.", ""]
    return "\n".join(text)


def run(output, client, now):
    files = output / "result.json", output / "summary.md"
    if any(path.exists() for path in files):
        raise ncaa.SourceError("The output exists; the protocol allows one run")
    frame, counts, market = ncaa.collect(client, now)
    result = evaluate(frame, counts, market, client.calls, now.strftime("%Y-%m-%d"))
    check_output(result)
    texts = json.dumps(result, indent=2, allow_nan=False) + "\n", summary(result)
    output.mkdir(parents=True, exist_ok=True)
    for path, text in zip(files, texts):
        path.write_text(text, encoding="utf-8", newline="\n")
    print(texts[1])


def guarded(work):
    """Run work; print our own errors in full and any other only by type and code position."""
    try:
        work()
        return
    except ncaa.SourceError as error:
        message = str(error)
    except Exception as error:
        places = [f"{Path(item.filename).name}:{item.lineno}" for item in traceback.extract_tb(error.__traceback__)]
        message = f"{type(error).__name__} at {' > '.join(places[-6:])} (message withheld)"
    # Raised outside the except blocks, so the original exception is not chained.
    raise SystemExit(f"Failed before any metric was printed: {message}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Folder for result.json and summary.md")
    options = parser.parse_args()
    from threadpoolctl import threadpool_limits

    def work():
        with threadpool_limits(limits=1):
            run(options.output, ncaa.Client(os.environ.pop("CBBD_API_KEY", "")), pd.Timestamp.now(tz="UTC"))
    guarded(work)


if __name__ == "__main__":
    main()
