# Frozen-ledger basketball margin replay

Research only; no live forecasts, settlement evidence, ratings, or scorecard
were changed. Inputs are the basketball ledger at
`d928760420818478a56a94b32e17e5be43e9d07a`. Both arms use the same 538 scored
fixtures, including the 307 where the challenger defaults to the original
probability. No BSL final is inserted from the separate settlement audit.

For each frozen forecast, take only same-league residuals (actual margin
minus frozen predicted margin) with a saved final capture strictly earlier
than the forecast's freeze. At least 30 residuals are required. Estimate a
home-win probability by adding each residual to the target's frozen margin,
counting exact zero as half and applying a symmetric one-count prior. Blend
25% of this estimate into the original home-win probability. Missing margin
or sparse history leaves the exact original probability. This is one fixed
configuration, not a search on these outcomes.

| Same 538 games | Correct | Accuracy | Binary Brier | Log loss |
|---|---:|---:|---:|---:|
| Frozen winner probabilities | 359 | 66.73% | 0.199896 | 0.578175 |
| Frozen-margin residual blend | 359 | 66.73% | 0.199576 | 0.577518 |

Two picks changed: KBL gained one correct forecast and EuroCup Women lost
one. The 95% paired freeze-day bootstrap interval for the accuracy
difference is −0.54 to +0.55 percentage points. The small pooled
probability gains did not produce an accuracy gain; do not promote this
variant. Per-league measures and pending counts are in the JSON report.
The comparison is a reconstruction on already-scored games, not a second
prediction actually published before each tip.

```sh
PYTHONPATH=src:. python scripts/evaluate_frozen_basketball_margin.py --root .
```
