# Basketball forecast lead time

What does freezing basketball forecasts about six days early cost? Research only. Nothing here changes a forecast.

## Protocol

Written and committed before any result was computed. Code: `scripts/evaluate_basketball_lead_time.py`.

- **Why.** The live ledger keeps the earliest frozen forecast of a game and never scores a newer one.
- **Football is not repeated.** [An earlier study](kanit/improvement/football-refit-cadence.md) (PR 95) compared one-day and seven-day leads there. In 2025-26 the daily refit got 1,539 of 3,018 matches right one day ahead and 1,541 seven days ahead, with log loss 1.00537 and 1.00564.
- **Leagues and seasons.** NBA, E, ABA, TR_BSL, UKR, ARG_LNB and KBL in 2024-25 and 2025-26. Earlier model work already saw both seasons.
- **FRESH.** Results through the UTC day before the game. This is the existing walk-forward, and the script reports the largest difference from it.
- **STALE.** Results through the sixth UTC day before the game. Ratings, form, rest and load come from the production feature code with the newer games removed, as a live run on that day would compute them. Production does not read the schedule for rest or load, so STALE does not either.
- **Same fit.** Both arms use one model per league and season, fitted on earlier seasons with ordinary features. Only the features of the predicted games differ.
- **Games.** Identical in both arms. Neutral-venue NBA and E games are left out, as in the [target pick study](target-picks.md).
- **Measures.** Correct picks, log loss and Brier (sum over both classes), with paired 95% intervals that resample match dates. For picks of at least 75%: count and hit rate per arm.
- **Bar.** A second, day-before forecast is recommended only if pooled log loss is better in FRESH with an interval that excludes zero, and FRESH does not have fewer correct picks.
- **Descriptive only.** Results per league and season, without NBA, and against STALE with schedule inputs (rest, back-to-back, load, road streak, games played) taken from FRESH. They decide nothing.

```sh
python scripts/evaluate_basketball_lead_time.py collect NBA --cache CACHE   # once per league
python scripts/evaluate_basketball_lead_time.py report --cache CACHE
```

## Result

**The bar is met, and NBA carries the gain.** Over 6,009 games FRESH has a better log loss, with an interval that excludes zero, and 23 more correct picks. Without NBA the difference is one correct pick and the log loss interval includes zero.

| Pooled | STALE | FRESH | FRESH minus STALE (95% interval) |
|---|---:|---:|---:|
| Correct picks | 4,032 (67.1%) | 4,055 (67.5%) | +0.38 pp [−0.10, +0.86] |
| Log loss | 0.60126 | 0.59889 | −0.0024 [−0.0038, −0.0010] |
| Brier | 0.41593 | 0.41377 | −0.0022 [−0.0034, −0.0009] |
| Picks of at least 75% | 1,051 of 1,249 (84.1%) | 1,084 of 1,286 (84.3%) | not paired |

FRESH changes 243 picks. It gives 37 more picks of at least 75%, at nearly the same hit rate.

**Descriptive only.** Every cell is STALE → FRESH. "Results lost" is the mean number of a team's league games that STALE cannot see and FRESH can.

