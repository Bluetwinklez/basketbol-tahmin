# Football rating stack shadow run

Checked 2026-12-30 14:45 UTC. Pairs: 104. Settled: 41. Not settled: 63.

The only decision is read once, at 500 settled pairs. Until then every number here is descriptive.

## All settled pairs

41 games on 4 dates. Intervals resample match dates.

| | Base | Stack | Stack minus base (95% interval) |
|---|---:|---:|---:|
| Correct 1X2 | 17 (41.5%) | 15 (36.6%) | -4.88 [-9.84, +0.00] pp |
| Double chance | 29 (70.7%) | 29 (70.7%) | +0.00 [+0.00, +0.00] pp |
| Brier | 0.67017 | 0.67429 | +0.00411 [-0.02655, +0.01238] |
| Log loss | 1.10248 | 1.10691 | +0.00443 [-0.05158, +0.02114] |
| Picks of at least 75% | 18 of 23 (78.3%) | 15 of 21 (71.4%) | not paired |

## Picks of at least 75% by league (descriptive)

All settled pairs. Base and stack columns are not paired. The last four columns count games where both arms list a pick.

| League | Base | Stack | Both hit | Only base | Only stack | Neither |
|---|---:|---:|---:|---:|---:|---:|
| EN1 | 4 of 6 (66.7%) | 4 of 5 (80.0%) | 2 | 0 | 2 | 0 |
| EN2 | 11 of 14 (78.6%) | 8 of 13 (61.5%) | 7 | 2 | 0 | 1 |
| PT1 | 3 of 3 (100.0%) | 3 of 3 (100.0%) | 3 | 0 | 0 | 0 |

Research only. The published forecasts do not use the stack.
