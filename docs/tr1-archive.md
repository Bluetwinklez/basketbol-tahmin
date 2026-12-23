# TR1 2025-26: completed scores and one recomputation

## Protocol

Fixed on 22 December 2026, before any hit rate with the added scores was computed. It changes no rule, threshold, model, stored row or frozen forecast.

**The gap.** `data/football/TR1_2025-26.json.gz` holds all 306 games, but only 99 have a score (8 August to 3 November 2025). The other 207 are `unverified`. The pinned `openfootball/europe` file has no score for them, and on this date that repository had no newer revision.

**Added scores.** The score matrix of [Süper Lig 2025-26 on English Wikipedia](https://en.wikipedia.org/w/index.php?title=2025%E2%80%9326_S%C3%BCper_Lig&oldid=1391302603) (CC BY-SA 4.0, Wikipedia contributors). It has one score per home and away pair, so it matches the stored fixtures without guessing. It has no dates: the stored OpenFootball dates are kept, and a game moved after the calendar stopped updating may carry its old date. On the 99 games that both sources score, they agree on all. The 207 added scores are not checked against a second publisher.

**Kept apart.** The scores are in [scores.json](kanit/tr1_archive/scores.json) and are not read by any collector, forecast or settlement. Adding them to the live archive would change the history behind current TR1 forecasts.

**This is a further look at a season already seen.** 2025-26 confirmed the listed TR1 rule, and the 75% minimum was chosen after those results. The added games were not scored by that study, but this is not clean evidence.

**One recomputation.**

- Same code path as [target-picks.md](target-picks.md): `football_rows` of `scripts/evaluate_target_picks.py`, the production model refitted at the start of every month, the same exclusions.
- TR1 double chance picks of 2025-26 with a probability of at least 75%, the published minimum. No other threshold is tried.
- Reported: picks, hits, 95% Wilson interval; always "12" on the same games; and the same split into the games that already had a score and the added games.
- Before it, the stored 37 of 53 is reproduced from the unchanged archive as a check of the code.
- The result is reported whatever it is. No rule is changed, suspended or registered because of it.

## Result

One run on 22 December 2026. The stored 37 of 53 was reproduced first. Numbers: [result.json](kanit/tr1_archive/result.json). Code: `scripts/evaluate_tr1_archive.py`.

| TR1 double chance, 2025-26, at least 75% | Picks | Model (95% Wilson) | Always "12", same games (95% Wilson) |
|---|---:|---|---|
| Stored archive | 53 | 37, 69.8% [56.5%, 80.5%] | 35, 66.0% [52.6%, 77.3%] |
| **Completed scores** | **168** | **130, 77.4% [70.5%, 83.1%]** | 116, 69.0% [61.7%, 75.5%] |
| of which already scored | 53 | 37, 69.8% [56.5%, 80.5%] | 35, 66.0% [52.6%, 77.3%] |
| of which added | 115 | 93, 80.9% [72.7%, 87.0%] | 81, 70.4% [61.5%, 78.0%] |

- The model could be evaluated on 282 of the 306 games, against 75 before. The rest carry history issues, which production refuses.
- The completed hit rate is above 75%, but its interval reaches down to 70.5%.
- The listed rule, its stored record and every number in [target-picks.md](target-picks.md) stay as they are.
