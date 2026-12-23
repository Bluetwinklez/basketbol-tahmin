"""Write the scorecard from the repository's existing local ledgers."""

import argparse
import json
import sys
from pathlib import Path


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _snapshots(folder):
    # Unreadable files become None, which the join counts as skipped.
    for path in sorted(folder.glob("iddaa_*.json")):
        try:
            yield _read(path)
        except ValueError:
            yield None


POLICY = "docs/kanit/target_picks/policy.json"


def load_inputs(root):
    """Parsed local ledgers in the argument order of build_scorecard."""
    from bbtahmin.check_delta import CheckReader
    from bbtahmin.football.fixture_confirmation import read_settlement_evidence, SETTLEMENT_FILE

    basketball = root / "data/basketball_ledger"
    football = root / "data/football_ledger"
    reader = CheckReader()
    basketball_checks = [reader.read(path) for path in sorted(basketball.glob("check_*.json"))]
    basketball_paths = set((basketball / "forecasts").glob("*.json"))
    # Daily basketball checks also settle frozen records from these two older ledgers.
    references = {Path(batch["record"].replace("\\", "/"))
                  for check in basketball_checks for batch in check["settlements"]}
    for folder in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        basketball_paths.update(
            path for path in (root / folder).glob("*.json") if path.relative_to(root) in references
        )
    football_report = football / "latest.json"
    return (
        [_read(path) for path in sorted(basketball_paths)],
        basketball_checks,
        [_read(path) for path in sorted((football / "forecasts").glob("*.json"))],
        _read(football_report) if football_report.exists() else None,
        read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE),
        {"basketball": _snapshots(root / "data/observations/odds"),
         "football": _snapshots(root / "data/observations/football_odds")},
    )


def run(root, output, record_looks=False, now=None):
    """Write the scorecard. With record_looks, first store any stop-rule look that is due."""
    import pandas as pd
    from bbtahmin.live_scorecard import build_scorecard, markdown, settled_games
    from bbtahmin.target_picks import LOOKS, due_looks, load_policy, read_looks, write_looks

    path = root / POLICY
    policy = load_policy(path) if path.exists() else None
    inputs = load_inputs(root)
    looks = read_looks(root / LOOKS, policy) if policy else []
    if record_looks and policy:
        # The odds snapshots are read lazily and the looks do not use them.
        due = due_looks(policy, settled_games(*inputs[:5]), looks,
                        now if now is not None else pd.Timestamp.now(tz="UTC"))
        write_looks(root / LOOKS, policy, due)
        looks += due
    report = build_scorecard(*inputs, target_policy=policy, target_looks=looks)
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    rendered = markdown(report)
    output.mkdir(parents=True, exist_ok=True)
    (output / "scorecard.json").write_text(encoded, encoding="utf-8")
    (output / "scorecard.md").write_text(rendered, encoding="utf-8")
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "docs/kanit/live_scorecard")
    parser.add_argument("--record-looks", action="store_true",
                        help="store due pick-list stop-rule looks; run before new forecasts are frozen")
    options = parser.parse_args()
    run(root, options.output, record_looks=options.record_looks)
