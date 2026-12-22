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
