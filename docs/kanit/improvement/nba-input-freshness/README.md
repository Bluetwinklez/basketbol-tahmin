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

## Does the data-freshness effect generalize?

[Independent replay across four prior NBA seasons](historical-opening-day-replay.json), using
one fixed, untuned margin-of-victory Elo specification and identical prior seasons in each arm.
The simulated stale arm knows the two games on opening day (Eastern Time). The fresh arm
knows only games before Nov 30 00:00 UTC. There is a full UTC-day embargo, then neither
arm updates on any of the **same** Dec 1–7 UTC test games. Historical archive timestamps
are not proof of exact publication times. This is not a test of current production 'skor'
or its live accuracy, and it is separate from the 40-game current-season replay.

| NBA starting year | Test games | Accuracy | Binary Brier | Log Loss |
|---|---:|---:|---:|---:|
| 2022 | 51 | 33 → 34 correct | .25951 → .23996 | .72810 → .67969 |
| 2023 | 43 | 30 → 29 correct | .21741 → .21409 | .62621 → .61547 |
| 2024 | 51 | 35 → 33 correct | .20023 → .19431 | .58238 → .56408 |
| 2025 | 55 | 34 → 37 correct | .23588 → .23341 | .66415 → .66141 |
| Combined | 200 | 66.0% → 66.5% | .22884 → .22095 | .65145 → .63138 |

Probabilities improved in all four windows, but winners improved in only two. The pooled
log-loss change was −.02007 with a paired UTC-day bootstrap interval of
[−.04796, +.00758] (27 date clusters; each pooled metric's interval includes no change).
This supports continuing the live shadow, not promoting a production change.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.audit_nba_staleness_replay
```

## Score the two prospective semifinals only after both are final

Use the dated ESPN scoreboard and official NBA calendar listed in the command's
report. Capture each again after both official end times. Exact source IDs, teams,
venue, scheduled time, non-tied scores, end times and source agreement are required.
The tool reads the original pre-tip receipt (with a pinned LF-normalized SHA-256)
and writes only to stdout. Keep the settlement in a separate, new evidence file.

```sh
PYTHONPATH=src python -m scripts.settle_nba_freshness_shadow ESPN.json NBA.html \
  --espn-captured CAPTURE_UTC --nba-captured CAPTURE_UTC
```

On Dec 8 around 10:54 UTC, the real ESPN board and NBA calendar both still listed
the games as scheduled: the tool refused to score and emitted no result. Synthetic
results exercise the success path and never enter the evidence set.

### Two-game prospective result

[Final-source receipt and per-game metrics](20261209T052526Z-settlement.json).
The official NBA calendar and ESPN agreed on both outcomes after both ended:
[Boston 111–97 Atlanta](https://www.nba.com/game/bos-vs-atl-0022601229) and
[San Antonio 109–91 Memphis](https://www.nba.com/game/sas-vs-mem-0022601230).

| Two games, no refit after tip | Baseline | Fresher inputs |
|---|---:|---:|
| Winners correct | 2/2 | 2/2 |
| Binary Brier | .15380 | .17011 |
| Log loss | .48813 | .53134 |
| Mean absolute combined-score error | 20.67 | 15.24 |
| Mean absolute margin error | 11.21 | 12.73 |

The candidate improved winning probabilities on Boston but worsened them on
San Antonio. It improved total points but worsened margin and probability
scores. This tiny live sample does not establish a model improvement; no
promotion, production forecasts, or archive changes.
