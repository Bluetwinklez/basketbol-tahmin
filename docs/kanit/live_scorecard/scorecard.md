# Live forecast scorecard

Data cutoff (UTC) **2026-12-05T15:56:57.035843+00:00**.

## Definitions

- **Cohort**. One game per league and event ID, using the earliest checksum-verified frozen forecast. A timezone-aware start must be present and strictly later than the freeze. Basketball finals are joined by forecast checksum and fixture identity across saved settlement checks, including checks that reference earlier Argentina and prospective forecast records. Football uses publisher finals from the saved daily report joined to immutable forecasts by fixture identity and freeze time. Community publisher finals lack official verification. Football finals with date-only kickoff evidence, disputed finals and matches flagged for fixture review are excluded.
- **Cutoff**. Latest saved settlement check timestamp used, with each sport's cutoff reported separately. Basketball includes the per-record check timestamps, which can follow the report's start time.
- **Accuracy**. Fraction of games where the highest-probability class occurred. Ties break in class order.
- **Log loss**. Mean negative natural log of the realized class probability, floored at 1e-15.
- **Brier**. Mean squared error of the home-win probability for basketball, (p_home − y_home)². Football sums the squared probability errors over home, draw and away before averaging.
- **Confidence intervals**. 95% Wilson score intervals for accuracy. Log loss and Brier use the 2.5th and 97.5th percentiles of 2,000 bootstrap samples of games with replacement (NumPy default_rng seed 20261124, reset per cohort). Games are the resampling unit.
- **Always home**. Assigns probability 1 to home and 0 to every other class.
- **Expanding rate**. Per-league class counts from eligible ledger finals known strictly before each forecast was frozen. Add one prior count per class, giving a uniform forecast at cold start. Basketball uses the earliest saved final capture time. Football uses the earliest matching independent observation of each scored final. Scored football games without a matching observation time are excluded from the historical counts.
- **Market**. Use only complete decimal odds greater than 1 from the frozen prediction. Read decimal_odds by class, or oran_ev and oran_dep for basketball. Normalize reciprocals to sum to one. The market row and its companion model row cover the same odds-available games.
- **Calibration**. Group by highest forecast probability in left-closed 10 percentage-point bins, with 100% included in the last bin. Observed frequency is the fraction whose top pick occurred. Bins begin at 50% for basketball and 30% for football to cover all 1X2 favourites.

## Basketball

