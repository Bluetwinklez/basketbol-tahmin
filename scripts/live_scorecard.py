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
    from bbtahmin.football.fixture_confirmation import read_settlement_evidence, SETTLEMENT_FILE

    basketball = root / "data/basketball_ledger"
    football = root / "data/football_ledger"
    basketball_checks = [_read(path) for path in sorted(basketball.glob("check_*.json"))]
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


def run(root, output):
    from bbtahmin.live_scorecard import build_scorecard, markdown
    from bbtahmin.target_picks import load_policy

    policy = root / POLICY
    report = build_scorecard(*load_inputs(root), target_policy=load_policy(policy) if policy.exists() else None)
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
    run(root, parser.parse_args().output)
