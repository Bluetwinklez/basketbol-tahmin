# Live NBA model without this season's results

**The fault is fixed; an accuracy gain is not yet proven.** Until 22 December 2026 the live NBA model knew three games of 2026–27. It now reads all 435 finished games. On the 93 live forecasts already scored, the repaired input gives 60 correct picks instead of 55, but every interval includes zero.

How the overlay works is described in [nba-daily.md](nba-daily.md). The [script](../scripts/evaluate_nba_fresh_history.py) docstring holds the protocol, committed before the comparison was computed. Numbers per game are in the [evidence file](kanit/improvement/basketball/nba-fresh-history.json).

## Replay of the 93 scored live forecasts

Each forecast was rebuilt at its own freeze time through the production entry point. The fresh arm adds only games that tipped off at least four hours before the freeze (339–378 games).

| History | Correct | Accuracy | Log loss | Brier (two-class sum) |
|---|---:|---:|---:|---:|
| Stale, as live | 55 | 59.14% | 0.6705 | 0.4772 |
| Fresh | 60 | 64.52% | 0.6561 | 0.4635 |

| Fresh − stale | Change | 95% interval |
|---|---:|---|
| Accuracy, points | +5.38 | −6.19 to +16.67 |
| Log loss | −0.0144 | −0.0449 to +0.0078 |
| Brier | −0.0137 | −0.0427 to +0.0072 |

- 19 picks changed: 12 became correct, 7 became wrong.
- The stale arm reproduces all 93 frozen probabilities (largest gap below 1e-15), so the missing results are the only difference between the arms.
- Intervals resample only 12 New York game days. The sample is small.
- 3 of the 93 frozen forecasts passed the data-quality gate; the rest did not.

The repair is justified by the wrong input, not by this result.

## Backfill check

The overlay holds 432 games; three openers were already in the archive. All 435 match the Basketball Reference schedule on date, teams, score, overtime and season. One tipoff differs, by 17 minutes. Two games are marked neutral by ESPN.

## Other leagues

Newest result the model reads against the newest settled game in the ledger, 22 December:

| League | Model | Ledger | Lag, days |
|---|---|---|---:|
| E | 18 Dec | 18 Dec | 0 |
| KBL | 22 Dec | 22 Dec | 0 |
| ABA | 21 Dec | 21 Dec | 0 |
| ECW | 3 Dec | 3 Dec | 0 |
| FEC | 16 Dec | 16 Dec | 0 |
| UKR | 20 Dec | 20 Dec | 0 |
| TR_BSL | 20 Dec (date only) | 20 Dec | 0 |
| ARG_LNB | 22 Dec | 22 Dec | 0 |
| JP_B1, JP_B2 | 20 Dec | none settled | – |
| PBA_GOV | 25 Oct | none settled | – |
| **NBA before the fix** | **21 Oct** | **22 Dec** | **62** |

This compares the newest game only; it does not detect gaps inside a season. The PBA_GOV source refresh was failing on 22 December.

## Limits

- The replay assumes the backlog was filled before the first freeze. It cannot use capture times, because the backfill was captured on 22 December; it relies on scheduled tipoff plus four hours.
- Frozen forecasts never change. Pending NBA forecasts recorded before the fix keep their stale inputs and will enter the scorecard as they are.
- Changing `runtime_history.py` starts a new paired-experiment epoch.
- NBA predictions do not flag the overlay in `artifact_status`, as EuroLeague predictions do. That code is in `tahmin.py`, outside this change. The overlay hash is recorded in each new frozen file.
