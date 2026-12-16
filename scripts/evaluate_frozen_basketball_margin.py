"""Research-only paired replay of a frozen-margin residual correction."""

import argparse
from bisect import bisect_left, bisect_right, insort
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from bbtahmin.experiment_metrics import losses, validate
from bbtahmin.live_scorecard import _basketball_games, _retain_earliest

MINIMUM_PRIOR = 30
MARGIN_WEIGHT = .25


def candidate(rows):
    """Use only residuals whose saved final capture strictly preceded each freeze."""
    residuals = defaultdict(list)
    observed = iter(sorted(
        ((game.known_at, game.league, actual - margin)
         for game, margin, actual in rows if margin is not None and game.known_at is not None),
        key=lambda row: row[0],
    ))
    previous = next(observed, None)
    alternatives = [None] * len(rows)
    for idx in sorted(range(len(rows)), key=lambda i: rows[i][0].frozen_at):
        game, margin, _ = rows[idx]
        while previous is not None and previous[0] < game.frozen_at:
            _, league, residual = previous
            insort(residuals[league], residual)
            previous = next(observed, None)
        history = residuals[game.league]
        p = game.probabilities[0]
        active = margin is not None and len(history) >= MINIMUM_PRIOR
        if active:
            # Half credit if estimated margin plus a historical error is exactly zero.
            below = bisect_left(history, -margin)
            equal_end = bisect_right(history, -margin)
            above = len(history) - equal_end
            empirical = (above + .5 * (equal_end - below) + 1) / (len(history) + 2)
            p = (1 - MARGIN_WEIGHT) * p + MARGIN_WEIGHT * empirical
        alternatives[idx] = (p, active)
    return alternatives


def ledger(root):
    def read(path):
        return json.loads(path.read_bytes())

    basketball = root / "data/basketball_ledger"
    checks = [read(path) for path in sorted(basketball.glob("check_*.json"))]
    paths = set((basketball / "forecasts").glob("*.json"))
    references = {batch["record"].replace("\\", "/") for check in checks for batch in check["settlements"]}
    for folder in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        paths.update(path for path in (root / folder).glob("*.json")
                     if path.relative_to(root).as_posix() in references)
    records = [read(path) for path in sorted(paths)]
    games, cutoff, availability = _basketball_games(records, checks)
    frozen = {}
    for record in records:
        for item in record["forecasts"]:
            _retain_earliest(frozen, item["fixture"], record, item)
    finals = {(batch["forecast_sha256"], game["event_id"]): game
              for check in checks for batch in check["settlements"] for game in batch["games"]
              if game["status"] == "final"}
    rows = []
    for game in games:
        _, checksum, item = frozen[(game.league, game.event_id)]
        final = finals[(checksum, game.event_id)]
        rows.append((game, item["prediction"].get("fark"), final["actual_home"] - final["actual_away"]))
    return rows, cutoff, availability


def summarize(rows, alternatives, indices):
    outcomes = [rows[i][0].outcome for i in indices]
    ref = [rows[i][0].probabilities for i in indices]
    alt = [[alternatives[i][0], 1 - alternatives[i][0]] for i in indices]
    before = losses(*validate(outcomes, ref))
    after = losses(*validate(outcomes, alt))
    before[:, 2] /= 2
    after[:, 2] /= 2

    def metrics(values):
        return dict(correct=int(values[:, 0].sum()), accuracy=float(values[:, 0].mean()),
                    log_loss=float(values[:, 1].mean()), brier=float(values[:, 2].mean()))

    grouped = defaultdict(list)
    for offset, i in enumerate(indices):
        grouped[rows[i][0].frozen_at.date()].append(offset)
    days = [np.asarray(grouped[day]) for day in sorted(grouped)]
    rng = np.random.default_rng(20261214)
    delta = (after - before)[:, 0]
    sums = np.array([delta[x].sum() for x in days])
    sizes = np.array([len(x) for x in days])
    resamples = rng.integers(len(days), size=(2000, len(days)))
    acc_delta = sums[resamples].sum(axis=1) / sizes[resamples].sum(axis=1)
    return dict(n=len(indices), active=sum(alternatives[i][1] for i in indices),
                changed_picks=sum((ref[j][0] >= .5) != (alt[j][0] >= .5) for j in range(len(indices))),
                baseline=metrics(before), candidate=metrics(after),
                paired_accuracy_delta_ci95=np.quantile(acc_delta, [.025, .975]).tolist())


def run(root):
    rows, cutoff, availability = ledger(root)
    alternatives = candidate(rows)
    if not rows:
        raise ValueError("No scored frozen basketball forecasts")
    by_league = {}
    for league, counts in sorted(availability.items()):
        indices = [i for i, row in enumerate(rows) if row[0].league == league]
        by_league[league] = dict(pending=counts["pending"],
                                 **(summarize(rows, alternatives, indices) if indices else dict(n=0)))
    return dict(spec="frozen-basketball-margin-replay-v1", research_only=True,
                cutoff_utc=cutoff.isoformat(), min_prior_finals=MINIMUM_PRIOR, margin_weight=MARGIN_WEIGHT,
                script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                pooled=summarize(rows, alternatives, list(range(len(rows)))),
                by_league=by_league)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    print(json.dumps(run(args.root), indent=2, allow_nan=False))
