"""Write today's pick list from the frozen forecasts and the published policy."""

import argparse
import json
import sys
from pathlib import Path


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(root, output, now=None):
    import pandas as pd
    from bbtahmin.check_delta import CheckReader
    from bbtahmin.target_picks import LOOKS, build_list, list_markdown, load_policy, read_looks

    basketball, football = root / "data/basketball_ledger", root / "data/football_ledger"
    checks = sorted(basketball.glob("check_*.json"))
    football_report = football / "latest.json"
    policy = load_policy(root / "docs/kanit/target_picks/policy.json")
    report = build_list(
        policy,
        [_read(path) for path in sorted((basketball / "forecasts").glob("*.json"))],
        CheckReader().read(checks[-1]) if checks else None,
        [_read(path) for path in sorted((football / "forecasts").glob("*.json"))],
        _read(football_report) if football_report.exists() else None,
        now if now is not None else pd.Timestamp.now(tz="UTC"),
        read_looks(root / LOOKS, policy),
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "target_picks.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "target_picks.md").write_text(list_markdown(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "docs/kanit/live_scorecard")
    run(root, parser.parse_args().output)
