"""Preview BSL settlement coverage in memory; never mutate a ledger or scorecard."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from bbtahmin.live_scorecard import _basketball_games, _group, expanding_rates
from scripts.audit_bsl_pending_rounds import LEAGUE, read, replay


def overlay(checks, verified, clock):
    """Append a single ephemeral report for the scorer, refusing duplicate finals."""
    if not verified:
        return checks
    prior = {(b["forecast_sha256"], g["event_id"]) for check in checks for b in check["settlements"]
             for g in b["games"] if g["status"] == "final"}
    grouped = defaultdict(list)
    for checksum, game in verified:
        identity = checksum, game["event_id"]
        if identity in prior or game["status"] != "final":
            raise ValueError("Duplicate or non-final overlay game")
        prior.add(identity)
        grouped[checksum].append(game)
    addition = dict(spec="daily-research-v1", checked_at_utc=clock,
                    settlements=[dict(forecast_sha256=digest, checked_at_utc=clock, games=games)
                                 for digest, games in sorted(grouped.items())])
    return [*checks, addition]


def summary(games):
    group = _group(games, expanding_rates(games, 2), "basketball")["model"]
    group["correct"] = round(group["n"] * group["accuracy"]) if group["n"] else 0
    return group


def run(root, evidence):
    data = root / "data/basketball_ledger"
    checks = [read(p) for p in sorted(data.glob("check_*.json"))]
    records = set((data / "forecasts").glob("*.json"))
    refs = {batch["record"].replace("\\", "/") for check in checks for batch in check["settlements"]}
    for folder in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        records.update(p for p in (root / folder).glob("*.json") if p.relative_to(root).as_posix() in refs)
    frozen = [read(p) for p in sorted(records)]
    verified = []
    audit = replay(root, evidence, verified)
    before, _, pending_before = _basketball_games(frozen, checks)
    after, _, pending_after = _basketball_games(frozen, overlay(checks, verified, audit["clock_utc"]))
    old = {(g.league, g.event_id): g for g in before}
    new = {(g.league, g.event_id): g for g in after}
    if any(new.get(k) != v for k, v in old.items()) or len(new) - len(old) != len(verified):
        raise ValueError("Overlay changed existing cohort facts")
    if any(key[0] != LEAGUE for key in new.keys() - old.keys()):
        raise ValueError("Overlay changed non-BSL coverage")
    return dict(spec="bsl-scorecard-overlay-preview-v1", production_changed=False,
                audit_observed_at_utc=audit["clock_utc"], source_sha256=audit["source_sha256"],
                added=len(verified), basketball_before=summary(before), basketball_preview=summary(after),
                bsl=dict(metrics=summary([g for g in after if g.league == LEAGUE]),
                         pending_before=pending_before[LEAGUE]["pending"],
                         pending_preview=pending_after[LEAGUE]["pending"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.repository, args.evidence), indent=2, allow_nan=False))
