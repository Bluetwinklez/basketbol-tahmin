"""Research replay on immutable football forecasts with official promotion groups."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
from bbtahmin.live_scorecard import _football_games

# Conservative availability bounds after the governing bodies published the lists.
GROUPS = {
    "EN1": ("2026-07-01", {"coventry city fc", "ipswich town fc", "hull city afc"}),
    "FR1": ("2026-06-01", {"es troyes ac", "le mans fc"}),
    "TR1": ("2026-06-01", {"bb erzurumspor", "amed", "corum"}),
}


def orientation(fixture, frozen_at):
    group = GROUPS.get(fixture["league"])
    if group is None or fixture["season"] != "2026-27":
        return None
    available, clubs = group
    if frozen_at <= pd.Timestamp(available, tz="UTC"):
        return None
    home, away = fixture["home"] in clubs, fixture["away"] in clubs
    return (0 if home else 2) if home != away else None


def forecast(game, side, previous):
    if side is None:
        return game.probabilities, 0
    histories = [(g, s) for g, s in previous if s is not None
                 and g.known_at is not None and g.known_at < game.frozen_at]
    n = len(histories)
    if n < 12:
        return game.probabilities, n
    expected, actual = np.full(3, 10.0), np.full(3, 10.0)
    for g, s in histories:
        expected += g.probabilities if s == 0 else g.probabilities[::-1]
        actual[g.outcome if s == 0 else 2 - g.outcome] += 1
    ratio = actual / expected
    adjusted = np.asarray(game.probabilities) * (ratio if side == 0 else ratio[::-1])
    return tuple((adjusted / adjusted.sum()).tolist()), n


def metrics(rows, arm):
    if not rows:
        return {"n": 0}
    outcomes = np.array([r[0].outcome for r in rows])
    probabilities = np.array([r[0].probabilities if arm == "reference" else r[2] for r in rows])
    selected = probabilities.argmax(axis=1)
    return {
        "n": len(rows), "correct": int(sum(selected == outcomes)),
        "draws": int(sum(outcomes == 1)), "draw_picks": int(sum(selected == 1)),
        "brier": float(np.square(probabilities - np.eye(3)[outcomes]).sum(axis=1).mean()),
        "log_loss": float(-np.log(probabilities[np.arange(len(rows)), outcomes].clip(1e-15)).mean()),
    }


def run(root):
    ledger = root / "data/football_ledger"
    records = [json.loads(p.read_text(encoding="utf8")) for p in sorted((ledger / "forecasts").glob("*.json"))]
    latest = json.loads((ledger / "latest.json").read_text(encoding="utf8"))
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    games, cutoff, _, _ = _football_games(records, latest, evidence)
    fixtures = {(r["fixture"]["league"], r["fixture"]["event_id"]): r["fixture"] for r in latest["forecasts"]}
    tagged = [(g, orientation(fixtures[g.league, g.event_id], g.frozen_at)) for g in games]
    groups = defaultdict(list)
    for game, side in tagged:
        out, n = forecast(game, side, tagged)
        for key in ["all", game.league] + (["promoted-v-established"] if side is not None else []):
            groups[key].append((game, side, out, n))
    return {"cutoff": cutoff.isoformat(), "groups": {
        key: {
            "reference": metrics(rows, "reference"), "candidate": metrics(rows, "candidate"),
            "active": sum(r[1] is not None and r[3] >= 12 for r in rows),
            "flips": int(sum(np.argmax(r[0].probabilities) != np.argmax(r[2]) for r in rows)),
        } for key, rows in sorted(groups.items())
    }}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    print(json.dumps(run(parser.parse_args().root), sort_keys=True))
