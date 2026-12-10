# CBA pregame total: same-season bias correction (not promoted)

**Decision: retain the baseline.** The candidate lowered pooled retrospective
absolute error but did not improve either season under the newer 40-minute rules.
The [2025–26 rule announcement](https://www.sport.gov.cn/n20001280/n20067662/n20067613/c29245826/content.html)
confirms the change from 12- to 10-minute quarters. The existing model already
normalizes historical scores to 40 minutes; this experiment does not repeat or
replace that normalization.

Baselines and candidates use exactly the same games from the current archive
and rerun the same `cba-ridge-per40-v1` chronological season folds. The only
candidate change adds the sum of earlier same-season actual-minus-predicted
totals divided by the count of earlier games plus 40. The 40 zero-residual
pseudo-games are a fixed research setting, not fitted to these results. Update
only after an entire China calendar date ends, reset at the season boundary,
and never use a same-date final. The addition does not change margins or winner
probabilities; this was a total-score test, not a winner-model change.

| Season | Games | Total MAE baseline → candidate | Winner accuracy (both) | Binary Brier (both) | Log Loss (both) |
|---|---:|---:|---:|---:|---:|
| 2023–24 (48 min) | 563 | 16.838 → 15.732 | 74.60% | .178620 | .533291 |
| 2024–25 (48 min) | 497 | 15.932 → 15.976 | 75.05% | .165860 | .502192 |
| 2025–26 (40 min) | 453 | 14.161 → 14.184 | 72.63% | .177641 | .520952 |
| 2026–27 (40 min, partial) | 25 | 12.726 → 12.930 | 56.00% | .271632 | .762763 |
| Pooled | 1,538 | 15.690 → 15.309 | 73.86% | .175720 | .523337 |

Weekly paired bootstrap results are exploratory; there are only 25 early
2026–27 games, not a reliable current-season holdout. This is an offline
backtest, not live performance, and cannot establish original publication
times or cover games missing from the archive. No model selection, change to
production, archived scores or registered predictions is proposed.

Reproduce from the repository root with the locked Python dependencies:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_cba_total_offset.py
```

See [metrics.json](metrics.json) for the pinned input hash and unrounded results.
