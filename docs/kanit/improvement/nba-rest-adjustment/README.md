# NBA: single-team short rest versus unchanged Elo

Did one team playing the previous day improve the probability attached to a fixed Elo pick? This is a separate experiment from the [two live NBA Cup semifinals](../nba-input-freshness/README.md) and is not a test of the production scorer. The broader product already contains rest features; this measures the incremental value of just one explicitly defined indicator against the fresh-input raw Elo baseline.

- The prior start is the last strictly earlier regular-season tip for each team. Short rest means a gap of 6–30 hours inclusive; the model uses only the difference in indicators, so both rested or both short rest is unchanged. No scores enter the feature; same-team duplicate times, an inconsistent overlap, and missing prior starts fail closed.
- One fixed ridge-regularized logit offset (penalty 4, no intercept) was fitted on the 94 Dec 1–7 UTC evaluation games in the 2022 and 2023 starting seasons; only 23 have differing rest. No labels from the 2024 or 2025 windows enter the fit. The fixed Elo arms do not update on holdout outcomes; the unchanged history cutoff is Nov 30 at 00:00 UTC.
- Start times come from the historical archive, not contemporaneous fixture captures. No observed local travel, lineup or exact game-end information is inferred. The paired bootstrap samples UTC game days rather than treating all games as independent.

| Held-out NBA window | Games | Different rest | Winners (baseline → adjusted) | Binary Brier | Log Loss |
|---|---:|---:|---:|---:|---:|
| 2024 | 51 | 12 | 33 → 34 | .19431 → .18291 | .56408 → .54015 |
| 2025 | 55 | 17 | 37 → 37 | .23341 → .23188 | .66141 → .65646 |
| Combined | 106 | 29 | 70 → 71 | .21460 → .20832 | .61459 → .60050 |

The pooled gain is small: its paired 95% intervals include no change (Brier delta roughly −.01367 to +.00047; Log Loss delta −.03003 to +.00148). No fitting choices were adjusted using the holdout, and the production model, archive and recorded forecasts are unchanged. The next meaningful test is a prospectively frozen NBA calendar cohort that includes distinct short-rest fixtures.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.audit_nba_rest_adjustment
```

See [machine-readable result](results.json) for fit coefficient, archive hash and paired metrics.
