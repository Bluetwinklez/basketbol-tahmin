# Basketball rating stack

Do margin ratings or recalibration improve basketball winner forecasts when they are stacked on the current model? Research only. Nothing here changes a forecast.

## Protocol

Written and committed before any result was computed. Code: `scripts/evaluate_basketball_rating_stack.py`. It follows [football-rating-stack.md](football-rating-stack.md).

- **Closest earlier work.** No earlier study stacked running ratings on the model for these leagues. A frozen previous-season margin residual added nothing in EuroLeague and KBL (branch `codex/agent2-basketball-candidates`). [Regional recalibration](kanit/improvement/regional-calibration-v1) lowered accuracy and worsened log loss in ABA, UKR, TR_BSL and ARG_LNB together; it was fitted per league on half a season, here it is pooled. The [home advantage](kanit/improvement/basketball-home-advantage.md), [workload](kanit/improvement/basketball-rest-decay.md) and 25-point Elo cap (PR 172) studies changed the model's own inputs.
- **What the base already uses.** Elo with a margin multiplier, two opponent-adjusted points ratings (rates 0.04 and 0.12, uncapped), smoothed margins, rest, back-to-back and seven-day load differences, and optionally season stage and venue form. New here are the margin cap, separate home and away ratings, and learning on top of the finished forecast.
- **Base.** The walk-forward winner forecasts behind [target-picks.md](target-picks.md) for E, NBA, KBL, TR_BSL, ABA, UKR, JP_B1, JP_B2 and ARG_LNB. ECW, FEC and PBA_GOV have too little history.
- **Ratings.** Each team has a home and an away points rating. The error of the expected margin, with the result capped at 20 points, moves the rating of that venue by 0.1 and the other by 0.07. A new season keeps 75%. These are round defaults and are not tuned.
- **Features.** `margin` is home rating minus the opponent's away rating. `home_edge` is the home team's home rating minus its own away rating. Context is rest days up to 7, back-to-back, league games in the last 7 days (each for both teams) and season stage (days since the league's first game / 240, at most 1).
- **Dates.** All games of a date are predicted before any is learned. NBA and ARG_LNB use local dates, because evening games there fall on the next UTC day.
- **Stack.** Logistic regression with the base log-odds as offset, pooled, with league intercepts. The ridge penalty pulls towards the base. Each season is predicted from earlier seasons, using only games before its first date.
- **Candidates.** `recalibration` (base only), `margin`, `margin_home`, `margin_home_context`.
- **Selection.** The penalty (1, 10, 100, 1000) comes from 2017-18 to 2023-24, the candidate from 2024-25 log loss.
- **Confirmation.** 2025-26 once, after `selection.json` is committed. Paired 95% intervals resample match dates. Brier is the sum over both classes.
- **Promotion bar.** The pooled log loss gain has an interval that excludes zero, and correct picks do not fall. Results per league, without NBA and for the other candidates are descriptive and decide nothing.

```sh
python scripts/evaluate_basketball_rating_stack.py select --cache CACHE
git commit docs/kanit/basketball_rating_stack/selection.json
python scripts/evaluate_basketball_rating_stack.py confirm --cache CACHE
```

## Result

**The bar was missed on both conditions.** `margin_home_context` with penalty 10 was selected. On 4,216 games of 2025-26 it gets 15 fewer picks right, and the interval of its small log loss gain includes zero. The stack is not promoted.

| Pooled 2025-26 | Base | Stack | Stack minus base (95% interval) |
|---|---:|---:|---:|
| Correct picks | 2,869 (68.1%) | 2,854 (67.7%) | −0.36 pp [−1.04, +0.32] |
| Log loss | 0.59897 | 0.59751 | −0.0015 [−0.0041, +0.0013] |
| Brier | 0.41287 | 0.41146 | −0.0014 [−0.0037, +0.0010] |
| Picks of at least 75% | 838 of 1,016 (82.5%) | 957 of 1,174 (81.5%) | not paired |

| League | Games | Correct | Brier | Log loss | Log loss change (95% interval) | At least 75%: base | At least 75%: stack |
|---|---:|---:|---:|---:|---:|---:|---:|
| E | 399 | 247 → 247 | 0.4456 → 0.4447 | 0.6345 → 0.6336 | −0.0009 [−0.0051, +0.0033] | 64 of 81 (79.0%) | 75 of 96 (78.1%) |
| NBA | 1,316 | 900 → 885 | 0.4132 → 0.4129 | 0.6012 → 0.6003 | −0.0009 [−0.0057, +0.0038] | 210 of 254 (82.7%) | 259 of 318 (81.4%) |
| KBL | 270 | 167 → 174 | 0.4725 → 0.4744 | 0.6665 → 0.6695 | +0.0030 [−0.0072, +0.0137] | 3 of 7 (42.9%) | 8 of 16 (50.0%) |
| TR_BSL | 261 | 194 → 190 | 0.3675 → 0.3678 | 0.5508 → 0.5512 | +0.0003 [−0.0069, +0.0077] | 95 of 112 (84.8%) | 89 of 107 (83.2%) |
| ABA | 248 | 183 → 184 | 0.3469 → 0.3474 | 0.5164 → 0.5183 | +0.0019 [−0.0045, +0.0082] | 95 of 112 (84.8%) | 91 of 106 (85.8%) |
| UKR | 127 | 86 → 89 | 0.3798 → 0.3753 | 0.5574 → 0.5512 | −0.0062 [−0.0161, +0.0039] | 32 of 38 (84.2%) | 33 of 38 (86.8%) |
| JP_B1 | 780 | 531 → 532 | 0.4107 → 0.4089 | 0.5969 → 0.5948 | −0.0022 [−0.0056, +0.0012] | 204 of 254 (80.3%) | 215 of 267 (80.5%) |
| JP_B2 | 420 | 302 → 305 | 0.3849 → 0.3766 | 0.5662 → 0.5571 | −0.0091 [−0.0177, +0.0001] | 105 of 119 (88.2%) | 120 of 138 (87.0%) |
| ARG_LNB | 395 | 259 → 248 | 0.4538 → 0.4528 | 0.6454 → 0.6463 | +0.0009 [−0.0125, +0.0140] | 30 of 39 (76.9%) | 67 of 88 (76.1%) |

No league has a log loss or correct-pick interval that excludes zero. The JP_B2 Brier interval just does ([−0.01599, −0.00003]), one of many comparisons here.

**Descriptive only.** Change against the base on the same games.

| Arm | Correct | Log loss change (95% interval) | Correct without NBA | Log loss change without NBA |
|---|---:|---:|---:|---:|
| Selected, `margin_home_context` | −15 | −0.0015 [−0.0041, +0.0013] | 0 (1,969 of 2,900) | −0.0017 [−0.0049, +0.0014] |
| `recalibration` | 0 | −0.0002 [−0.0004, +0.0001] | −1 | −0.0002 [−0.0006, +0.0002] |
| `margin` | −10 | −0.0017 [−0.0039, +0.0007] | −3 | −0.0012 [−0.0041, +0.0018] |
| `margin_home` | −11 | −0.0015 [−0.0037, +0.0008] | −4 | −0.0011 [−0.0041, +0.0018] |

Recalibration does almost nothing. In football it gave nearly half of the gain, so the basketball base has no comparable pooled calibration error to remove. The ratings add little to a model that already contains two margin ratings.

## Limits

- Earlier model work already looked at 2025-26. The season is unseen by this stack, not by the project.
- The gain was already small before confirmation: in 2024-25 the selected stack had log loss 0.58451 against 0.58503 for the base, with 2,828 correct picks against 2,831.
- NBA is 31% of the confirmation games and 43% of the 26,571 training games. JP_B1 and JP_B2 have two earlier seasons and ARG_LNB has one.
- Rest and load count games of the same league only. NBA and EuroLeague games at neutral venues have no base forecast and are left out, but they do teach the ratings.
- Archive results have no verified publication time.

Evidence: [selection.json](kanit/basketball_rating_stack/selection.json), [evidence.json](kanit/basketball_rating_stack/evidence.json).
