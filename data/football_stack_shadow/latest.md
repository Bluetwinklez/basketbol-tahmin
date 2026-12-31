# Football rating stack shadow run

Checked 2026-12-31 14:56 UTC. Pairs: 110. Settled: 48. Not settled: 62.

The only decision is read once, at 500 settled pairs. Until then every number here is descriptive.

## All settled pairs

48 games on 5 dates. Intervals resample match dates.

| | Base | Stack | Stack minus base (95% interval) |
|---|---:|---:|---:|
| Correct 1X2 | 22 (45.8%) | 20 (41.7%) | -4.17 [-8.96, +0.00] pp |
| Double chance | 35 (72.9%) | 36 (75.0%) | +2.08 [+0.00, +8.33] pp |
| Brier | 0.64508 | 0.64372 | -0.00136 [-0.03300, +0.00976] |
| Log loss | 1.06731 | 1.06417 | -0.00314 [-0.05252, +0.01668] |
| Picks of at least 75% | 24 of 29 (82.8%) | 20 of 26 (76.9%) | not paired |

## Picks of at least 75% by league (descriptive)

All settled pairs. Base and stack columns are not paired. The last four columns count games where both arms list a pick.

| League | Base | Stack | Both hit | Only base | Only stack | Neither |
|---|---:|---:|---:|---:|---:|---:|
| EN1 | 10 of 12 (83.3%) | 9 of 10 (90.0%) | 6 | 0 | 2 | 0 |
| EN2 | 11 of 14 (78.6%) | 8 of 13 (61.5%) | 7 | 2 | 0 | 1 |
| PT1 | 3 of 3 (100.0%) | 3 of 3 (100.0%) | 3 | 0 | 0 | 0 |

Research only. The published forecasts do not use the stack.
