# 1X2 replay: empirical score distributions

This research tests a different score mechanism, rather than increasing the draw prior. The reference is the opponent-adjusted model with a fresh same-day-exclusive cutoff. The candidate draws two goal marginals from the previous 16 same-league, same-season matches: own goals for and opponent goals against receive equal weight. Each histogram is smoothed with 12 pseudo-matches from earlier league results on the corresponding home/away side. Multiplying the marginals gives win, draw and loss probabilities, without assuming Poisson score distributions. This still assumes independence between the two marginal scores.

A single mixture weight blends this alternative with the reference, fitted separately per league on the two prior archive seasons by minimizing log loss. No target outcomes choose the weight. When either team has fewer than six earlier games the exact reference is used; all fixtures stay in both arms. Neither this fixture nor any other same-day scores are visible to feature generation, and model fitting excludes all same-day and future dates. Historical data does not establish the original publication time. These repeated historical holdouts are exploratory, not a prospective acceptance result.

| League | Period | Fixtures | Shape input available | Correct, reference → fitted candidate | Brier (both) | Log loss (both) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Premier League | 2025–26 | 380 | 320 | 187 → 187 | .617839 | 1.030285 |
| Championship | 2025–26 | 557 | 484 | 247 → 247 | .641965 | 1.062909 |
| Premier League | 2026–27 to date | 140 | 80 | 62 → 62 | .623179 | 1.037859 |
| Championship | 2026–27 to date | 241 | 166 | 105 → 105 | .647257 | 1.069961 |

The fitted weight was **exactly zero in all four fits**. Hence neither accuracy nor probability errors improved, and no correct or incorrect pick changed. Across both periods and leagues the result was **601/1,318 (45.6%)**, including 361 actual draws, with no top draw picks. The JSON includes a deliberately unfitted diagnostic with 100% empirical-shape weight when available and the same fallback otherwise. Its results cannot select a weight or justify promotion.

As a diagnostic only, forcing the empirical distribution raised correct picks 434→439 in 2025–26 and 167→169 in 2026–27. That made probability quality worse in both periods: Brier .632180→.641582 and .638410→.640750, log loss 1.049678→1.064086 and 1.058165→1.062255. Even this arm picked zero draws. The newer holdout's +2 correct reflects two net away improvements, not solving draws. **Do not promote.**

Run from the repository root:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_football_goal_shape.py --output /tmp/goal-shape.json
```

Two independent locked-dependency runs were byte-identical. The recorded holdouts use archive inputs at base fabab43f077a5c502d3855b2925a6d65eec0818f. No archived scores, old picks, live scorecard, production model, collector or workflow are changed by this experiment.
