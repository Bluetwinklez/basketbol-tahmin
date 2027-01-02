# Football rating stack shadow run

Checked 2027-01-02 14:09 UTC. Pairs: 120. Settled: 61. Not settled: 59.

The only decision is read once, at 500 settled pairs. Until then every number here is descriptive.

## All settled pairs

61 games on 6 dates. Intervals resample match dates.

| | Base | Stack | Stack minus base (95% interval) |
|---|---:|---:|---:|
| Correct 1X2 | 31 (50.8%) | 30 (49.2%) | -1.64 [-7.55, +5.00] pp |
| Double chance | 47 (77.0%) | 47 (77.0%) | +0.00 [-4.65, +6.25] pp |
| Brier | 0.60540 | 0.59845 | -0.00695 [-0.03100, +0.00663] |
| Log loss | 1.01181 | 1.00141 | -0.01040 [-0.04715, +0.01051] |
| Picks of at least 75% | 34 of 39 (87.2%) | 28 of 35 (80.0%) | not paired |

## Picks of at least 75% by league (descriptive)

All settled pairs. Base and stack columns are not paired. The last four columns count games where both arms list a pick.

| League | Base | Stack | Both hit | Only base | Only stack | Neither |
|---|---:|---:|---:|---:|---:|---:|
| EN1 | 11 of 13 (84.6%) | 10 of 11 (90.9%) | 7 | 0 | 2 | 0 |
| EN2 | 20 of 23 (87.0%) | 15 of 21 (71.4%) | 14 | 3 | 0 | 1 |
| PT1 | 3 of 3 (100.0%) | 3 of 3 (100.0%) | 3 | 0 | 0 | 0 |

Research only. The published forecasts do not use the stack.
