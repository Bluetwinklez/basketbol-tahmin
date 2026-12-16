"""Read-only replay of a league-level home-bias correction."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from bbtahmin.live_scorecard import _basketball_games

MIN_PRIOR = 20
PRIOR_PER_SIDE = 10


def adjust(game, history):
    earlier = [g for g in history
               if g.league == game.league and g.event_id != game.event_id
               and g.known_at is not None and g.known_at < game.frozen_at]
    if len(earlier) < MIN_PRIOR:
        return game.probabilities, len(earlier)
    n = len(earlier)
    home = sum(g.outcome == 0 for g in earlier)
    expected_home = sum(g.probabilities[0] for g in earlier)
    h = game.probabilities[0] * (PRIOR_PER_SIDE + home) / (PRIOR_PER_SIDE + expected_home)
    a = game.probabilities[1] * (PRIOR_PER_SIDE + n - home) / (PRIOR_PER_SIDE + n - expected_home)
    return (h / (h + a), a / (h + a)), n


def read_games(root):
    def read(path):
        return json.loads(path.read_bytes())

    ledger = root / "data/basketball_ledger"
    checks = [read(p) for p in sorted(ledger.glob("check_*.json"))]
    paths = set((ledger / "forecasts").glob("*.json"))
    names = {batch["record"].replace("\\", "/") for c in checks for batch in c["settlements"]}
    for folder in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        paths.update(p for p in (root / folder).glob("*.json") if p.relative_to(root).as_posix() in names)
    return _basketball_games([read(p) for p in sorted(paths)], checks)


def summarize(rows):
    y = np.asarray([r[0].outcome for r in rows])
    before = np.asarray([r[0].probabilities for r in rows])
    after = np.asarray([r[1] for r in rows])

    def stats(p):
        return dict(correct=int((p.argmax(axis=1) == y).sum()),
                    log_loss=float(-np.log(p[np.arange(len(y)), y].clip(1e-15)).mean()),
                    brier=float(np.square(p[:, 0] - (y == 0)).mean()))

    days = defaultdict(list)
    delta = (after.argmax(axis=1) == y).astype(int) - (before.argmax(axis=1) == y)
    for index, r in enumerate(rows):
        days[r[0].frozen_at.date()].append(index)
    sums = np.asarray([delta[days[d]].sum() for d in sorted(days)])
    sizes = np.asarray([len(days[d]) for d in sorted(days)])
    sample = np.random.default_rng(20261216).integers(len(days), size=(2000, len(days)))
    ci = np.quantile(sums[sample].sum(axis=1) / sizes[sample].sum(axis=1), [.025, .975])
    return dict(n=len(rows), active=sum(r[2] >= MIN_PRIOR for r in rows),
                flips=int((before.argmax(axis=1) != after.argmax(axis=1)).sum()),
                reference=stats(before), candidate=stats(after), paired_accuracy_ci=ci.tolist())


def run(root):
    games, cutoff, availability = read_games(root)
    groups = defaultdict(list)
    for game in games:
        row = (game, *adjust(game, games))
        groups["all"].append(row)
        groups[game.league].append(row)
    return dict(cutoff=cutoff.isoformat(), availability=availability,
                results={key: summarize(rows) for key, rows in sorted(groups.items())})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    print(json.dumps(run(cli.parse_args().root), sort_keys=True))
