"""Read-only minute evidence for NBA fixture 0022600111 from the scorer's book."""
import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo

from scripts.audit_nba_freshness import official

MATCH_ID = "0022600111"
BOOK_DAY = date(2026, 10, 24)
SCHEDULED_TIP = "2026-10-25T02:00:00+00:00"
BOOK_URL = "https://statsdmz.nba.com/pdfs/20261024/20261024_GSWPHX_book.pdf"
BOOK_SHA = "3e7627fe63986cd86e18ea4b4c7712c3d0470adaf717f707ffd8e50441cae729"
PHOENIX = ZoneInfo("America/Phoenix")
END_OF_PERIOD = r"(?m)^\s*End of Period \((\d{1,2}:\d{2} [AP]M)\)\s*$"


def clock_bounds(book, scheduled):
    """Validate the clock sequence, venue, final score and empty overtime template."""
    if ("FINAL BOX" not in book or "October 24, 2026 Mortgage Matchup Center, Phoenix, AZ" not in book
            or "Golden State Warriors at PHOENIX SUNS" not in book):
        raise ValueError("Unexpected gamebook identity")
    text = book[book.index("OFFICIAL PLAY-BY-PLAY"):]
    starts = re.findall(r"Start of Period \((\d{1,2}:\d{2} [AP]M)\)", text)
    ends = re.findall(END_OF_PERIOD, text)
    fourth = re.findall(r"End of 4th QUARTER \((\d+)-(\d+)\)\s*End of Period", text)
    if len(starts) != 4 or len(ends) != 4 or fourth != [("131", "122")]:
        raise ValueError("Unresolved terminal period or final score mismatch")
    ot = text.rsplit("1st OT", 1)
    if len(ot) != 2 or re.search(r"(?m)^\s*\d{0,2}:\d{2}(?:\.\d)?\s+\S|End of", ot[1]):
        raise ValueError("Expected an empty overtime template, not played overtime")
    def stamp(value):
        local = datetime.strptime(f"{BOOK_DAY} {value}", "%Y-%m-%d %I:%M %p").replace(tzinfo=PHOENIX)
        return local.astimezone(timezone.utc)

    periods = [(stamp(a), stamp(b)) for a, b in zip(starts, ends, strict=True)]
    sequence = [t for period in periods for t in period]
    if any(a >= b for a, b in zip(sequence, sequence[1:])):
        raise ValueError("Period clocks not strictly chronological")
    tip, last = sequence[0], sequence[-1]
    if (not scheduled <= tip <= scheduled + timedelta(minutes=60)
            or not timedelta(hours=1) <= last - tip <= timedelta(hours=4)):
        raise ValueError("Unreasonable scorer clock")
    # These are minute labels, not observed seconds. Allow a full minute on
    # either side when using the published label to make a threshold decision.
    return tip, last, (last - timedelta(minutes=1), last + timedelta(minutes=1))


def longer_than(minimum, next_tip, bounds):
    lower, upper = bounds
    if next_tip <= upper:
        raise ValueError("Next scheduled tip does not follow the complete end interval")
    shortest, longest = next_tip - upper, next_tip - lower
    if shortest > minimum:
        result = True
    elif longest <= minimum:
        result = False
    else:
        result = None
    return result, int(shortest.total_seconds() / 60), int(longest.total_seconds() / 60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="Gamebook PDF and official dated HTML boards 24–27")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    path = args.evidence / "gamebook.pdf"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != BOOK_SHA:
        raise ValueError("Scorer's book snapshot differs from pinned evidence")
    books = subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True, capture_output=True)
    boards = {}
    all_rows = []
    for day in range(24, 28):
        capture = args.evidence / f"board-{day}.html"
        calendar, rows = official(capture, date(2026, 10, day))
        if len(rows) != calendar[f"2026-10-{day}"] or len({r[0] for r in rows}) != len(rows):
            raise ValueError("Official calendar is incomplete")
        boards[day] = hashlib.sha256(capture.read_bytes()).hexdigest()
        all_rows.extend(rows)
    match, = [r for r in all_rows if r[0] == MATCH_ID]
    if (match[1:5] != ("PHO", "GSW", 131, 122) or match[5].isoformat() != SCHEDULED_TIP
            or match[6].year != 1 or match[7] is not False):
        raise ValueError("Fixture mismatch; review the dated official card")
    tip, end, bounds = clock_bounds(books.stdout.decode("utf-8"), match[5].to_pydatetime())
    following = {}
    for team in ("PHO", "GSW"):
        subsequent = [r for r in all_rows if team in r[1:3] and r[5] > match[5]]
        first = min(subsequent, key=lambda r: r[5])
        above, shortest, longest = longer_than(timedelta(hours=30), first[5].to_pydatetime(), bounds)
        following[team] = dict(nba_id=first[0], scheduled_tip_utc=first[5].isoformat(),
                               above_30h=above, conservative_minutes=[shortest, longest])
    result = dict(
        evidence_kind="historical_scorer_clock_minute", match_id=MATCH_ID, source=BOOK_URL,
        source_sha256=digest, board_sha256=boards, final=[131, 122],
        calendar_missing_exact_end=True,
        scorer_periods_played=4, scorer_tip_minute_utc=tip.isoformat(timespec="minutes"),
        scorer_end_minute_utc=end.isoformat(timespec="minutes"),
        conservative_end_utc=[t.isoformat(timespec="minutes") for t in bounds],
        next_scheduled_games=following, precision="minute; not a feed observation or exact timestamp",
        production_changed=False,
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
