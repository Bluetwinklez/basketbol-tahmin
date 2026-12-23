"""Replay the scored live NBA forecasts with the results that were missing from the model.

PROTOCOL (written before computing the comparison)

Games: every live NBA forecast the scorecard already counts, on its earliest frozen record.
Arms, both through the production entry point, one fixture at a time:
    stale   data/maclar.parquet as committed: three games of 2026-27. It must reproduce the
            frozen probabilities; the largest gap is reported and any above 1e-6 stops the run.
    fresh   the same archive plus overlay games whose tipoff was at least four hours before the
            freeze. Four hours is a fixed allowance for the game to end and be captured.
Nothing is tuned: model choice, parameters and training seasons are production's. 2026-27 games
    enter features only. The fresh arm assumes the backlog was already filled.
Leakage: overlay rows were captured on 22 December, so capture time cannot be the filter here.
    The four-hour rule uses scheduled tipoff. Production also stops at the start of the
    fixture's UTC day.
Metrics: correct picks, accuracy, log loss, Brier (two-class sum), changed picks, and paired 95%
    intervals from 5,000 resamples of New York game days. Primary: fresh minus stale log loss.
    An interval that includes zero is not an improvement.

Only the production-selected score model is fitted; the unused logistic and boosting fits are
skipped to save time. The check against frozen probabilities covers that shortcut.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin import runtime_history, tahmin
from bbtahmin.check_delta import CheckReader
from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.quality import timestamp

LEDGER = Path("data/basketball_ledger")
OUTPUT = Path("docs/kanit/improvement/basketball/nba-fresh-history.json")
FINISH_HOURS = 4
REPLICATES = 5000
TOLERANCE = 1e-6


def finished_before(overlay, moment, hours=FINISH_HOURS):
    """Overlay games that had surely ended when the forecast was frozen."""
    return overlay[overlay.tarih_utc + pd.Timedelta(hours=hours) <= timestamp(moment)]


def scored_forecasts(ledger=LEDGER):
    """Earliest frozen record and final outcome of each scored NBA fixture."""
    records = [json.loads(p.read_text(encoding="utf8")) for p in sorted((ledger / "forecasts").glob("*.json"))]
    reader = CheckReader()
    checks = [reader.read(p) for p in sorted(ledger.glob("check_*.json"))]
    # Checks also settle records from older ledgers; those hold no NBA forecast.
    known = {record["payload_sha256"] for record in records}
    checks = [dict(c, settlements=[b for b in c["settlements"] if b["forecast_sha256"] in known]) for c in checks]
    games, _, _ = _basketball_games(records, checks)
    frozen = {}
    for record in records:
        for item in record["forecasts"]:
            key = item["fixture"]["league"], item["fixture"]["event_id"], timestamp(record["recorded_at_utc"])
            frozen[key] = item
    result = []
    for game in games:
        if game.league == "NBA":
            item = frozen[game.league, game.event_id, game.frozen_at]
            result.append(dict(fixture=item["fixture"], prediction=item["prediction"],
                               frozen_at=game.frozen_at, home_won=int(game.outcome == 0)))
    return sorted(result, key=lambda r: (r["fixture"]["start_utc"], r["fixture"]["event_id"]))


def predict(history, fixture):
    original = runtime_history.load, tahmin.fit_predict
    runtime_history.load = lambda path, *, as_of=None: history
    tahmin.fit_predict = lambda kind, x, y, train, validation, test, cols=None: (np.full(int(test.sum()), .5), {})
    try:
        result, = tahmin._tahmin_et("NBA", [(fixture["home"], fixture["away"])], fixture["start_utc"])
    finally:
        runtime_history.load, tahmin.fit_predict = original
    if result["model"] != "skor":
        raise ValueError("Production NBA model is no longer the score model")
    return result["ev_kazanir"]


def summarize(rows, y, arms):
    y = np.asarray(y)
    result = dict(arms={}, fresh_minus_stale={})
    for arm in ("stale", "fresh"):
        p = np.asarray(arms[arm])
        result["arms"][arm] = dict(metrics(y, np.column_stack((1 - p, p)))["all"], correct=int(((p >= .5) == y).sum()))
    test = paired(rows, "stale", "fresh", replicates=REPLICATES)
    stale, fresh = (np.asarray(arms[a]) >= .5 for a in ("stale", "fresh"))
    result["fresh_minus_stale"] = dict(
        changes=test["changes"], day_blocks=test["day_blocks"], changed_picks=int((stale != fresh).sum()),
        changed_picks_fresh_correct=int(((stale != fresh) & (fresh == y)).sum()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    base = pd.read_parquet("data/maclar.parquet")
    overlay = pd.read_parquet(runtime_history.NBA_PATH)
    forecasts = scored_forecasts()
    rows, arms, used, gaps = [], dict(stale=[], fresh=[]), [], []
    for number, forecast in enumerate(forecasts, 1):
        fixture = forecast["fixture"]
        known = finished_before(overlay, forecast["frozen_at"])
        histories = dict(stale=base, fresh=runtime_history.merge(base, runtime_history.new_nba(base, known)))
        used.append(len(known))
        day = timestamp(fixture["start_utc"]).tz_convert("America/New_York").strftime("%Y-%m-%d")
        for arm, history in histories.items():
            p = float(predict(history, fixture))
            arms[arm].append(p)
            rows.append(dict(event_id=fixture["event_id"], day=day, y=forecast["home_won"], variant=arm, p=[1 - p, p]))
        gaps.append(abs(arms["stale"][-1] - forecast["prediction"]["ev_kazanir"]))
        if gaps[-1] > TOLERANCE:
            raise ValueError(f"Stale replay does not reproduce frozen forecast {fixture['event_id']}: {gaps[-1]}")
        print(f"{number}/{len(forecasts)}", flush=True)
    result = dict(
        games=len(forecasts), first_freeze_utc=min(f["frozen_at"] for f in forecasts).isoformat(),
        last_freeze_utc=max(f["frozen_at"] for f in forecasts).isoformat(),
        frozen_passing_data_gate=sum(bool(f["prediction"].get("selection_eligible")) for f in forecasts),
        largest_gap_to_frozen_probability=max(gaps), overlay_games_used=dict(min=min(used), max=max(used)),
        comparison=summarize(rows, [f["home_won"] for f in forecasts], arms),
        forecasts=[dict(event_id=f["fixture"]["event_id"], home=f["fixture"]["home"], away=f["fixture"]["away"],
                        start_utc=f["fixture"]["start_utc"], frozen_at_utc=f["frozen_at"].isoformat(),
                        home_won=f["home_won"], stale=s, fresh=r)
                   for f, s, r in zip(forecasts, arms["stale"], arms["fresh"])],
        bootstrap=dict(replicates=REPLICATES, block="New York game day"),
        inputs={str(p.as_posix()): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (Path("data/maclar.parquet"), runtime_history.NBA_PATH)},
        note="Retrospective replay of a data repair. Frozen forecasts and their published scores are unchanged.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k != "forecasts"}, indent=2))


if __name__ == "__main__":
    main()
