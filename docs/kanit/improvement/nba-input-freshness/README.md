# NBA input freshness: first reconciliation and prospective shadow

The fixture refresh is not the model's result history. The live NBA path collects a dated schedule and settlement results, while the NBA model uses the core match archive. At the documented archive hash only three 2026–27 results were available. This study does not alter that archive or enable a new production overlay.

## Reconciliation

- Local review of ESPN's dated boards from Oct 20 through Dec 7 ET: 49 dates, 340 completed regular-season games. Each day's total matches the [official NBA calendar](https://www.nba.com/games?date=2026-12-07). Both zero-game dates also match. There are 333 missing historical inputs through Dec 6, plus four on Dec 7, across all 30 teams.
- The October 20, November 7, December 6 and December 7 official game cards give 21 exact controls for the team pair and score. The opening trio all match the frozen archive. One source scheduled time differs by 20 minutes; we retained the frozen original. The official NBA Cup championship is outside the study period, and the neutral Mexico City regular-season game stays included.
- The evidence file records source capture times and hashes, official/ESPN ID controls, and both sets of results. It does not include the source boards or candidate parquet. Date window and provider type are explicit; a truncated response, stale or unconfirmed fixture, or contradictory official control fails before any outputs are accepted.

## Results

Fixed raw Elo, matched **40 completed games**, October-only archive versus a temporary copy with league finals known before the holdout. Both sides use identical parameters and no holdout result in the updates. There is a full UTC-day embargo between the last allowed history date and the first test date. Reconstructed historical availability is not an actual record of publication time.

| NBA holdout | Original history | With recovered results |
|---|---:|---:|
| Accuracy | 60.0% (24/40) | 65.0% (26/40) |
| Binary Brier | .268353 | .255634 |
| Log loss | .751395 | .720619 |

This is early evidence about data freshness, not proof of higher live accuracy or permission to promote the candidate.

Two NBA Cup semifinals with real home teams were recorded before their first tip in an independent research shadow at **07:54:36 UTC, Dec 8**. The same existing production-family model choice was used in both arms; only results before the forecast day change. No normal ledger entry was created or changed. Evaluate both arms on those exact event IDs after both official finals, keeping them separate from the historical holdout and from any production forecast.

## Reproduce

Run from the repository root with the locked Python dependencies. Supply local date-board files (and the corresponding .captured-at files) plus the four official daily pages. Inputs are named by YYYYMMDD; official filenames use an official- prefix. Source files are deliberately not tracked.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.audit_nba_freshness LOCAL_CAPTURE_DIRECTORY
```

The optional research clock guard for `--shadow` accepts only pretip captures and cannot recreate a prospective record after the first tip. Do not redirect a result over an existing evidence file.

[Timestamped machine-readable evidence](20261208T075436Z.json).
