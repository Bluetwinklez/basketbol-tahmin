# Football 1X2: recent points surprise adjusted for opponent strength

Research only. This replay tests whether recent results contain information beyond the expected points of the current default opponent model. Nothing in production, the forecast ledger or its scorecard was changed.

For each team's preceding eight same-league matches within 90 days in the same season, calculate actual points minus expected points from a fresh opponent forecast that excludes that match and all other same-day finals. Shrink the average toward zero by eight pseudo-matches. Use the difference in team form to adjust the home/away logits and its absolute size to adjust draw odds within the three-way forecast. Both teams need four prior eligible matches; otherwise the prediction is exactly the reference. Train the two ridge-regularized coefficients separately by league on the two preceding seasons, before the target season. Retain all target fixtures, even without a valid form feature, and score paired by fixture identity, with day-block intervals.

| League | Holdout | Correct, reference → candidate | Brier | Log loss |
|---|---|---:|---:|---:|
| Premier League | 2025–26 | 187/380 → 185/380 | .617839 → .617991 | 1.030285 → 1.030311 |
| Championship | 2025–26 | 247/557 → 246/557 | .641965 → .641896 | 1.062909 → 1.062755 |
| Both | 2025–26 | 434/937 → 431/937 | .632180 → .632201 | 1.049678 → 1.049597 |
| Premier League | 2026–27 so far | 62/140 → 65/140 | .623179 → .624274 | 1.037859 → 1.039528 |
| Championship | 2026–27 so far | 104/240 → 105/240 | .647675 → .647225 | 1.070602 → 1.069877 |
| Both | 2026–27 so far | 166/380 → 170/380 | .638650 → .638769 | 1.058539 → 1.058696 |

Form was available on 1,141/1,317 fixtures. Pooled correct picks moved from 600/1,317 to 601/1,317. Across the two periods there were 361 actual draws; neither arm selected any as its top result. The 2026–27 accuracy increase did not repeat in 2025–26, and pooled probability quality in the newer season slightly degraded. **Do not promote.** Championship probability errors moved favorably in both periods but the differences are small and the paired day-block intervals span zero. This does not support 70% full-coverage 1X2 accuracy.

Replay from the repo root: `PYTHONPATH=src:. python scripts/evaluate_football_surprise_form.py --output /tmp/football-surprise-form.json`. The JSON includes league/season metrics, fixed parameters via script hash, and an input manifest digest. Dates, not exact historical publication timestamps, were available. There are no lineup, xG, odds, continental matches or cup fixtures in this feature. The historical sample is separate from 181/356 (50.8%) in the December 11 live scorecard; do not score these experiments as actual forecasts.
