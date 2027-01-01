"""Keep the private US college archive current (docs/us-college.md, "Private archive").

  reserve  decide between update and rebuild, and count the calls before any is made
  fetch    make the calls and seal the new archive
  forecast settle from the new archive, then freeze forecasts for the bulletin's games; no call
  accept   check the public files in the refresh job, which has no key

WORK holds archive/ and budget/ (sealed files, cached) and public/ (uploaded: counts, forecasts of bulletin
games and the final scores of those games). The repository and its logs are public: messages carry fixed
words and counts.
"""
import argparse
import html
import json
import os
import re
import shutil
import sys
import traceback
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from bbtahmin import ncaa_live as live  # noqa: E402
from bbtahmin import ncaa_store as store  # noqa: E402
from bbtahmin.atomic import create_exclusive  # noqa: E402
from bbtahmin.veri import ncaa  # noqa: E402

LEDGER = ROOT / "data/ncaa_ledger"
ODDS = ROOT / "data/observations/odds"
STATUSES = {"failed", "updated", "rebuilt", "refused_month", "refused_recent_rebuild"}
COUNTS = ("history_games", "new_finals", "changed_finals", "defective_rows", "overdue", "upcoming", "calls")
MAX_BYTES = 50_000


def warn(message):
    print(f"::warning::US college: {message}")


def status(now, name, archive=None, **counts):
    return dict(checked_at_utc=now.isoformat(), status=name,
                last_success_utc=archive.updated.isoformat() if archive else None,
                 forecast=None,  # Until the forecast stage has finished.
                **{key: 0 for key in COUNTS} | dict(history_games=len(archive.games) if archive else 0) | counts)


def forecast_ok(value, now, odds):
    """Counts of the forecast stage; the only text is names that stand in the bulletin it read."""
    if value is None:
        return True
    captured, names = value["bulletin_captured_at_utc"], value["unresolved_names"]
    good = (set(value) == {*live.COUNTS, "unresolved_names", "bulletin_captured_at_utc"}
            and all(type(value[name]) is int and value[name] >= 0 for name in live.COUNTS)
            and isinstance(names, list) and names == sorted(set(names))
            and (captured is None or live.iso(captured) and pd.Timestamp(captured) <= now))
    if good and names:
        listed = live.listing(odds, captured).values()
        good = set(names) <= {event[side] for event in listed for side in ("home", "away")}
    return good


def parse_status(text, now, odds=ODDS):
    try:
        value = json.loads(text)
        times = [pd.Timestamp(value[name]) for name in ("checked_at_utc", "last_success_utc") if value[name] is not None]
        good = (set(value) == {"checked_at_utc", "status", "last_success_utc", "forecast", *COUNTS}
                and value["status"] in STATUSES and value["checked_at_utc"] is not None
                and all(isinstance(value[name], (str, type(None))) for name in ("checked_at_utc", "last_success_utc"))
                and all(when <= now + pd.Timedelta(hours=1) for when in times)
                and all(type(value[name]) is int and value[name] >= 0 for name in COUNTS)
                and forecast_ok(value["forecast"], now, odds))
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


def forecast(work, ledger, odds, key, clock):
    """Everything is written to a staging folder first, so an interrupted stage publishes counts only."""
    archive = store.load_archive(work / "archive/archive.bin", key)
    staged, public = work / "staged", work / "public"
    shutil.rmtree(staged, ignore_errors=True)
    staged.mkdir(parents=True)
    counts = live.run(archive, ledger, odds, staged, clock)
    latest = json.loads((public / "latest.json").read_text(encoding="utf-8"))
    for path in [path for path in staged.rglob("*") if path.is_file()]:
        target = public / path.relative_to(staged)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(path, target)
    write_status(public, latest | dict(forecast=counts))
    rate, listed = live.match_rate(counts)
    for name, text in (("old_bulletin", "bulletin under 12 hours old was missing; nothing was frozen"),
                       ("needs_review", "frozen games have a final that cannot settle them"),
                       ("changed_after_settlement", "settled games have another final now; the settlement stays")):
        if counts[name]:
            warn(f"{counts[name]} {text}")
    if listed >= live.MIN_EVENTS and rate < live.MIN_RATE:
        warn(f"only {rate:.0%} of {listed} bulletin games were identified; see latest.md")
    print(f"US college: {counts['frozen']} forecasts frozen, {counts['settled']} of {counts['forecasts']} settled")


def read_small(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise store.StoreError(f"{path.name} is missing or not a small regular file")
    return path.read_bytes()


def markdown(latest):
    """Page built from the checked counts."""
    text = ["# US college forecasts", "", f"Checked: {latest['checked_at_utc']}. Archive: {latest['status'].replace('_', ' ')}, "
            f"{latest['history_games']} games.", ""]
    counts = latest["forecast"]
    if counts is None:
        return "\n".join(text + ["No forecast or settlement was made in this run.", ""])
    rate, listed = live.match_rate(counts)
    text += [f"Bulletin of {counts['bulletin_captured_at_utc'] or 'no date'}: {listed} games in the next 30 hours, "
             f"{rate:.0%} identified.", "", "| Bulletin games | Count |", "|---|---:|"]
    text += [f"| {name.replace('_', ' ')} | {counts[name]} |" for name in live.REASONS]
    text += ["", f"Frozen in all: {counts['forecasts']}. Settled: {counts['settled']}. Open: {counts['open']}, of these "
             f"{counts['overdue']} overdue and {counts['needs_review']} for review."]
    if counts["unresolved_names"]:
        names = (re.sub(r"[^\w .,&'()/-]", " ", html.unescape(name)) for name in counts["unresolved_names"])
        text += ["", "Bulletin names without a known team: " + "; ".join(names) + "."]
    return "\n".join(text + [""])


def accept(source, ledger, odds, root, now):
    """Take the known files after every check. A count never goes down within a month."""
    budget = store.Budget.parse(read_small(source / "budget.json"), now)
    latest = parse_status(read_small(source / "latest.json"), now, odds)
    texts = live.accept(source, ledger, odds, root, now)
    try:
        budget = store.merge_budgets([budget, store.Budget.parse(read_small(ledger / "budget.json"), now)])
    except store.StoreError:
        warn("the published call budget was unreadable and is replaced")
    try:
        old = parse_status(read_small(ledger / "latest.json"), now, odds)
    except store.StoreError:
        old = latest
    newest = max(old, latest, key=lambda value: pd.Timestamp(value["checked_at_utc"]))
    for name, text in texts.items():
        create_exclusive(ledger / name, text)
    write(ledger, "budget.json", budget.text())
    write_status(ledger, newest)
    write(ledger, "latest.md", markdown(newest))


def guarded(work):
    """Run work; print our own errors in full and any other only by type and code position."""
    try:
        return work()
    except (ncaa.SourceError, store.StoreError, live.LiveError) as error:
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
    parser.add_argument("stage", choices=("reserve", "fetch", "forecast", "accept"))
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
    elif options.stage == "forecast":
        from threadpoolctl import threadpool_limits

        with threadpool_limits(limits=1):
            guarded(lambda: forecast(options.work, LEDGER, ODDS, key, lambda: pd.Timestamp.now(tz="UTC")))
    else:
        guarded(lambda: accept(options.work, LEDGER, ODDS, ROOT, now))


if __name__ == "__main__":
    main()
