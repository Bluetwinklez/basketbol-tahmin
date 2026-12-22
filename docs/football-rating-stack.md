# Football rating stack

Can goal-difference ratings improve football 1X2 when they are stacked on the current model? Research only. Nothing here changes a forecast.

## Protocol

Written and committed before any result was computed. Code: `scripts/evaluate_football_rating_stack.py`.

- **Not tried before.** No earlier work here used pi-ratings or a stack on the model. [Davidson–Elo](kanit/improvement/football-davidson-elo.md) replaced the model with an Elo that ignores goal margins, and PR 179 blended in a gradient booster. Neither was promoted.
- **Base.** The walk-forward forecasts behind [target-picks.md](target-picks.md) for EN1, EN2, ES1, IT1, DE1, FR1, NL1, PT1, TR1 and BR1. The cached favourite and double chance probabilities give back the full 1X2 vector.
- **Features.** Pi-ratings (learning rates 0.035 and 0.7), goal-based Elo (K = 10 × (1 + goal margin)), rest days up to 14, and season stage (games played / 38, at most 1). Rating settings are published defaults and are not tuned. All games of a date are predicted before any is learned. Only league games count as rest.
- **Stack.** Multinomial logistic regression, pooled, with league intercepts. The ridge penalty pulls towards the base forecast. Each season is predicted from earlier seasons whose games all precede it.
- **Candidates.** `recalibration` (base only), `pi`, `pi_elo`, `pi_elo_context` (adds rest and stage).
- **Selection.** The penalty (1, 10, 100, 1000) comes from 2015-16 to 2023-24, the candidate from 2024-25 log loss. A BR1 season belongs to the year it is named after.
- **Confirmation.** 2025-26 (2025 for BR1) once, after `selection.json` is committed. Paired 95% intervals resample match dates. The other candidates, and the chosen one with ratings updated only at month starts like the base, are descriptive and decide nothing.
- **Promotion bar.** The pooled log loss gain has an interval that excludes zero, and correct picks do not fall.

**Archive fault found on the way.** The archive files July 2020 games of EN1, EN2 and TR1 under July 2019. The 66 EN1 rows are also duplicates of correctly dated games. The base model could therefore see later results during 2019-20. This study drops the misfiled rows and that season's forecasts for the three leagues. The archive itself is not changed.

```sh
python scripts/evaluate_football_rating_stack.py select --cache CACHE
git commit docs/kanit/football_rating_stack/selection.json
python scripts/evaluate_football_rating_stack.py confirm --cache CACHE
```
