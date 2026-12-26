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

**Archive fault found on the way.** The archive files July 2020 games of EN1, EN2 and TR1 under July 2019. The 66 EN1 rows are also duplicates of correctly dated games. The base model could therefore see later results during 2019-20. This study drops the misfiled rows and that season's forecasts for the three leagues. The archive itself is not changed. The dates have since been [corrected on load](football.md#corrected-dates-in-2019-20), after these results were computed: a rerun would not reproduce them exactly.

```sh
python scripts/evaluate_football_rating_stack.py select --cache CACHE
git commit docs/kanit/football_rating_stack/selection.json
python scripts/evaluate_football_rating_stack.py confirm --cache CACHE
```

## Result

**The bar was passed.** `pi_elo_context` with penalty 100 was selected. On 3,185 games of 2025-26 its log loss is lower and it gets 10 more picks right. The gain in correct picks is not distinguishable from zero. The gain is in the probabilities.

| Pooled 2025-26 | Base | Stack | Stack minus base (95% interval) |
|---|---:|---:|---:|
| Log loss | 1.00244 | 0.99448 | −0.00796 [−0.01216, −0.00357] |
| Brier | 0.59855 | 0.59374 | −0.00481 [−0.00733, −0.00219] |
| Correct 1X2 | 1,624 (51.0%) | 1,634 (51.3%) | +0.31 pp [−0.40, +1.03] |
| Double chance | 2,446 (76.8%) | 2,484 (78.0%) | +1.19 pp [−0.16, +2.62] |
| Draws predicted (823 occurred) | 1 | 0 | |

