# Live forecast scorecard

Data cutoff (UTC) **2026-12-21T16:03:39.049915+00:00**.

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

Ledger cutoff (UTC) **2026-12-21T16:02:53.690725+00:00**.
Class order is home, away.
Ledger availability: pending: 222, scored: 704.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 704 | 67.5% [63.9%, 70.8%] | 0.5833 [0.5557, 0.6106] | 0.2016 [0.1898, 0.2136] |
| Total | Always home | 704 | 57.7% [54.0%, 61.3%] | 14.6201 [13.3445, 15.7976] | 0.4233 [0.3864, 0.4574] |
| Total | Expanding league rate | 704 | 54.8% [51.1%, 58.5%] | 0.6959 [0.6826, 0.7094] | 0.2510 [0.2447, 0.2573] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 65 | 66.2% [54.0%, 76.5%] | 0.5551 [0.4522, 0.6584] | 0.1925 [0.1476, 0.2387] |
| ABA | Always home | 65 | 58.5% [46.3%, 69.6%] | 14.3469 [10.6140, 18.5978] | 0.4154 [0.3073, 0.5385] |
| ABA | Expanding league rate | 65 | 58.5% [46.3%, 69.6%] | 0.6870 [0.6390, 0.7378] | 0.2469 [0.2235, 0.2717] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 77 | 64.9% [53.8%, 74.7%] | 0.6101 [0.5411, 0.6790] | 0.2119 [0.1792, 0.2441] |
| ARG_LNB | Always home | 77 | 57.1% [46.0%, 67.6%] | 14.8023 [11.2139, 18.8393] | 0.4286 [0.3247, 0.5455] |
| ARG_LNB | Expanding league rate | 77 | 58.4% [47.3%, 68.8%] | 0.6923 [0.6588, 0.7274] | 0.2495 [0.2330, 0.2669] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 112 | 58.9% [49.7%, 67.6%] | 0.6532 [0.5729, 0.7347] | 0.2317 [0.1966, 0.2669] |
| E | Always home | 112 | 54.5% [45.2%, 63.4%] | 15.7275 [12.3353, 18.8113] | 0.4554 [0.3571, 0.5446] |
| E | Expanding league rate | 112 | 54.5% [45.2%, 63.4%] | 0.6949 [0.6790, 0.7107] | 0.2508 [0.2429, 0.2587] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 145 | 73.1% [65.4%, 79.7%] | 0.5452 [0.4888, 0.6084] | 0.1840 [0.1594, 0.2112] |
| FEC | Always home | 145 | 62.8% [54.7%, 70.2%] | 12.8627 [10.2425, 15.4829] | 0.3724 [0.2966, 0.4483] |
| FEC | Expanding league rate | 145 | 62.1% [54.0%, 69.6%] | 0.6852 [0.6452, 0.7284] | 0.2444 [0.2258, 0.2639] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 71 | 53.5% [42.0%, 64.6%] | 0.6963 [0.6359, 0.7578] | 0.2511 [0.2224, 0.2796] |
| KBL | Always home | 71 | 54.9% [43.4%, 66.0%] | 15.5668 [11.6629, 19.4585] | 0.4507 [0.3377, 0.5634] |
| KBL | Expanding league rate | 71 | 56.3% [44.8%, 67.3%] | 0.6951 [0.6627, 0.7271] | 0.2509 [0.2350, 0.2667] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 83 | 60.2% [49.5%, 70.1%] | 0.6750 [0.6171, 0.7353] | 0.2405 [0.2134, 0.2683] |
| NBA | Always home | 83 | 49.4% [38.9%, 59.9%] | 17.4775 [13.7323, 20.8065] | 0.5060 [0.3976, 0.6024] |
| NBA | Expanding league rate | 83 | 50.6% [40.1%, 61.1%] | 0.6953 [0.6843, 0.7069] | 0.2511 [0.2456, 0.2568] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 16 | 81.2% [57.0%, 93.4%] | 0.5138 [0.4297, 0.6054] | 0.1657 [0.1269, 0.2091] |
| TR_BSL | Always home | 16 | 75.0% [50.5%, 89.8%] | 8.6347 [2.1587, 17.2694] | 0.2500 [0.0625, 0.5000] |
| TR_BSL | Expanding league rate | 16 | 75.0% [50.5%, 89.8%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 37 | 67.6% [51.5%, 80.4%] | 0.5193 [0.4236, 0.6158] | 0.1730 [0.1296, 0.2168] |
| UKR | Always home | 37 | 73.0% [57.0%, 84.6%] | 9.3348 [4.6674, 14.0022] | 0.2703 [0.1351, 0.4054] |
| UKR | Expanding league rate | 37 | 67.6% [51.5%, 80.4%] | 0.6231 [0.5609, 0.6846] | 0.2160 [0.1858, 0.2459] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 236 | 55.1% | 55.1% |
| Total | 60%–70% | 202 | 64.8% | 61.9% |
| Total | 70%–80% | 146 | 75.1% | 74.7% |
| Total | 80%–90% | 84 | 84.8% | 89.3% |
| Total | 90%–100% | 36 | 94.4% | 100.0% |
| ABA | 50%–60% | 12 | 55.4% | 50.0% |
| ABA | 60%–70% | 18 | 64.4% | 44.4% |
| ABA | 70%–80% | 17 | 75.2% | 64.7% |
| ABA | 80%–90% | 14 | 86.8% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 26 | 54.8% | 53.8% |
| ARG_LNB | 60%–70% | 28 | 64.5% | 57.1% |
| ARG_LNB | 70%–80% | 20 | 75.3% | 85.0% |
| ARG_LNB | 80%–90% | 3 | 84.4% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 29 | 55.0% | 48.3% |
| E | 60%–70% | 32 | 65.4% | 43.8% |
| E | 70%–80% | 34 | 75.0% | 70.6% |
| E | 80%–90% | 15 | 84.2% | 80.0% |
| E | 90%–100% | 2 | 94.5% | 100.0% |
| ECW | 50%–60% | 21 | 54.7% | 81.0% |
| ECW | 60%–70% | 18 | 64.9% | 83.3% |
| ECW | 70%–80% | 14 | 76.1% | 78.6% |
| ECW | 80%–90% | 24 | 85.0% | 83.3% |
| ECW | 90%–100% | 21 | 95.1% | 100.0% |
| FEC | 50%–60% | 41 | 54.8% | 61.0% |
| FEC | 60%–70% | 46 | 65.2% | 67.4% |
| FEC | 70%–80% | 29 | 75.5% | 79.3% |
| FEC | 80%–90% | 21 | 84.1% | 90.5% |
| FEC | 90%–100% | 8 | 93.8% | 100.0% |
| KBL | 50%–60% | 43 | 55.3% | 46.5% |
| KBL | 60%–70% | 18 | 64.2% | 72.2% |
| KBL | 70%–80% | 9 | 72.3% | 44.4% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 44 | 55.0% | 56.8% |
| NBA | 60%–70% | 27 | 63.9% | 63.0% |
| NBA | 70%–80% | 11 | 74.5% | 63.6% |
| NBA | 80%–90% | 1 | 81.7% | 100.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 9 | 55.4% | 66.7% |
| TR_BSL | 60%–70% | 3 | 66.9% | 100.0% |
| TR_BSL | 70%–80% | 4 | 75.5% | 100.0% |
| TR_BSL | 80%–90% | 0 | — | — |
| TR_BSL | 90%–100% | 0 | — | — |
| UKR | 50%–60% | 11 | 56.1% | 27.3% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 8 | 74.9% | 100.0% |
| UKR | 80%–90% | 5 | 84.5% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 704 | 10.5294 |
| Total | Total MAE | 704 | 13.8389 |
| Total | 80% margin interval coverage | 704 | 83.1% |
| Total | 80% total interval coverage | 704 | 78.7% |
| Total | 80% margin interval mean width | 704 | 35.9782 |
| Total | 80% total interval mean width | 704 | 43.3678 |
| ABA | Margin MAE | 65 | 8.4345 |
| ABA | Total MAE | 65 | 13.2164 |
| ABA | 80% margin interval coverage | 65 | 80.0% |
| ABA | 80% total interval coverage | 65 | 80.0% |
| ABA | 80% margin interval mean width | 65 | 29.0156 |
| ABA | 80% total interval mean width | 65 | 45.4331 |
| ARG_LNB | Margin MAE | 77 | 9.4738 |
| ARG_LNB | Total MAE | 77 | 15.6010 |
| ARG_LNB | 80% margin interval coverage | 77 | 84.4% |
| ARG_LNB | 80% total interval coverage | 77 | 68.8% |
| ARG_LNB | 80% margin interval mean width | 77 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 77 | 39.7370 |
| E | Margin MAE | 112 | 10.2329 |
| E | Total MAE | 112 | 16.2877 |
| E | 80% margin interval coverage | 112 | 77.7% |
| E | 80% total interval coverage | 112 | 75.9% |
| E | 80% margin interval mean width | 112 | 29.7505 |
| E | 80% total interval mean width | 112 | 45.9507 |
| ECW | Margin MAE | 98 | 13.1501 |
| ECW | Total MAE | 98 | 12.8026 |
| ECW | 80% margin interval coverage | 98 | 81.6% |
| ECW | 80% total interval coverage | 98 | 84.7% |
| ECW | 80% margin interval mean width | 98 | 45.1193 |
| ECW | 80% total interval mean width | 98 | 44.1885 |
| FEC | Margin MAE | 145 | 11.0555 |
| FEC | Total MAE | 145 | 12.9468 |
| FEC | 80% margin interval coverage | 145 | 89.7% |
| FEC | 80% total interval coverage | 145 | 76.6% |
| FEC | 80% margin interval mean width | 145 | 42.3996 |
| FEC | 80% total interval mean width | 145 | 39.3057 |
| KBL | Margin MAE | 71 | 8.7495 |
| KBL | Total MAE | 71 | 13.0328 |
| KBL | 80% margin interval coverage | 71 | 83.1% |
| KBL | 80% total interval coverage | 71 | 81.7% |
| KBL | 80% margin interval mean width | 71 | 31.8808 |
| KBL | 80% total interval mean width | 71 | 43.9139 |
| NBA | Margin MAE | 83 | 11.1023 |
| NBA | Total MAE | 83 | 13.0398 |
| NBA | 80% margin interval coverage | 83 | 83.1% |
| NBA | 80% total interval coverage | 83 | 85.5% |
| NBA | 80% margin interval mean width | 83 | 37.3549 |
| NBA | 80% total interval mean width | 83 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 16 | 7.6327 |
| TR_BSL | Total MAE | 16 | 14.9660 |
| TR_BSL | 80% margin interval coverage | 16 | 81.2% |
| TR_BSL | 80% total interval coverage | 16 | 68.8% |
| TR_BSL | 80% margin interval mean width | 16 | 30.6580 |
| TR_BSL | 80% total interval mean width | 16 | 42.5972 |
| UKR | Margin MAE | 37 | 11.6831 |
| UKR | Total MAE | 37 | 12.9460 |
| UKR | 80% margin interval coverage | 37 | 81.1% |
| UKR | 80% total interval coverage | 37 | 81.1% |
| UKR | 80% margin interval mean width | 37 | 33.0847 |
| UKR | 80% total interval mean width | 37 | 41.0022 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 704 | 21 | 10 | 11 |
| ABA | 65 | 0 | 0 | 0 |
| ARG_LNB | 77 | 5 | 4 | 1 |
| E | 112 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 145 | 0 | 0 | 0 |
| KBL | 71 | 12 | 5 | 7 |
| NBA | 83 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 16 | 2 | 1 | 1 |
| UKR | 37 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-21T16:03:39.049915+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 40, scored: 505.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 505 | 50.9% [46.5%, 55.2%] | 1.0149 [0.9791, 1.0484] | 0.6075 [0.5822, 0.6313] |
| Total | Always home | 505 | 42.8% [38.5%, 47.1%] | 19.7658 [18.2611, 21.1353] | 1.1446 [1.0574, 1.2239] |
| Total | Expanding league rate | 505 | 39.8% [35.6%, 44.1%] | 1.1118 [1.0859, 1.1377] | 0.6737 [0.6576, 0.6894] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 48 | 58.3% [44.3%, 71.2%] | 0.9773 [0.8445, 1.1190] | 0.5818 [0.4881, 0.6827] |
| DE1 | Always home | 48 | 52.1% [38.3%, 65.5%] | 16.5498 [12.2325, 21.5867] | 0.9583 [0.7083, 1.2500] |
| DE1 | Expanding league rate | 48 | 52.1% [38.3%, 65.5%] | 1.0719 [0.9649, 1.1957] | 0.6440 [0.5754, 0.7175] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 67 | 47.8% [36.3%, 59.5%] | 1.0337 [0.9514, 1.1167] | 0.6203 [0.5615, 0.6792] |
| EN1 | Always home | 67 | 44.8% [33.5%, 56.6%] | 19.0737 [14.9496, 23.1977] | 1.1045 [0.8657, 1.3433] |
| EN1 | Expanding league rate | 67 | 44.8% [33.5%, 56.6%] | 1.0911 [1.0394, 1.1445] | 0.6627 [0.6267, 0.6994] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 112 | 48.2% [39.2%, 57.4%] | 1.0678 [1.0045, 1.1283] | 0.6457 [0.6003, 0.6891] |
| EN2 | Always home | 112 | 44.6% [35.8%, 53.9%] | 19.1197 [16.0359, 22.2035] | 1.1071 [0.9286, 1.2857] |
| EN2 | Expanding league rate | 112 | 44.6% [35.8%, 53.9%] | 1.1013 [1.0518, 1.1504] | 0.6651 [0.6334, 0.6962] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 57 | 54.4% [41.6%, 66.6%] | 0.9714 [0.8621, 1.0855] | 0.5756 [0.4995, 0.6545] |
| ES1 | Always home | 57 | 35.1% [24.0%, 48.1%] | 22.4199 [18.1783, 26.6615] | 1.2982 [1.0526, 1.5439] |
| ES1 | Expanding league rate | 57 | 21.1% [12.5%, 33.3%] | 1.1706 [1.1169, 1.2224] | 0.7178 [0.6822, 0.7518] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 42 | 50.0% [35.5%, 64.5%] | 1.0336 [0.9216, 1.1404] | 0.6232 [0.5427, 0.6989] |
| FR1 | Always home | 42 | 40.5% [27.0%, 55.5%] | 20.5588 [15.6247, 25.4929] | 1.1905 [0.9048, 1.4762] |
| FR1 | Expanding league rate | 42 | 40.5% [27.0%, 55.5%] | 1.0525 [0.9342, 1.2003] | 0.6402 [0.5685, 0.7217] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 61 | 49.2% [37.1%, 61.4%] | 1.0152 [0.9123, 1.1267] | 0.6056 [0.5324, 0.6830] |
| IT1 | Always home | 61 | 42.6% [31.0%, 55.1%] | 19.8173 [15.2877, 24.3470] | 1.1475 [0.8852, 1.4098] |
| IT1 | Expanding league rate | 61 | 36.1% [25.2%, 48.6%] | 1.1014 [1.0446, 1.1582] | 0.6688 [0.6306, 0.7077] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 52 | 48.1% [35.1%, 61.3%] | 1.0244 [0.9106, 1.1483] | 0.6129 [0.5340, 0.6991] |
| NL1 | Always home | 52 | 38.5% [26.5%, 52.0%] | 21.2546 [16.6052, 25.9041] | 1.2308 [0.9615, 1.5000] |
| NL1 | Expanding league rate | 52 | 34.6% [23.2%, 48.2%] | 1.1179 [1.0424, 1.1960] | 0.6779 [0.6278, 0.7297] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 36 | 50.0% [34.5%, 65.5%] | 0.9859 [0.8675, 1.1081] | 0.5876 [0.5034, 0.6739] |
| PT1 | Always home | 36 | 41.7% [27.1%, 57.8%] | 20.1476 [14.3912, 25.9041] | 1.1667 [0.8333, 1.5000] |
| PT1 | Expanding league rate | 36 | 41.7% [27.1%, 57.8%] | 1.1326 [1.0340, 1.2492] | 0.6882 [0.6231, 0.7605] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9100 [0.7642, 1.0627] | 0.5336 [0.4281, 0.6447] |
| TR1 | Always home | 30 | 43.3% [27.4%, 60.8%] | 19.5720 [13.8155, 25.3284] | 1.1333 [0.8000, 1.4667] |
| TR1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.2185 [1.0869, 1.3678] | 0.7257 [0.6566, 0.8009] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 78 | 38.4% | 38.5% |
| Total | 40%–50% | 221 | 44.8% | 47.1% |
| Total | 50%–60% | 125 | 54.4% | 54.4% |
| Total | 60%–70% | 57 | 63.7% | 68.4% |
| Total | 70%–80% | 20 | 73.9% | 65.0% |
| Total | 80%–90% | 4 | 83.0% | 75.0% |
| Total | 90%–100% | 0 | — | — |
| BR1 | 30%–40% | 0 | — | — |
| BR1 | 40%–50% | 0 | — | — |
| BR1 | 50%–60% | 0 | — | — |
| BR1 | 60%–70% | 0 | — | — |
| BR1 | 70%–80% | 0 | — | — |
| BR1 | 80%–90% | 0 | — | — |
| BR1 | 90%–100% | 0 | — | — |
| DE1 | 30%–40% | 3 | 39.4% | 33.3% |
| DE1 | 40%–50% | 16 | 44.4% | 68.8% |
| DE1 | 50%–60% | 15 | 53.6% | 46.7% |
| DE1 | 60%–70% | 11 | 65.2% | 63.6% |
| DE1 | 70%–80% | 1 | 77.8% | 100.0% |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 9 | 38.2% | 22.2% |
| EN1 | 40%–50% | 36 | 45.2% | 47.2% |
| EN1 | 50%–60% | 16 | 55.1% | 62.5% |
| EN1 | 60%–70% | 6 | 62.8% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 25 | 38.1% | 48.0% |
| EN2 | 40%–50% | 51 | 44.8% | 45.1% |
| EN2 | 50%–60% | 27 | 54.3% | 55.6% |
| EN2 | 60%–70% | 8 | 62.2% | 50.0% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 10 | 38.4% | 30.0% |
| ES1 | 40%–50% | 20 | 44.8% | 50.0% |
| ES1 | 50%–60% | 16 | 54.9% | 62.5% |
| ES1 | 60%–70% | 5 | 63.4% | 60.0% |
| ES1 | 70%–80% | 5 | 73.7% | 80.0% |
| ES1 | 80%–90% | 1 | 84.1% | 100.0% |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 4 | 37.1% | 50.0% |
| FR1 | 40%–50% | 22 | 44.8% | 50.0% |
| FR1 | 50%–60% | 11 | 54.7% | 45.5% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 11 | 38.5% | 27.3% |
| IT1 | 40%–50% | 22 | 44.8% | 45.5% |
| IT1 | 50%–60% | 18 | 54.4% | 55.6% |
| IT1 | 60%–70% | 8 | 64.3% | 75.0% |
| IT1 | 70%–80% | 2 | 73.7% | 50.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 6 | 39.3% | 50.0% |
| NL1 | 40%–50% | 24 | 44.6% | 37.5% |
| NL1 | 50%–60% | 12 | 54.4% | 50.0% |
| NL1 | 60%–70% | 3 | 62.5% | 100.0% |
| NL1 | 70%–80% | 6 | 73.5% | 50.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 6 | 38.5% | 50.0% |
| PT1 | 40%–50% | 18 | 44.5% | 38.9% |
| PT1 | 50%–60% | 5 | 52.6% | 20.0% |
| PT1 | 60%–70% | 5 | 63.7% | 100.0% |
| PT1 | 70%–80% | 2 | 77.0% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 4 | 39.1% | 25.0% |
| TR1 | 40%–50% | 12 | 44.1% | 50.0% |
| TR1 | 50%–60% | 5 | 54.6% | 80.0% |
| TR1 | 60%–70% | 6 | 63.6% | 83.3% |
| TR1 | 70%–80% | 3 | 72.9% | 66.7% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 341 | 67.5% | 216 | 42.8% | 44.2% |
| Total | draw | 0 | 0.0% | 132 | 26.1% | 23.5% |
| Total | away | 164 | 32.5% | 157 | 31.1% | 32.2% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 38 | 79.2% | 25 | 52.1% | 48.7% |
| DE1 | draw | 0 | 0.0% | 9 | 18.8% | 21.1% |
| DE1 | away | 10 | 20.8% | 14 | 29.2% | 30.2% |
| EN1 | home | 48 | 71.6% | 30 | 44.8% | 45.3% |
| EN1 | draw | 0 | 0.0% | 22 | 32.8% | 24.6% |
| EN1 | away | 19 | 28.4% | 15 | 22.4% | 30.1% |
| EN2 | home | 77 | 68.8% | 50 | 44.6% | 43.7% |
| EN2 | draw | 0 | 0.0% | 32 | 28.6% | 24.6% |
| EN2 | away | 35 | 31.2% | 30 | 26.8% | 31.7% |
| ES1 | home | 41 | 71.9% | 20 | 35.1% | 46.2% |
| ES1 | draw | 0 | 0.0% | 15 | 26.3% | 23.4% |
| ES1 | away | 16 | 28.1% | 22 | 38.6% | 30.4% |
| FR1 | home | 29 | 69.0% | 17 | 40.5% | 43.2% |
| FR1 | draw | 0 | 0.0% | 6 | 14.3% | 23.8% |
| FR1 | away | 13 | 31.0% | 19 | 45.2% | 32.9% |
| IT1 | home | 33 | 54.1% | 26 | 42.6% | 41.5% |
| IT1 | draw | 0 | 0.0% | 15 | 24.6% | 24.0% |
| IT1 | away | 28 | 45.9% | 20 | 32.8% | 34.5% |
| NL1 | home | 30 | 57.7% | 20 | 38.5% | 42.8% |
| NL1 | draw | 0 | 0.0% | 12 | 23.1% | 20.8% |
| NL1 | away | 22 | 42.3% | 20 | 38.5% | 36.4% |
| PT1 | home | 25 | 69.4% | 15 | 41.7% | 43.3% |
| PT1 | draw | 0 | 0.0% | 13 | 36.1% | 24.9% |
| PT1 | away | 11 | 30.6% | 8 | 22.2% | 31.8% |
| TR1 | home | 20 | 66.7% | 13 | 43.3% | 43.6% |
| TR1 | draw | 0 | 0.0% | 8 | 26.7% | 22.9% |
| TR1 | away | 10 | 33.3% | 9 | 30.0% | 33.5% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 175 | 0 | 41 |
| Total | draw | 91 | 0 | 41 |
| Total | away | 75 | 0 | 82 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 22 | 0 | 3 |
| DE1 | draw | 8 | 0 | 1 |
| DE1 | away | 8 | 0 | 6 |
| EN1 | home | 25 | 0 | 5 |
| EN1 | draw | 15 | 0 | 7 |
| EN1 | away | 8 | 0 | 7 |
| EN2 | home | 39 | 0 | 11 |
| EN2 | draw | 23 | 0 | 9 |
| EN2 | away | 15 | 0 | 15 |
| ES1 | home | 19 | 0 | 1 |
| ES1 | draw | 12 | 0 | 3 |
| ES1 | away | 10 | 0 | 12 |
| FR1 | home | 13 | 0 | 4 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 11 | 0 | 8 |
| IT1 | home | 17 | 0 | 9 |
| IT1 | draw | 9 | 0 | 6 |
| IT1 | away | 7 | 0 | 13 |
| NL1 | home | 15 | 0 | 5 |
| NL1 | draw | 5 | 0 | 7 |
| NL1 | away | 10 | 0 | 10 |
| PT1 | home | 13 | 0 | 2 |
| PT1 | draw | 9 | 0 | 4 |
| PT1 | away | 3 | 0 | 5 |
| TR1 | home | 12 | 0 | 1 |
| TR1 | draw | 5 | 0 | 3 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 2 | 9.4% | 50.0% |
| Total | 10%–20% | 62 | 17.4% | 19.4% |
| Total | 20%–30% | 437 | 24.4% | 27.0% |
| Total | 30%–40% | 4 | 30.9% | 25.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 13 | 17.0% | 15.4% |
| DE1 | 20%–30% | 33 | 22.7% | 18.2% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 3 | 19.2% | 33.3% |
| EN1 | 20%–30% | 64 | 24.8% | 32.8% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 108 | 24.8% | 27.8% |
| ES1 | 0%–10% | 1 | 9.3% | 0.0% |
| ES1 | 10%–20% | 8 | 16.9% | 12.5% |
| ES1 | 20%–30% | 46 | 24.5% | 28.3% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 39 | 23.9% | 15.4% |
| FR1 | 30%–40% | 1 | 30.7% | 0.0% |
| IT1 | 10%–20% | 6 | 17.6% | 33.3% |
| IT1 | 20%–30% | 55 | 24.7% | 23.6% |
| NL1 | 10%–20% | 14 | 16.6% | 14.3% |
| NL1 | 20%–30% | 38 | 22.3% | 26.3% |
| PT1 | 10%–20% | 5 | 17.2% | 0.0% |
| PT1 | 20%–30% | 31 | 26.1% | 41.9% |
| TR1 | 10%–20% | 7 | 17.8% | 28.6% |
| TR1 | 20%–30% | 23 | 24.5% | 26.1% |
