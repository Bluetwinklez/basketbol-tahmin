"""Print an independent-final coverage preview without modifying any data or scorecards."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def run(root):
    from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE, read_settlement_evidence
    from bbtahmin.football_pending_preview import preview

    ledger = root / "data/football_ledger"
    records = [json.loads(path.read_text(encoding="utf-8"))
               for path in sorted((ledger / "forecasts").glob("*.json"))]
    report = json.loads((ledger / "latest.json").read_text(encoding="utf-8"))
    evidence = read_settlement_evidence(root / "data/football_fixture_checks" / SETTLEMENT_FILE)
    return preview(records, report, evidence)


if __name__ == "__main__":
    print(json.dumps(run(ROOT), ensure_ascii=False, indent=2, allow_nan=False))
