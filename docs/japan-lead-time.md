# Japan day-before forecast: design check

Should Japan get a second, day-before forecast, as [NBA has](nba-day-before.md)? Checked on 23 December 2026. **No live run was started.** This is a design check on past games, not a registered test, and the numbers for 2024-26 were known before it. Nothing here changes a forecast.

Both arms use the production model of each fold. The early forecast sees results up to six UTC days before the game, the later one up to the day before, as in the [lead time study](basketball-lead-time.md). B.PREMIER and B.ONE are pooled.

| Seasons | Games | Correct: early → day before | Picks of at least 75%: early → day before | Log loss change (95% interval) |
|---|---:|---:|---:|---:|
| 2024-26 | 2,339 | 69.0% → 70.3% | 82.8% (801) → 83.5% (811) | −0.0036 [−0.0069, −0.0003] |
| 2026-27 so far | 658 | 69.3% → 69.9% | 82.8% (215) → 84.8% (231) | −0.0029 [−0.0137, +0.0093] |
| All | 2,997 | 69.0% → 70.2% | 82.8% (1,016) → 83.8% (1,042) | −0.0034 [−0.0069, +0.0000] |

## Why no live run

**The daily run is too early.** In 1,188 of the 2,997 games a team had also played in the 30 hours before, mostly the Saturday and Sunday pairs. The daily refresh at 06:30 UTC is 15:30 in Japan, when Saturday's games are still being played. It would see that earlier result in 2% of these games. A run has to start at 13:00 UTC or later to see all of them, and before about 02:00 UTC, the earliest start.

| Run hour the day before (UTC) | 06:30 | 09:00 | 11:00 | 13:00 |
|---|---:|---:|---:|---:|
| Earlier result visible | 2% | 70% | 88% | 100% |

This takes a result as public 2 hours 15 minutes after the start. How fast the source publishes finals has not been measured.

**The rest of the season is too small.** About 700 games are left. The table redraws whole match dates and counts how often a read would pass the bar of the NBA run: log loss interval below zero, and no fewer correct picks.

| Games | If the effect is as simulated | If it is half as large |
|---:|---:|---:|
| 700 | 25% | 13% |
| 1,200 | 32% | 14% |
| 3,000 | 50% | 19% |

The live effect is probably smaller than simulated: the first Japanese forecasts in the ledger are a median of 4.2 days early, not six.

## What would change this

- An evening refresh at 13:00 UTC or later, with a check that Saturday's finals have arrived by then.
- A sample of about 3,000 games, so several seasons, or a decision to accept the past-season evidence instead of a live test. That would need its own registration for the pick list.

```sh
python scripts/evaluate_japan_lead_time.py
```

Numbers: [result.json](kanit/japan_lead_time/result.json).