| League | Games | Correct 1X2 | Double chance | Brier | Log loss | Log loss change (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| EN1 | 362 | 172 → 174 | 274 → 277 | 0.6201 → 0.6176 | 1.0331 → 1.0266 | −0.0065 [−0.0198, +0.0071] |
| EN2 | 521 | 233 → 238 | 396 → 394 | 0.6386 → 0.6364 | 1.0580 → 1.0545 | −0.0034 [−0.0110, +0.0038] |
| ES1 | 359 | 194 → 197 | 265 → 271 | 0.5838 → 0.5754 | 0.9836 → 0.9742 | −0.0095 [−0.0220, +0.0041] |
| IT1 | 364 | 198 → 190 | 280 → 280 | 0.5943 → 0.5937 | 0.9964 → 0.9961 | −0.0003 [−0.0134, +0.0127] |
| DE1 | 292 | 163 → 163 | 225 → 235 | 0.5787 → 0.5665 | 0.9779 → 0.9596 | −0.0182 [−0.0347, −0.0012] |
| FR1 | 290 | 144 → 148 | 227 → 227 | 0.6005 → 0.5986 | 1.0043 → 1.0008 | −0.0035 [−0.0154, +0.0086] |
| NL1 | 288 | 149 → 148 | 221 → 227 | 0.5855 → 0.5778 | 0.9856 → 0.9719 | −0.0137 [−0.0289, +0.0023] |
| PT1 | 285 | 158 → 162 | 228 → 231 | 0.5577 → 0.5493 | 0.9414 → 0.9262 | −0.0152 [−0.0268, −0.0038] |
| TR1 | 75 | 34 → 36 | 53 → 63 | 0.6088 → 0.5909 | 1.0173 → 0.9793 | −0.0380 [−0.0568, −0.0199] |
| BR1 (2025) | 349 | 179 → 178 | 277 → 279 | 0.5929 → 0.5930 | 0.9930 → 0.9922 | −0.0007 [−0.0084, +0.0071] |

Log loss falls in all ten leagues, but the interval excludes zero only in DE1, PT1 and TR1. Italy loses eight correct picks, and that interval excludes zero.

Picks of at least 75% under the published rules. The two arms pick partly different games, so these rates are not a paired comparison.

| | Base | Stack |
|---|---:|---:|
| All | 1,383 of 1,725 (80.2%) | 1,397 of 1,667 (83.8%) |
| Double chance | 1,375 of 1,717 (80.1%) | 1,373 of 1,641 (83.7%) |
| 1X2 | 8 of 8 | 24 of 26 (92.3%) |

**Where the gain comes from** (descriptive, same games). Each row is the change against the base.

| Arm | Correct 1X2 | Log loss change (95% interval) |
|---|---:|---:|
| `recalibration`, no ratings | −5 | −0.0037 [−0.0056, −0.0019] |
| `pi` | +11 | −0.0075 [−0.0113, −0.0035] |
| `pi_elo` | +11 | −0.0076 [−0.0119, −0.0033] |
| Selected, ratings updated monthly | +2 | −0.0073 [−0.0111, −0.0033] |

Nearly half of the gain is recalibration of the current model. Pi-ratings give most of the rest. Elo, rest and stage add almost nothing. Fresher ratings explain little of the log loss gain.

## Limits

- Earlier model work already looked at 2025-26, including Davidson–Elo on these leagues. The season is unseen by this stack, not by the project. Games from a prospective shadow run would be the clean check.
- In 2024-25, the season that chose the candidate, the selected stack had 1,744 correct picks against 1,750 for the base, with lower log loss (0.98553 against 0.99256).
- The base is refitted monthly here and daily in production, so the gain over the production forecast may be smaller. That was not measured.
- The published pick thresholds were chosen for the base model, not for the stack.
- TR1 has 75 games, all from the first part of the season. Rest days ignore cups and European games.
- Archive results have day precision and no verified publication time.

Evidence: [selection.json](kanit/football_rating_stack/selection.json), [evidence.json](kanit/football_rating_stack/evidence.json). Published forecasts do not use the stack.

## Prospective shadow run

Registered on 2026-12-22, before any pair was written. Code: `scripts/run_football_stack_shadow.py` and `src/bbtahmin/football_rating_stack.py`.

- **Start.** 2026-12-24T00:00:00Z. No pair is written earlier.
- **Decision.** One primary read, all ten leagues together, at 500 settled pairs. It uses the first 500 by kickoff at the first run that has them, and is saved once in `primary_read.json`. Promote only if the 95% interval of the log loss gain excludes zero and correct 1X2 picks do not fall. Every other number, earlier or later, is descriptive. Nothing is promoted automatically.
- **Coefficients.** `pi_elo_context` with penalty 100, fitted once on 36,539 games through 2025-26 (2025 for BR1) and never refitted. File: [coefficients-v1.json](kanit/football_rating_stack/coefficients-v1.json), sha256 `5f6fee475b5ce0f03568fda9b747ad2473de83b114c23d0b145e568b5fa61d77`. Another version needs a new ledger and a new registration.
- **Pairs.** Each day, every frozen football forecast of these leagues whose game has not started gets one record in `data/football_stack_shadow/forecasts/`: the base probabilities copied from the frozen forecast, the stack probabilities, their inputs, hashes and the write time. The first record wins. A date-only fixture needs a later UTC day. Fixtures under review, and forecasts by another base model, are skipped with a reason.
- **Information.** Ratings use finals dated before the training cutoff of the frozen base forecast, so the stack never knows a result that the base could not know. League games dated between that cutoff and the match count for rest and stage by date only. The misdated July 2019 rows are left out here too.
- **Results.** The finals accepted by the live scorecard from the football ledger. Disputed, reviewed and date-only games stay unsettled.

Forecasts are frozen up to seven days ahead, so ratings are older here than in the study, where they ran to the day before the match. The gain may be smaller for that reason. The report is `data/football_stack_shadow/latest.md` after the first run.

```sh
python scripts/evaluate_football_rating_stack.py fit --cache CACHE   # done once
python -m scripts.run_football_stack_shadow --output FOLDER
```

## After the primary read

Fixed now, before any pair is written. Neither outcome changes the published list on its own.

- **If it passes.** Pick thresholds must be chosen again under a new registration before the stack feeds the list. The current thresholds were chosen for the base model.
- **If it fails.** Add one row to [accuracy-review.md](accuracy-review.md) with the primary read result and close the run.
