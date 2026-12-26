# NBA day-before forecast

Does a second forecast, made on the day before an NBA game, beat the first one? The [lead time study](basketball-lead-time.md) found a small gain in NBA only, on past seasons. This run checks it on live games. The first forecasts, their scorecard and the pick list do not change.

## Protocol

Registered on 2026-12-22, before any code or record existed. Code: `scripts/run_nba_day_before.py`.

- **League.** NBA only. No other league is recorded.
- **Games.** Starts from 2026-12-24T00:00:00Z and before 2027-07-01T00:00:00Z. No earlier game is recorded.
- **Later forecast.** The unchanged production model, run after the daily refresh for each game that starts within 24 hours of the actual clock. The first record of a game is kept and never replaced. A game without a record stays without one. Nothing is written in the last five minutes before the start or later.
- **First forecast.** The earliest frozen forecast in `data/basketball_ledger`. It must be more than 24 hours older than the later one, for the same teams and start time, from the same named model.
- **Data gate.** Both forecasts must have passed the production data gate. NBA forecasts frozen before the history fix of December 2026 did not see this season's results, and comparing against them would flatter the later forecast. The history freshness check of the daily run must also be clean when the later forecast is made.
- **Refusals.** A game that fails any rule is not recorded, and the report names the reason. A later run may still record it if the rules then hold.
- **One read.** At the first refresh with at least **650** settled pairs, on the first 650 by start time and event ID. It is written once to `primary_read.json` and never recomputed. Recording stops after it.
- **Measures.** Primary: later minus first log loss, with a 95% interval that resamples New York match dates. Also correct picks, Brier, and count and hit rate of picks of at least 75%. The code is that of the lead time study.
- **No early verdict.** Before the read, the report shows counts only: no hit rate, no loss and no probability.

## Why 650 pairs

The planned number was 400. That is too few. The table redraws whole match dates from the 2,631 simulated NBA pairs of the study and counts how often a read would pass.

| Settled pairs | Log loss interval below zero | Both conditions | Both, if the real effect is half as large |
|---:|---:|---:|---:|
| 400 | 34% | 30% | 12% |
| 650 | 51% | 46% | 16% |
| 800 | 58% | 53% | 18% |
| 2,000 | 93% | 90% | 39% |

- **Even 650 is weak.** If the simulated effect (−0.0048 log loss) is real, the read passes less than half of the time. With no effect it passes about 2.5% of the time.
- **More is not reachable this season.** Usable first forecasts begin with games around 30 December. In each of the last two seasons about 760 games were played from then to mid-April, and about 850 including the playoffs. Past run times would have caught about 96% of tipoffs. Refusals and moved games cost some more. So 650 should be reached around early April, 800 only if almost nothing is lost, and 2,000 not at all.

## What follows from the read

Fixed now. Nothing changes automatically.

- **Pass:** the log loss interval lies below zero and the later forecast does not have fewer correct picks. Only this supports a proposal to use the later forecast in the pick list, for later games and under a new registration.
- **Anything else:** no proposal. Add one row to [accuracy-review.md](accuracy-review.md) and close the run. Because the power is low, a miss does not show that the later forecast is no better. An interval above zero shows that it is worse.
- **Fewer than 650 pairs by 2027-07-01:** no read and no verdict. The run closes as inconclusive and is not extended.
