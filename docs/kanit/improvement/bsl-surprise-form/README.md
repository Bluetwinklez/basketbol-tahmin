# BSL: does winning above Elo expectation improve recent form?

This research compares two fixed logistic baselines on the same 525 completed BSL games. The reference uses pregame Elo difference, home court, smoothed margin, opponent-adjusted point margin, and rest differential. The candidate adds only the difference in wins above pregame Elo expectation over each team's last six league games in the current season. Dividing by game count plus three shrinks small samples toward zero. Neither is the production model.

For each held-out season, the scaler and coefficients are fitted on its two preceding seasons only, with no target-season tuning. Within the target season, observed results update the input state only on later UTC dates. Regression tests change a same-day outcome and replay a truncated archive to check this rule. The tracked archive provides game dates, not historical first publication times.

| Season | Games | Correct, reference → candidate | Binary Brier | Log Loss |
|---|---:|---:|---:|---:|
| 2024–25 | 264 | 189 → 190 | .19114 → .19151 | .56289 → .56336 |
| 2025–26 | 261 | 191 → 191 | .18628 → .18571 | .55565 → .55458 |
| Pooled | 525 | 380 → 381 | .18872 → .18862 | .55929 → .55899 |

The paired day-block 95% intervals for all pooled deltas contain zero. Log Loss and Brier worsened in 2024–25. The candidate stays in research; no archive, production parameters, forecast or live accuracy claim changed. The JSON uses the repository's two-class sum for Brier, twice the binary convention in this table.

Reproduce from the pinned checkout and dependency lock:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_bsl_surprise_form.py --output /tmp/bsl-surprise-form.json
```
