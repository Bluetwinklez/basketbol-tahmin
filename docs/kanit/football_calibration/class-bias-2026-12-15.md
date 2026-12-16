# Football 1X2 class-bias replay, 2026-12-15

**Decision: do not promote.** The candidate corrected two more picks on the
same 429 games, but both probability scores worsened. Neither arm made a draw
its top pick, although 112 games ended in draws.

| Same frozen cohort | Correct | Accuracy | Brier | Log loss |
|---|---:|---:|---:|---:|
| Archived forecasts | 216/429 | 50.35% | 0.611488 | 1.021331 |
| Class-bias challenger | 218/429 | 50.82% | 0.612515 | 1.023835 |

Six top picks changed. Italy and the Netherlands gained one correct pick each;
the other seven leagues were unchanged, including the Süper Lig (16/26).
The replay applies the existing scorecard inclusion rules to both arms. For each
forecast, it can use only final observations captured strictly before that
forecast's original freeze time. The challenger multiplies the three frozen
probabilities by the pooled observed-to-expected class-count ratios (20
pseudo-counts per class on both sides) and renormalizes. It falls back unchanged
with fewer than 30 qualifying prior matches (87 forecasts); these matches remain
in both denominators. Report-only dataset, no traffic, source or ledger writes.

Run on repository snapshot `d17dfd983e468275f870aedfcc264bfa72d126bc` with
this script applied, using the repository's locked Python environment:

```sh
PYTHONPATH=src:. python scripts/evaluate_football_class_bias.py
```

The script emits Accuracy, Brier and Log Loss by league. This is a chronological
replay, not independently recorded predictions from the challenger. It does not
test fixture coverage gaps, establish a better production model, or show 70%
accuracy.
