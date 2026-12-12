# Does a short gap between English league fixtures improve 1/X/2?

**Research only; keep the production model.** Both arms use the same daily
opponent-adjusted goal forecasts, strictly excluding finals on or after the
fixture's date. Define short turnaround as 1–3 calendar days since the club's
previous league fixture. Both clubs must have a prior league date 1–14 days
earlier; else the candidate copies the reference without dropping the match.
This is a domestic calendar proxy, not actual rest: cup, international,
travel and lineup information are not measured.

Using only the previous two seasons' date-only replays, fit two ridge-regularized
Poisson offsets by league: a short-turnaround imbalance applied with opposite
signs, and the mean short-turnaround flag applied to both scoring rates.
Clamp coefficient training to ±0.20. Fit offsets once before each target season.
There is no target-season coefficient fitting or draw override. Calculate the
three outcome probabilities from the adjusted goals on the same fixtures.

| Season | League | Correct, ref. → candidate | Brier ↓ | Log Loss ↓ | Actual draws | Draws called, ref. → candidate |
|---|---|---:|---:|---:|---:|---:|
| 2025-26 | EN1 | 187/380 → 185/380 | 0.617839 → 0.622951 | 1.030285 → 1.037452 | 104 | 0 → 0 |
| 2025-26 | EN2 | 247/557 → 248/557 | 0.641965 → 0.640596 | 1.062909 → 1.060966 | 149 | 0 → 0 |
| 2025-26 | Combined | 434/937 → 433/937 | 0.632180 → 0.633440 | 1.049678 → 1.051430 | 253 | 0 → 0 |
| 2026-27 | EN1 | 62/140 → 62/140 | 0.623179 → 0.624160 | 1.037859 → 1.039601 | 42 | 0 → 0 |
| 2026-27 | EN2 | 104/240 → 103/240 | 0.647675 → 0.649296 | 1.070602 → 1.073114 | 66 | 0 → 0 |
| 2026-27 | Combined | 166/380 → 165/380 | 0.638650 → 0.640035 | 1.058539 → 1.060767 | 108 | 0 → 0 |

Out of 1,317 scored fixtures, 1,209 have both earlier league dates within
14 days and 367 have a short gap by the above rule. Overall correct picks
fall from 600 to 598. Neither arm calls any of the 361 draws. Probability
errors increase in each pooled target season. The paired day-block
intervals do not establish a gain. No frozen forecast, model default,
archive or live report was changed.

[Machine-readable report](football-league-rest.json) lists coefficients,
prior eligible counts, matched results and intervals. Replay with locked
dependencies in the repository root:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_football_league_rest.py --output /tmp/football-league-rest.json
```