| Group | Games | Results lost per team | Correct | Brier | Log loss | Log loss change (95% interval) | At least 75%: STALE | At least 75%: FRESH |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NBA | 2,631 | 2.10 | 1,759 → 1,781 | 0.4208 → 0.4165 | 0.6087 → 0.6039 | −0.0048 [−0.0073, −0.0024] | 382 of 463 (82.5%) | 419 of 498 (84.1%) |
| E | 725 | 0.50 | 460 → 456 | 0.4401 → 0.4384 | 0.6276 → 0.6258 | −0.0018 [−0.0057, +0.0020] | 123 of 149 (82.6%) | 124 of 152 (81.6%) |
| ABA | 507 | 0.20 | 397 → 393 | 0.3077 → 0.3097 | 0.4677 → 0.4698 | +0.0020 [−0.0013, +0.0056] | 229 of 259 (88.4%) | 232 of 262 (88.5%) |
| TR_BSL | 525 | 0.20 | 372 → 372 | 0.3816 → 0.3808 | 0.5659 → 0.5646 | −0.0014 [−0.0051, +0.0022] | 144 of 166 (86.7%) | 145 of 168 (86.3%) |
| UKR | 259 | 0.54 | 182 → 177 | 0.3751 → 0.3780 | 0.5479 → 0.5509 | +0.0030 [−0.0046, +0.0107] | 87 of 104 (83.7%) | 81 of 98 (82.7%) |
| ARG_LNB | 824 | 0.85 | 526 → 537 | 0.4467 → 0.4460 | 0.6372 → 0.6368 | −0.0004 [−0.0029, +0.0020] | 79 of 96 (82.3%) | 77 of 96 (80.2%) |
| KBL | 538 | 1.31 | 336 → 339 | 0.4675 → 0.4654 | 0.6605 → 0.6585 | −0.0020 [−0.0078, +0.0042] | 7 of 12 (58.3%) | 6 of 12 (50.0%) |
| Without NBA | 3,378 | | 2,273 → 2,274 | 0.4121 → 0.4117 | 0.5955 → 0.5950 | −0.0005 [−0.0022, +0.0012] | 669 of 786 (85.1%) | 665 of 788 (84.4%) |
| 2024-25 | 2,993 | | 2,003 → 2,019 | 0.4132 → 0.4102 | 0.5968 → 0.5937 | −0.0031 [−0.0051, −0.0012] | 539 of 626 (86.1%) | 555 of 643 (86.3%) |
| 2025-26 | 3,016 | | 2,029 → 2,036 | 0.4187 → 0.4173 | 0.6057 → 0.6041 | −0.0016 [−0.0037, +0.0005] | 512 of 623 (82.2%) | 529 of 643 (82.3%) |

- In 2025-26 alone the pooled log loss interval includes zero.
- ABA loses four correct picks in FRESH, and that interval excludes zero ([−1.61, −0.19] pp). FRESH changes only four picks there. In ARG_LNB the interval for the 11 extra correct picks excludes zero too. These are two of many comparisons.
- Giving STALE the schedule inputs (rest, load and similar) reduces its log loss from 0.60126 to 0.60042. FRESH is still better by 0.0015 [0.0003, 0.0028]. About a third of the gap therefore comes from dates alone, and the rest from newer scores.

## Checks

- FRESH reproduces the stored walk-forward forecast of every game: the largest difference is below 1e-15.
- Replaying FRESH with the code that builds STALE gives identical features. This covers every game of six leagues and 120 NBA games (every 20th match date).
- Tests confirm that a changed result inside the window never moves a STALE feature, that one on the sixth day does, and that STALE equals a build with the recent games deleted by hand. They check ratings, form, rest and load separately.

## Limits

- Both seasons were already seen by earlier model work.
- STALE is a simulation, not the forecasts that were issued. It uses a fixed six days. In the current ledgers the median lead is 6.1 to 6.7 days for the other six leagues but only 1.9 days for TR_BSL.
- Days are UTC, as in production. For a late NBA game, FRESH can therefore include results from earlier the same evening in the United States. A team plays at most once a day, so its own previous game is never from that evening.
- Archive results have no verified publication time. FRESH assumes each result was available by the next UTC day.
- Only games of the same league count. EuroLeague teams also play domestic games that neither arm sees.
- Injuries and line-ups are in neither arm. A later forecast could use them, but this study does not measure that.

## Design for a day-before ledger

Built later for NBA only, with stricter pairing rules: [nba-day-before.md](nba-day-before.md).

- **Record.** The scheduled run at 06:30 UTC already refreshes the sources. A new step after it calls the unchanged `tahmin_et` for each confirmed fixture that starts within the next 24 hours and stores it with the existing `prospective.freeze`. A missed run leaves a gap that is never filled later.
- **Separate folder.** `data/basketball_day_before/forecasts/`, one file per game, never overwritten. The commit guard already treats `data/**/forecasts/` as frozen. `daily.py`, the scorecard and the pick list do not read this folder, so first forecasts, cohorts and the pick registration stay as they are.
- **Score.** A separate report compares both forecasts of the same game, using the finals already in `data/basketball_ledger`. Games whose first forecast was itself made within 24 hours are listed but not compared. The first forecast remains the headline record.
- **Register first.** Leagues, measures, the number of games and the reading date are fixed in a protocol before the first record. This study supports NBA as the primary league. The others would be descriptive.
- **Files to add.** `scripts/run_basketball_day_before.py`, its tests and its protocol.
- **Files to change.** `.github/workflows/sports-data.yml` (one step, and the copy into `data/`) and `docs/INDEX.md`.
- **Prediction modules.** None changes, so no new experiment epoch starts.

Evidence: [evidence.json](kanit/basketball_lead_time/evidence.json).
