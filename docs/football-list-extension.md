# Pick list: one test of every unlisted pair

## Protocol

Fixed on 22 December 2026, before any number under it was computed. Nothing here is revised after the results. It adds no rule and changes no listed rule, model or frozen forecast.

**Pairs: 26, tested together.** Every (league, market) pair without a rule in [policy.json](kanit/target_picks/policy.json), for leagues served live: basketball codes in `daily.LEAGUES` and football leagues with frozen forecasts in `data/football_ledger`.

- Basketball winner: KBL, PBA_GOV.
- EN1: 1X2, over/under 2.5, both teams to score.
- EN2: 1X2, over/under 2.5, both teams to score.
- ES1: double chance, both teams to score.
- IT1, DE1, FR1: over/under 2.5, both teams to score.
- NL1: both teams to score.
- PT1, TR1: 1X2, over/under 2.5, both teams to score.
- BR1: 1X2, over/under 2.5, both teams to score.

**This is a further look at seasons already seen.** The same seasons chose and confirmed the listed rules, and most of these pairs were already rejected on them. No correction for testing 26 pairs is applied. A pass is weak evidence; only games from a later registration on would be a clean test.

**Predictions.** The unchanged production walk-forward of [target-picks.md](target-picks.md), run one league at a time, through `basketball_rows` and `football_rows` of `scripts/evaluate_target_picks.py`, with today's archive (July 2020 games dated in 2020). The same exclusions apply.

**Seasons.** As in that study. Completed seasons are every walk-forward season up to the confirmation season, which is 2025-26, or 2025 for BR1. Earlier ones are the selection seasons. No 2026-27 result is read, except the live ledger below.

**Pick.** The model's favourite side of the market with a probability of at least 75%. No threshold is searched.

**A pair passes only if all hold:**

1. All completed seasons together: at least 100 picks, with a 95% Wilson lower bound of at least 70%.
2. The confirmation season: at least 20 picks, with a hit rate of at least 70%.
3. On the same picked games, all completed seasons together, the model's picks win more often than every fixed choice of the market: home, away (winner); home, draw, away (1X2); 1X, X2, 12 (double chance); over, under; yes, no. For each, the 95% interval of the paired difference (model hit minus fixed hit) must be above zero. The interval is the 2.5th and 97.5th percentiles of 10,000 resamples of match dates with replacement (seed 20261222); all picks of a date stay together.

A season without a prediction contributes no picks. The live ledger (retrospective, data gate applied for basketball) is reported apart and decides nothing.

**Listed pairs.** The same run is compared with the stored counts of the listed football rules, to show whether the date correction changed them. No listed rule changes whatever the comparison shows.

**If a pair passes** it is not added. That needs a separate decision and a new registration.