Ledger cutoff (UTC) **2026-12-05T15:55:46.839956+00:00**.
Class order is home, away.
Ledger availability: pending: 150, scored: 441.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 441 | 69.4% [64.9%, 73.5%] | 0.5720 [0.5349, 0.6094] | 0.1970 [0.1810, 0.2135] |
| Total | Always home | 441 | 57.8% [53.2%, 62.3%] | 14.5674 [13.0010, 16.1338] | 0.4218 [0.3764, 0.4671] |
| Total | Expanding league rate | 441 | 53.1% [48.4%, 57.7%] | 0.7035 [0.6876, 0.7203] | 0.2545 [0.2471, 0.2622] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 43 | 67.4% [52.5%, 79.5%] | 0.5698 [0.4468, 0.7030] | 0.1973 [0.1432, 0.2561] |
| ABA | Always home | 43 | 60.5% [45.6%, 73.6%] | 13.6549 [8.8355, 18.4742] | 0.3953 [0.2558, 0.5349] |
| ABA | Expanding league rate | 43 | 60.5% [45.6%, 73.6%] | 0.6781 [0.6226, 0.7346] | 0.2425 [0.2153, 0.2702] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 52 | 65.4% [51.8%, 76.8%] | 0.5988 [0.5199, 0.6885] | 0.2060 [0.1696, 0.2476] |
| ARG_LNB | Always home | 52 | 59.6% [46.1%, 71.8%] | 13.9484 [9.9631, 18.5978] | 0.4038 [0.2885, 0.5385] |
| ARG_LNB | Expanding league rate | 52 | 61.5% [48.0%, 73.5%] | 0.6831 [0.6450, 0.7234] | 0.2450 [0.2262, 0.2648] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 82 | 58.5% [47.7%, 68.6%] | 0.6459 [0.5640, 0.7330] | 0.2305 [0.1937, 0.2694] |
| E | Always home | 82 | 52.4% [41.8%, 62.9%] | 16.4270 [12.6361, 20.2178] | 0.4756 [0.3659, 0.5854] |
| E | Expanding league rate | 82 | 52.4% [41.8%, 62.9%] | 0.6986 [0.6776, 0.7189] | 0.2526 [0.2423, 0.2626] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 97 | 72.2% [62.5%, 80.1%] | 0.5802 [0.5042, 0.6609] | 0.1983 [0.1647, 0.2338] |
| FEC | Always home | 97 | 62.9% [53.0%, 71.8%] | 12.8185 [9.6139, 16.0231] | 0.3711 [0.2784, 0.4639] |
| FEC | Expanding league rate | 97 | 61.9% [51.9%, 70.9%] | 0.6928 [0.6391, 0.7454] | 0.2474 [0.2229, 0.2707] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 45 | 57.8% [43.3%, 71.0%] | 0.6951 [0.6261, 0.7729] | 0.2498 [0.2169, 0.2866] |
| KBL | Always home | 45 | 55.6% [41.2%, 69.1%] | 15.3506 [10.7454, 20.7233] | 0.4444 [0.3111, 0.6000] |
| KBL | Expanding league rate | 45 | 57.8% [43.3%, 71.0%] | 0.6926 [0.6565, 0.7291] | 0.2497 [0.2320, 0.2675] |
| KBL | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 24 | 62.5% [42.7%, 78.8%] | 0.5678 [0.4472, 0.6894] | 0.1947 [0.1404, 0.2511] |
| UKR | Always home | 24 | 66.7% [46.7%, 82.0%] | 11.5129 [5.7565, 18.7085] | 0.3333 [0.1667, 0.5417] |
| UKR | Expanding league rate | 24 | 58.3% [38.8%, 75.5%] | 0.6806 [0.6266, 0.7411] | 0.2439 [0.2173, 0.2736] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 130 | 54.8% | 57.7% |
| Total | 60%–70% | 131 | 64.9% | 62.6% |
| Total | 70%–80% | 94 | 75.5% | 74.5% |
| Total | 80%–90% | 57 | 85.1% | 87.7% |
| Total | 90%–100% | 29 | 94.7% | 100.0% |
| ABA | 50%–60% | 10 | 55.1% | 60.0% |
| ABA | 60%–70% | 11 | 64.5% | 45.5% |
| ABA | 70%–80% | 12 | 76.0% | 66.7% |
| ABA | 80%–90% | 8 | 87.4% | 100.0% |
| ABA | 90%–100% | 2 | 94.1% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 16 | 64.0% | 62.5% |
| ARG_LNB | 70%–80% | 16 | 75.6% | 87.5% |
| ARG_LNB | 80%–90% | 1 | 82.7% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 23 | 55.2% | 52.2% |
| E | 60%–70% | 25 | 65.4% | 36.0% |
| E | 70%–80% | 23 | 75.0% | 73.9% |
| E | 80%–90% | 9 | 84.2% | 88.9% |
| E | 90%–100% | 2 | 94.5% | 100.0% |
| ECW | 50%–60% | 21 | 54.7% | 81.0% |
| ECW | 60%–70% | 18 | 64.9% | 83.3% |
| ECW | 70%–80% | 14 | 76.1% | 78.6% |
| ECW | 80%–90% | 24 | 85.0% | 83.3% |
| ECW | 90%–100% | 21 | 95.1% | 100.0% |
| FEC | 50%–60% | 25 | 54.6% | 64.0% |
| FEC | 60%–70% | 35 | 65.3% | 71.4% |
| FEC | 70%–80% | 21 | 76.3% | 71.4% |
| FEC | 80%–90% | 12 | 84.1% | 83.3% |
| FEC | 90%–100% | 4 | 93.5% | 100.0% |
| KBL | 50%–60% | 26 | 55.0% | 53.8% |
| KBL | 60%–70% | 14 | 64.3% | 71.4% |
| KBL | 70%–80% | 5 | 72.5% | 40.0% |
| KBL | 80%–90% | 0 | — | — |
| KBL | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 0 | — | — |
| TR_BSL | 60%–70% | 0 | — | — |
| TR_BSL | 70%–80% | 0 | — | — |
| TR_BSL | 80%–90% | 0 | — | — |
| TR_BSL | 90%–100% | 0 | — | — |
| UKR | 50%–60% | 6 | 55.4% | 16.7% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 3 | 74.1% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 0 | — | — |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 441 | 10.7806 |
| Total | Total MAE | 441 | 13.7853 |
| Total | 80% margin interval coverage | 441 | 83.0% |
| Total | 80% total interval coverage | 441 | 78.2% |
| Total | 80% margin interval mean width | 441 | 36.5325 |
| Total | 80% total interval mean width | 441 | 42.8246 |
| ABA | Margin MAE | 43 | 8.9016 |
| ABA | Total MAE | 43 | 14.5989 |
| ABA | 80% margin interval coverage | 43 | 76.7% |
| ABA | 80% total interval coverage | 43 | 72.1% |
| ABA | 80% margin interval mean width | 43 | 28.9908 |
| ABA | 80% total interval mean width | 43 | 45.4319 |
| ARG_LNB | Margin MAE | 52 | 9.2873 |
| ARG_LNB | Total MAE | 52 | 16.5973 |
| ARG_LNB | 80% margin interval coverage | 52 | 84.6% |
| ARG_LNB | 80% total interval coverage | 52 | 63.5% |
| ARG_LNB | 80% margin interval mean width | 52 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 52 | 39.7370 |
| E | Margin MAE | 82 | 10.1982 |
| E | Total MAE | 82 | 16.1290 |
| E | 80% margin interval coverage | 82 | 80.5% |
| E | 80% total interval coverage | 82 | 79.3% |
| E | 80% margin interval mean width | 82 | 29.7505 |
| E | 80% total interval mean width | 82 | 45.9507 |
| ECW | Margin MAE | 98 | 13.1501 |
| ECW | Total MAE | 98 | 12.8026 |
| ECW | 80% margin interval coverage | 98 | 81.6% |
| ECW | 80% total interval coverage | 98 | 84.7% |
| ECW | 80% margin interval mean width | 98 | 45.1193 |
| ECW | 80% total interval mean width | 98 | 44.1885 |
| FEC | Margin MAE | 97 | 11.4181 |
| FEC | Total MAE | 97 | 12.1863 |
| FEC | 80% margin interval coverage | 97 | 88.7% |
| FEC | 80% total interval coverage | 97 | 78.4% |
| FEC | 80% margin interval mean width | 97 | 42.3996 |
| FEC | 80% total interval mean width | 97 | 39.3057 |
| KBL | Margin MAE | 45 | 8.3499 |
| KBL | Total MAE | 45 | 12.8161 |
| KBL | 80% margin interval coverage | 45 | 84.4% |
| KBL | 80% total interval coverage | 45 | 80.0% |
| KBL | 80% margin interval mean width | 45 | 31.9264 |
| KBL | 80% total interval mean width | 45 | 43.8688 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 0 | — |
| TR_BSL | Total MAE | 0 | — |
| TR_BSL | 80% margin interval coverage | 0 | — |
| TR_BSL | 80% total interval coverage | 0 | — |
| TR_BSL | 80% margin interval mean width | 0 | — |
| TR_BSL | 80% total interval mean width | 0 | — |
| UKR | Margin MAE | 24 | 11.6784 |
| UKR | Total MAE | 24 | 10.5202 |
| UKR | 80% margin interval coverage | 24 | 79.2% |
| UKR | 80% total interval coverage | 24 | 87.5% |
| UKR | 80% margin interval mean width | 24 | 32.9459 |
| UKR | 80% total interval mean width | 24 | 40.8564 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 441 | 13 | 7 | 6 |
| ABA | 43 | 0 | 0 | 0 |
| ARG_LNB | 52 | 5 | 4 | 1 |
| E | 82 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 97 | 0 | 0 | 0 |
| KBL | 45 | 6 | 3 | 3 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 24 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-05T15:56:57.035843+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 1, fixture review: 27, no verified kickoff: 128, pending: 107, scored: 261.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 261 | 53.6% [47.6%, 59.6%] | 1.0051 [0.9570, 1.0549] | 0.5994 [0.5657, 0.6344] |
| Total | Always home | 261 | 42.1% [36.3%, 48.2%] | 19.9822 [17.8649, 22.0995] | 1.1571 [1.0345, 1.2797] |
| Total | Expanding league rate | 261 | 41.4% [35.6%, 47.4%] | 1.1178 [1.0799, 1.1562] | 0.6764 [0.6536, 0.6999] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 22 | 63.6% [43.0%, 80.3%] | 0.9599 [0.7510, 1.1833] | 0.5685 [0.4221, 0.7295] |
| DE1 | Always home | 22 | 50.0% [30.7%, 69.3%] | 17.2694 [10.9896, 23.5492] | 1.0000 [0.6364, 1.3636] |
| DE1 | Expanding league rate | 22 | 50.0% [30.7%, 69.3%] | 1.1440 [0.9548, 1.3432] | 0.6877 [0.5775, 0.7978] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 39 | 48.7% [33.9%, 63.8%] | 1.0373 [0.9333, 1.1407] | 0.6221 [0.5498, 0.6956] |
| EN1 | Always home | 39 | 46.2% [31.6%, 61.4%] | 18.5978 [13.2841, 23.9115] | 1.0769 [0.7692, 1.3846] |
| EN1 | Expanding league rate | 39 | 46.2% [31.6%, 61.4%] | 1.0744 [1.0077, 1.1407] | 0.6495 [0.6014, 0.6955] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 65 | 50.8% [38.9%, 62.5%] | 1.0456 [0.9624, 1.1288] | 0.6262 [0.5685, 0.6846] |
| EN2 | Always home | 65 | 46.2% [34.6%, 58.1%] | 18.5978 [14.3469, 22.8487] | 1.0769 [0.8308, 1.3231] |
| EN2 | Expanding league rate | 65 | 46.2% [34.6%, 58.1%] | 1.1113 [1.0424, 1.1858] | 0.6697 [0.6274, 0.7144] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 29 | 51.7% [34.4%, 68.6%] | 1.0272 [0.8727, 1.1849] | 0.6127 [0.5057, 0.7160] |
| ES1 | Always home | 29 | 27.6% [14.7%, 45.7%] | 25.0108 [19.0559, 29.7748] | 1.4483 [1.1034, 1.7241] |
| ES1 | Expanding league rate | 29 | 13.8% [5.5%, 30.6%] | 1.1974 [1.1341, 1.2591] | 0.7376 [0.6946, 0.7774] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 24 | 54.2% [35.1%, 72.1%] | 1.0194 [0.8932, 1.1550] | 0.6131 [0.5232, 0.7105] |
| FR1 | Always home | 24 | 33.3% [18.0%, 53.3%] | 23.0259 [15.8303, 28.7823] | 1.3333 [0.9167, 1.6667] |
| FR1 | Expanding league rate | 24 | 45.8% [27.9%, 64.9%] | 1.0583 [0.8818, 1.2712] | 0.6349 [0.5342, 0.7539] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 31 | 54.8% [37.8%, 70.8%] | 0.9404 [0.7995, 1.0790] | 0.5541 [0.4543, 0.6514] |
| IT1 | Always home | 31 | 51.6% [34.8%, 68.0%] | 16.7123 [11.1415, 22.2831] | 0.9677 [0.6452, 1.2903] |
| IT1 | Expanding league rate | 31 | 38.7% [23.7%, 56.2%] | 1.0811 [1.0225, 1.1446] | 0.6542 [0.6162, 0.6939] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 30 | 50.0% [33.2%, 66.8%] | 1.0456 [0.8865, 1.2029] | 0.6274 [0.5178, 0.7356] |
| NL1 | Always home | 30 | 30.0% [16.7%, 47.9%] | 24.1771 [18.4207, 29.9336] | 1.4000 [1.0667, 1.7333] |
| NL1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.1451 [1.0364, 1.2605] | 0.6929 [0.6206, 0.7694] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 14 | 64.3% [38.8%, 83.7%] | 0.8964 [0.6954, 1.1007] | 0.5264 [0.3822, 0.6750] |
| PT1 | Always home | 14 | 50.0% [26.8%, 73.2%] | 17.2694 [7.4012, 27.1376] | 1.0000 [0.4286, 1.5714] |
| PT1 | Expanding league rate | 14 | 50.0% [26.8%, 73.2%] | 1.1977 [0.9774, 1.4399] | 0.7279 [0.5782, 0.8776] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 7 | 71.4% [35.9%, 91.8%] | 0.7819 [0.5633, 0.9746] | 0.4443 [0.2866, 0.5833] |
| TR1 | Always home | 7 | 42.9% [15.8%, 75.0%] | 19.7364 [9.8682, 29.6047] | 1.1429 [0.5714, 1.7143] |
| TR1 | Expanding league rate | 7 | 42.9% [15.8%, 75.0%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 38 | 38.5% | 42.1% |
| Total | 40%–50% | 124 | 44.7% | 50.0% |
| Total | 50%–60% | 63 | 54.3% | 57.1% |
| Total | 60%–70% | 24 | 63.5% | 79.2% |
| Total | 70%–80% | 9 | 72.9% | 55.6% |
| Total | 80%–90% | 3 | 82.6% | 66.7% |
| Total | 90%–100% | 0 | — | — |
| BR1 | 30%–40% | 0 | — | — |
| BR1 | 40%–50% | 0 | — | — |
| BR1 | 50%–60% | 0 | — | — |
| BR1 | 60%–70% | 0 | — | — |
| BR1 | 70%–80% | 0 | — | — |
| BR1 | 80%–90% | 0 | — | — |
| BR1 | 90%–100% | 0 | — | — |
| DE1 | 30%–40% | 2 | 39.1% | 0.0% |
| DE1 | 40%–50% | 5 | 44.7% | 100.0% |
| DE1 | 50%–60% | 8 | 53.2% | 62.5% |
| DE1 | 60%–70% | 5 | 65.5% | 60.0% |
| DE1 | 70%–80% | 0 | — | — |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 6 | 38.3% | 33.3% |
| EN1 | 40%–50% | 23 | 45.5% | 47.8% |
| EN1 | 50%–60% | 8 | 54.8% | 62.5% |
| EN1 | 60%–70% | 2 | 60.5% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 12 | 38.2% | 33.3% |
| EN2 | 40%–50% | 35 | 44.8% | 48.6% |
| EN2 | 50%–60% | 14 | 54.4% | 71.4% |
| EN2 | 60%–70% | 3 | 62.2% | 66.7% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 5 | 38.6% | 40.0% |
| ES1 | 40%–50% | 10 | 44.4% | 50.0% |
| ES1 | 50%–60% | 9 | 54.4% | 44.4% |
| ES1 | 60%–70% | 3 | 63.7% | 100.0% |
| ES1 | 70%–80% | 2 | 72.5% | 50.0% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 14 | 45.5% | 50.0% |
| FR1 | 50%–60% | 5 | 53.6% | 60.0% |
| FR1 | 60%–70% | 2 | 63.0% | 50.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 3 | 38.6% | 33.3% |
| IT1 | 40%–50% | 13 | 44.9% | 46.2% |
| IT1 | 50%–60% | 10 | 55.0% | 50.0% |
| IT1 | 60%–70% | 4 | 64.2% | 100.0% |
| IT1 | 70%–80% | 1 | 75.9% | 100.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 4 | 39.2% | 75.0% |
| NL1 | 40%–50% | 16 | 43.6% | 43.8% |
| NL1 | 50%–60% | 5 | 54.5% | 40.0% |
| NL1 | 60%–70% | 1 | 63.5% | 100.0% |
| NL1 | 70%–80% | 3 | 71.0% | 33.3% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 1 | 38.3% | 100.0% |
| PT1 | 40%–50% | 6 | 43.8% | 50.0% |
| PT1 | 50%–60% | 3 | 53.5% | 33.3% |
| PT1 | 60%–70% | 3 | 63.6% | 100.0% |
| PT1 | 70%–80% | 1 | 79.9% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 2 | 38.6% | 50.0% |
| TR1 | 40%–50% | 2 | 41.5% | 50.0% |
| TR1 | 50%–60% | 1 | 52.1% | 100.0% |
| TR1 | 60%–70% | 1 | 60.5% | 100.0% |
| TR1 | 70%–80% | 1 | 72.5% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 170 | 65.1% | 110 | 42.1% | 43.8% |
| Total | draw | 0 | 0.0% | 63 | 24.1% | 23.6% |
| Total | away | 91 | 34.9% | 88 | 33.7% | 32.7% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 18 | 81.8% | 11 | 50.0% | 48.5% |
| DE1 | draw | 0 | 0.0% | 5 | 22.7% | 20.6% |
| DE1 | away | 4 | 18.2% | 6 | 27.3% | 30.9% |
| EN1 | home | 28 | 71.8% | 18 | 46.2% | 43.8% |
| EN1 | draw | 0 | 0.0% | 12 | 30.8% | 24.8% |
| EN1 | away | 11 | 28.2% | 9 | 23.1% | 31.4% |
| EN2 | home | 42 | 64.6% | 30 | 46.2% | 43.2% |
| EN2 | draw | 0 | 0.0% | 17 | 26.2% | 24.6% |
| EN2 | away | 23 | 35.4% | 18 | 27.7% | 32.3% |
| ES1 | home | 18 | 62.1% | 8 | 27.6% | 45.6% |
| ES1 | draw | 0 | 0.0% | 7 | 24.1% | 23.6% |
| ES1 | away | 11 | 37.9% | 14 | 48.3% | 30.8% |
| FR1 | home | 17 | 70.8% | 8 | 33.3% | 41.1% |
| FR1 | draw | 0 | 0.0% | 3 | 12.5% | 24.2% |
| FR1 | away | 7 | 29.2% | 13 | 54.2% | 34.7% |
| IT1 | home | 15 | 48.4% | 16 | 51.6% | 41.6% |
| IT1 | draw | 0 | 0.0% | 7 | 22.6% | 23.7% |
| IT1 | away | 16 | 51.6% | 8 | 25.8% | 34.7% |
| NL1 | home | 16 | 53.3% | 9 | 30.0% | 42.8% |
| NL1 | draw | 0 | 0.0% | 8 | 26.7% | 21.1% |
| NL1 | away | 14 | 46.7% | 13 | 43.3% | 36.1% |
| PT1 | home | 11 | 78.6% | 7 | 50.0% | 49.0% |
| PT1 | draw | 0 | 0.0% | 4 | 28.6% | 23.8% |
| PT1 | away | 3 | 21.4% | 3 | 21.4% | 27.2% |
| TR1 | home | 5 | 71.4% | 3 | 42.9% | 39.4% |
| TR1 | draw | 0 | 0.0% | 0 | 0.0% | 23.5% |
| TR1 | away | 2 | 28.6% | 4 | 57.1% | 37.1% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 91 | 0 | 19 |
| Total | draw | 40 | 0 | 23 |
| Total | away | 39 | 0 | 49 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 11 | 0 | 0 |
| DE1 | draw | 4 | 0 | 1 |
| DE1 | away | 3 | 0 | 3 |
| EN1 | home | 15 | 0 | 3 |
| EN1 | draw | 8 | 0 | 4 |
| EN1 | away | 5 | 0 | 4 |
| EN2 | home | 23 | 0 | 7 |
| EN2 | draw | 11 | 0 | 6 |
| EN2 | away | 8 | 0 | 10 |
| ES1 | home | 7 | 0 | 1 |
| ES1 | draw | 5 | 0 | 2 |
| ES1 | away | 6 | 0 | 8 |
| FR1 | home | 7 | 0 | 1 |
| FR1 | draw | 3 | 0 | 0 |
| FR1 | away | 7 | 0 | 6 |
| IT1 | home | 11 | 0 | 5 |
| IT1 | draw | 2 | 0 | 5 |
| IT1 | away | 2 | 0 | 6 |
| NL1 | home | 7 | 0 | 2 |
| NL1 | draw | 4 | 0 | 4 |
| NL1 | away | 5 | 0 | 8 |
| PT1 | home | 7 | 0 | 0 |
| PT1 | draw | 3 | 0 | 1 |
| PT1 | away | 1 | 0 | 2 |
| TR1 | home | 3 | 0 | 0 |
| TR1 | draw | 0 | 0 | 0 |
| TR1 | away | 2 | 0 | 2 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 29 | 17.2% | 17.2% |
| Total | 20%–30% | 230 | 24.4% | 24.8% |
| Total | 30%–40% | 1 | 30.7% | 0.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 6 | 16.7% | 33.3% |
| DE1 | 20%–30% | 14 | 22.4% | 14.3% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 39 | 24.8% | 30.8% |
| EN2 | 10%–20% | 3 | 18.6% | 33.3% |
| EN2 | 20%–30% | 62 | 24.8% | 25.8% |
| ES1 | 10%–20% | 4 | 17.7% | 0.0% |
| ES1 | 20%–30% | 25 | 24.5% | 28.0% |
| FR1 | 10%–20% | 1 | 19.0% | 0.0% |
| FR1 | 20%–30% | 23 | 24.4% | 13.0% |
| IT1 | 10%–20% | 3 | 17.5% | 0.0% |
| IT1 | 20%–30% | 28 | 24.4% | 25.0% |
| NL1 | 10%–20% | 8 | 16.7% | 25.0% |
| NL1 | 20%–30% | 22 | 22.7% | 27.3% |
| PT1 | 10%–20% | 3 | 16.8% | 0.0% |
| PT1 | 20%–30% | 11 | 25.7% | 36.4% |
| TR1 | 10%–20% | 1 | 16.8% | 0.0% |
| TR1 | 20%–30% | 6 | 24.6% | 0.0% |
