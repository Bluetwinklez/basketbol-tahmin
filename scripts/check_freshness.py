"""Check freshness of saved ledgers, pick lists and odds snapshots."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

FOOTBALL_LEDGER_MAX_HOURS = 36
BASKETBALL_LEDGER_MAX_HOURS = 36
TARGET_PICKS_MAX_HOURS = 36
ODDS_MAX_HOURS = 30
MAX_FUTURE_HOURS = 1

FOOTBALL_LEDGER_PATH = Path("data/football_ledger/latest.json")
BASKETBALL_LEDGER_DIR = Path("data/basketball_ledger")
BASKETBALL_CHECK_GLOB = "check_*.json"
TARGET_PICKS_PATH = Path("docs/kanit/live_scorecard/target_picks.json")
BASKETBALL_ODDS_DIR = Path("data/observations/odds")
FOOTBALL_ODDS_DIR = Path("data/observations/football_odds")
ODDS_SNAPSHOT_GLOB = "iddaa_*.json"

PRICED_FIELDS = {
    "basketball": ("moneyline", ("home_odds", "away_odds")),
    "football": ("three_way", ("home_odds", "draw_odds", "away_odds")),
}


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    age_hours: float | None
    limit_hours: int
    path: str
    reason: str | None = None
    priced: int | None = None


def _parse_utc(value: object) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing timestamp")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp lacks timezone")
    return parsed.astimezone(timezone.utc)


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _load_json_dict(path: Path) -> dict:
    if not path.is_file():
        raise ValueError("missing file")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable JSON ({type(exc).__name__})") from exc
    if not isinstance(data, dict):
        raise ValueError("JSON root is not an object")
    return data


def _newest_file(folder: Path, pattern: str) -> tuple[Path | None, str | None]:
    if not folder.is_dir():
        return None, "missing directory"
    matches = sorted(path for path in folder.glob(pattern) if path.is_file())
    if not matches:
        return None, f"no files matching {pattern}"
    return matches[-1], None


def _is_valid_price(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 1
    )


def _count_priced_rows(events: object, sport: str) -> int:
    if not isinstance(events, list):
        raise ValueError("events is not a list")
    field, sides = PRICED_FIELDS[sport]
    count = 0
    for event in events:
        if not isinstance(event, dict):
            continue
        quote = event.get(field)
        if isinstance(quote, dict) and all(_is_valid_price(quote.get(side)) for side in sides):
            count += 1
    return count


def _check_timestamp_file(
    name: str,
    path: Path,
    root: Path,
    field: str,
    limit_hours: int,
    now: datetime,
    *,
    priced_sport: str | None = None,
) -> CheckResult:
    shown = _display_path(path, root)
    try:
        data = _load_json_dict(path)
        if field not in data:
            raise ValueError(f"missing {field}")
        stamp = _parse_utc(data[field])
        age_hours = (now - stamp).total_seconds() / 3600.0
    except ValueError as exc:
        return CheckResult(name, False, None, limit_hours, shown, reason=str(exc))

    if age_hours < -MAX_FUTURE_HOURS:
        return CheckResult(
            name,
            False,
            age_hours,
            limit_hours,
            shown,
            reason=f"future timestamp (>{MAX_FUTURE_HOURS}h ahead)",
        )
    if age_hours > limit_hours:
        return CheckResult(
            name,
            False,
            age_hours,
            limit_hours,
            shown,
            reason=f"older than {limit_hours}h",
        )

    priced = None
    if priced_sport is not None:
        try:
            priced = _count_priced_rows(data.get("events"), priced_sport)
        except ValueError as exc:
            return CheckResult(name, False, age_hours, limit_hours, shown, reason=str(exc))
        if priced < 1:
            return CheckResult(
                name,
                False,
                age_hours,
                limit_hours,
                shown,
                reason=f"no priced {priced_sport} rows (0)",
                priced=0,
            )

    return CheckResult(name, True, age_hours, limit_hours, shown, priced=priced)


def _check_newest(
    name: str,
    folder: Path,
    pattern: str,
    root: Path,
    field: str,
    limit_hours: int,
    now: datetime,
    *,
    priced_sport: str | None = None,
) -> CheckResult:
    path, error = _newest_file(folder, pattern)
    if path is None:
        return CheckResult(name, False, None, limit_hours, _display_path(folder, root), reason=error)
    return _check_timestamp_file(
        name,
        path,
        root,
        field,
        limit_hours,
        now,
        priced_sport=priced_sport,
    )


def check_all(root: Path, now: datetime) -> list[CheckResult]:
    """Run all freshness checks read-only against root at UTC instant now."""
    root = Path(root)
    return [
        _check_timestamp_file(
            "football_ledger",
            root / FOOTBALL_LEDGER_PATH,
            root,
            "checked_at_utc",
            FOOTBALL_LEDGER_MAX_HOURS,
            now,
        ),
        # check-delta-v1 keeps checked_at_utc at top level, so no base file is needed.
        _check_newest(
            "basketball_ledger",
            root / BASKETBALL_LEDGER_DIR,
            BASKETBALL_CHECK_GLOB,
            root,
            "checked_at_utc",
            BASKETBALL_LEDGER_MAX_HOURS,
            now,
        ),
        _check_timestamp_file(
            "target_picks",
            root / TARGET_PICKS_PATH,
            root,
            "generated_at_utc",
            TARGET_PICKS_MAX_HOURS,
            now,
        ),
        # Iddaa stores basketball (st=2, moneyline) and football (st=1, three_way) separately.
        _check_newest(
            "basketball_odds",
            root / BASKETBALL_ODDS_DIR,
            ODDS_SNAPSHOT_GLOB,
            root,
            "captured_at_utc",
            ODDS_MAX_HOURS,
            now,
            priced_sport="basketball",
        ),
        _check_newest(
            "football_odds",
            root / FOOTBALL_ODDS_DIR,
            ODDS_SNAPSHOT_GLOB,
            root,
            "captured_at_utc",
            ODDS_MAX_HOURS,
            now,
            priced_sport="football",
        ),
    ]


def format_result(result: CheckResult) -> str:
    status = "OK" if result.ok else "STALE"
    age = f"{result.age_hours:.1f}h" if result.age_hours is not None else "n/a"
    parts = [f"{status:<5}", f"{result.name:<18}", f"age={age}", f"limit={result.limit_hours}h"]
    if result.priced is not None and result.ok:
        parts.append(f"priced={result.priced}")
    if result.reason:
        clean_reason = " ".join(result.reason.splitlines())
        parts.append(f"reason={clean_reason}")
    parts.append(f"path={result.path}")
    return " ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root directory")
    parser.add_argument("--now", default=None, help="override current time as ISO 8601 UTC")
    args = parser.parse_args(argv)
    if args.now is None:
        now = datetime.now(timezone.utc)
    else:
        try:
            now = _parse_utc(args.now)
        except ValueError as exc:
            parser.error(f"invalid --now timestamp: {exc}")
    results = check_all(args.root, now)
    for result in results:
        print(format_result(result))
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
