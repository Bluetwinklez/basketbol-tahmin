"""Keep the private US college archive current (docs/us-college.md, "Private archive").

  reserve  decide between update and rebuild, and count the calls before any is made
  fetch    make the calls and seal the new archive
  accept   check the two public files in the refresh job, which has no key

WORK holds archive/ and budget/ (sealed files, cached) and public/ (counts only, uploaded). The
repository and its logs are public: messages carry fixed words and counts.
"""
import argparse
import json
import os
import sys
import traceback
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from bbtahmin import ncaa_store as store  # noqa: E402
from bbtahmin.veri import ncaa  # noqa: E402

LEDGER = ROOT / "data/ncaa_ledger"
STATUSES = {"failed", "updated", "rebuilt", "refused_month", "refused_recent_rebuild"}
COUNTS = ("history_games", "new_finals", "changed_finals", "defective_rows", "overdue", "upcoming", "calls")
MAX_BYTES = 10_000


def warn(message):
    print(f"::warning::US college: {message}")


def status(now, name, archive=None, **counts):
    return dict(checked_at_utc=now.isoformat(), status=name,
                last_success_utc=archive.updated.isoformat() if archive else None,
                **{key: 0 for key in COUNTS} | dict(history_games=len(archive.games) if archive else 0) | counts)


def parse_status(text, now):
    try:
        value = json.loads(text)
        times = [pd.Timestamp(value[name]) for name in ("checked_at_utc", "last_success_utc") if value[name] is not None]
        good = (set(value) == {"checked_at_utc", "status", "last_success_utc", *COUNTS}
                and value["status"] in STATUSES and value["checked_at_utc"] is not None
                and all(isinstance(value[name], (str, type(None))) for name in ("checked_at_utc", "last_success_utc"))
                and all(when <= now + pd.Timedelta(hours=1) for when in times)
                and all(type(value[name]) is int and value[name] >= 0 for name in COUNTS))
    except (KeyError, TypeError, ValueError):
        good = False
    if not good:
        raise store.StoreError("latest.json is malformed")
    # Rebuilt from parsed times, so no other text can pass through.
    return value | {name: value[name] and pd.Timestamp(value[name]).isoformat()
                    for name in ("checked_at_utc", "last_success_utc")}


def write(folder, name, text):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8", newline="\n")


def write_status(folder, value):
    write(folder, "latest.json", json.dumps(value, indent=2, allow_nan=False) + "\n")


def reserve(work, ledger, key, now):
    """Return the mode and the number of calls it may make; "none" when refused."""
    path, archive = work / "archive/archive.bin", None
    if path.is_file():
        try:
            archive = store.load_archive(path, key)
        except store.StoreError as error:
            warn(f"{error}; a rebuild is needed")
    budget, lost = store.load_budget(ledger / "budget.json", work / "budget/budget.bin", key, now)
    if lost:
        warn("one copy of the call budget is unreadable; the other one counts")
    rebuild = archive is None or ncaa.stale(archive, now)
    mode, calls = ("rebuild", ncaa.rebuild_calls(now)) if rebuild else ("update", ncaa.UPDATE_CALLS)
    name = "failed"  # Until fetch says otherwise.
    try:
        budget.reserve(calls, now, rebuild)
        sealed = store.seal(budget.text().encode(), key, "budget")
        (work / "budget").mkdir(parents=True, exist_ok=True)
        (work / "budget/budget.bin").write_bytes(sealed)
    except store.Refused as error:
        warn(error)
        mode, calls, name = "none", 0, error.status
    write(work / "public", "budget.json", budget.text())
    write_status(work / "public", status(now, name, archive))
    return mode, calls


def fetch(work, client, mode, key, now):
    path = work / "archive/archive.bin"
    if mode == "rebuild":
        archive, counts = ncaa.rebuild(client, now)
    else:
        archive, counts = ncaa.update(client, store.load_archive(path, key), now)
    store.save_archive(path, archive, key)
    for name, text in (("changed_finals", "stored finals differ at the source; the stored ones are kept"),
                       ("defective_rows", "defective rows were left out")):
        if counts[name]:
            warn(f"{counts[name]} {text}")
    name = "rebuilt" if mode == "rebuild" else "updated"
    write_status(work / "public", status(now, name, archive, calls=client.calls, **counts))
    print(f"US college archive {name}: {len(archive.games)} games, {counts['new_finals']} new, {client.calls} calls")


def read_small(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise store.StoreError(f"{path.name} is missing or not a small regular file")
    return path.read_bytes()


def accept(source, ledger, now):
    """Take the two known files, rewritten from checked values. A count never goes down within a month."""
    budget = store.Budget.parse(read_small(source / "budget.json"), now)
    latest = parse_status(read_small(source / "latest.json"), now)
    try:
        budget = store.merge_budgets([budget, store.Budget.parse(read_small(ledger / "budget.json"), now)])
    except store.StoreError:
        warn("the published call budget was unreadable and is replaced")
    try:
        old = parse_status(read_small(ledger / "latest.json"), now)
    except store.StoreError:
        old = latest
    newest = max(old, latest, key=lambda value: pd.Timestamp(value["checked_at_utc"]))
    write(ledger, "budget.json", budget.text())
    write_status(ledger, newest)


def guarded(work):
    """Run work; print our own errors in full and any other only by type and code position."""
    try:
        return work()
    except (ncaa.SourceError, store.StoreError) as error:
        message = str(error)
    except Exception as error:
        places = [f"{Path(item.filename).name}:{item.lineno}" for item in traceback.extract_tb(error.__traceback__)]
        message = f"{type(error).__name__} at {' > '.join(places[-6:])} (message withheld)"
    # Outside the except blocks, so the original exception is not chained.
    warn(message)
    raise SystemExit(1)


def main():
    key = os.environ.pop("CBBD_API_KEY", "")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=("reserve", "fetch", "accept"))
    parser.add_argument("work", type=Path, help="Work folder; for accept, the downloaded folder")
    parser.add_argument("--mode", choices=("update", "rebuild"))
    parser.add_argument("--calls", type=int, default=0)
    options = parser.parse_args()
    now = pd.Timestamp.now(tz="UTC").floor("s")
    if options.stage == "reserve":
        mode, calls = guarded(lambda: reserve(options.work, LEDGER, key, now))
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as file:
            file.write(f"mode={mode}\ncalls={calls}\n")
    elif options.stage == "fetch":
        guarded(lambda: fetch(options.work, ncaa.Client(key, cap=options.calls), options.mode, key, now))
    else:
        guarded(lambda: accept(options.work, LEDGER, now))


if __name__ == "__main__":
    main()
