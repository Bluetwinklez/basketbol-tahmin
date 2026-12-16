# England: do club-level draw tendencies improve 1X2?

The repository's December 10 [live scorecard](../../live_scorecard/scorecard.md#football) shows 94 draws in 356 scored pregame football predictions and zero draws as the most likely result. This is not a missing draw-probability field: the historical Opponent predictions for England below emit meaningful probabilities whose draw class rarely outranks both win classes. Calibration and most-likely accuracy are separate questions.

Compare the untouched Opponent model, a prior-season league draw intercept, and the same intercept plus a regularized club draw residual. The residual averages each club's prior observed draw indicators minus the Opponent model's prior draw probabilities, over 365 days with 12 zero-residual pseudo-games. Use no outcome from the fixture date or preceding UTC date. The underlying model fits monthly with the target month held out. The calibration coefficients come from the preceding season's out-of-fold predictions, while rolling features use only older dates. Home/away relative odds are unchanged; there is no forced draw threshold. Team-level effects are estimated separately for the Premier League and Championship.

| Fixed cohort | Hits, baseline → club | Brier, baseline → club | Log Loss, baseline → club | Draw picks → correct |
|---|---:|---:|---:|---:|
| Premier League 2025–26 | 178/380 → 178/380 | .620018 → .618955 | 1.032884 → 1.030335 | 0 → 0 |
| Championship 2025–26 | 244/557 → 244/557 | .642468 → .643335 | 1.063651 → 1.065020 | 4 → 1 |
| Premier League 2026–27 partial | 63/140 → 63/140 | .624625 → .620762 | 1.039385 → 1.032077 | 0 → 0 |
| Championship 2026–27 partial | 104/240 → 104/240 | .650056 → .649796 | 1.073647 → 1.073007 | 0 → 0 |

In the 937-match completed-season pair, the club signal's pooled Brier was slightly worse and its Log Loss advantage was smaller than for the simple intercept. In the 380-match active-season archive both losses improved modestly, but paired 95% day-block intervals include zero. Across **1,317 historical matches, 589 correct (44.72%) remains 589**. No improvement in winner selection. This experiment does not show an error in the live data and does not supersede the broader live scorecard. Archive publication times and missing fixtures are not independently verified; this is research evidence only, not a promotion.

Run with pinned requirements:
```sh
PYTHONPATH=src:. python scripts/evaluate_en_draw_residual.py --output /tmp/en-draw-residual.json
```
