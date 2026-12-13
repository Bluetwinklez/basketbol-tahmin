# NBA score reconciliation: all 49 calendar dates

The first freshness study compared every ESPN daily count with the league calendar but spot-checked individual scores for 21 games. This pass recaptures both official [dated NBA scoreboards](https://www.nba.com/games?date=2026-12-07) and ESPN's dated scoreboards for Oct 20–Dec 7, 2026 ET. All **340 completed matches** agree on ordered teams, final score and neutral-court status. Coverage includes the 337 matches not present in the frozen opening-only archive and both no-game dates, Nov 3 and 26.

- San Antonio–Oklahoma City on opening day has a 20-minute difference between the two published tip times. This is recorded rather than harmonized; the canonical archive is not changed.
- Phoenix 131–122 Golden State ([official game detail](https://www.nba.com/game/gsw-vs-phx-0022600111/play-by-play)) has a missing end-time sentinel in the NBA calendar. The official detail corroborates status, scheduled tip, score and venue flag. A separate [scorer’s book check](scorer-clock.md) recovered the final period’s wall-clock minute, but not the exact second or feed availability. The original exact-end check remains unchanged.
- The existing fixed 40-game chronological replay was rerun on the recaptured ESPN boards. Winners were unchanged from the original research receipt: 24→26/40, binary Brier .268353→.255634 and Log Loss .751395→.720619 under recovered history. This is reproduced retrospective evidence, not new improvement or live accuracy.

The archive, any pregame forecasts, and production models are untouched. Only the reproducible audit, regression tests and numerical evidence are tracked.

From the repository root, with locked dependencies and local source captures:

```sh
PYTHONPATH=src python -m scripts.audit_nba_full_official LOCAL_CAPTURE_DIR
```

Use `official/YYYY-MM-DD.html` and `espn/YYYY-MM-DD.json`, plus a matching `YYYY-MM-DD.at` (ISO timestamp after capture) in each directory. If an official historical end marker is missing, the separately verified official game-detail card must be available as `detail/NBA_ID.html`. Raw publisher HTML/JSON is not tracked. See the [audit receipt](20261209-results.json).
