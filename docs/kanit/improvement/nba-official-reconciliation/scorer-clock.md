# Scorer’s gamebook: Phoenix–Golden State

[NBA dated card](https://www.nba.com/games?date=2026-10-24), NBA game
`0022600111`: Phoenix 131–122 Golden State, scheduled tip October 25 at
02:00 UTC, missing exact end in the feed. The [official scorer’s book](https://statsdmz.nba.com/pdfs/20261024/20261024_GSWPHX_book.pdf)
records the first period starting at 19:13 Arizona time on October 24 and the
fourth period ending at **21:32** at the final score, equivalent to
October 25 at 04:32 UTC. The official book lists a 2h19 duration.
The calendar's “Final/OT” label conflicts with the played periods: the
book's extra overtime sheet contains no play or period clocks, the final
already appears at the end of the fourth quarter, and both teams have 240
player-minutes. Do not infer overtime from the presence of an empty template.

The time is **minute-level only**. The audit tolerates ±1 minute and
does not synthesize an exact final timestamp or a historical first-observation
timestamp. Against each team's next scheduled start on the
[Oct 26 NBA card](https://www.nba.com/games?date=2026-10-26), rate both as
safely above the 30-hour diagnostic boundary regardless of the minute
ambiguity: Phoenix 43h27–43h29, Golden State 45h27–45h29.
This is an eligibility check, not a forecast or measured gain. Keep out of
the exact-time production settlement workflow.

Run in a local research checkout with Poppler and locked Python dependencies.
Supply the official PDF as `gamebook.pdf` and four official dated HTML
pages as `board-24.html` through `board-27.html`. They are not redistributed.

```sh
PYTHONPATH=src:. python -m scripts.audit_nba_scorer_clock LOCAL_CAPTURE_DIR --output report.json
```

The [audit receipt](scorer-clock.json) has the captured source checksums and
computed bounds. No live forecasts, archive, or model settings changed.
