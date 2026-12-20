# Live forecast scorecard

Data cutoff (UTC) **2026-12-20T12:52:17.194216+00:00**.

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

Ledger cutoff (UTC) **2026-12-20T12:51:18.242317+00:00**.
Class order is home, away.
Ledger availability: pending: 216, scored: 681.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 681 | 66.7% [63.0%, 70.1%] | 0.5870 [0.5597, 0.6162] | 0.2034 [0.1914, 0.2163] |
| Total | Always home | 681 | 57.7% [54.0%, 61.4%] | 14.6067 [13.3375, 15.8747] | 0.4229 [0.3862, 0.4596] |
| Total | Expanding league rate | 681 | 54.8% [51.0%, 58.5%] | 0.6961 [0.6834, 0.7082] | 0.2511 [0.2450, 0.2568] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 61 | 65.6% [53.0%, 76.3%] | 0.5680 [0.4651, 0.6723] | 0.1974 [0.1522, 0.2436] |
| ABA | Always home | 61 | 60.7% [48.1%, 71.9%] | 13.5890 [9.0594, 18.1187] | 0.3934 [0.2623, 0.5246] |
| ABA | Expanding league rate | 61 | 60.7% [48.1%, 71.9%] | 0.6768 [0.6280, 0.7297] | 0.2419 [0.2180, 0.2676] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 75 | 64.0% [52.7%, 73.9%] | 0.6152 [0.5413, 0.6877] | 0.2144 [0.1807, 0.2487] |
| ARG_LNB | Always home | 75 | 56.0% [44.7%, 66.7%] | 15.1971 [11.0524, 19.3417] | 0.4400 [0.3200, 0.5600] |
| ARG_LNB | Expanding league rate | 75 | 57.3% [46.1%, 67.9%] | 0.6950 [0.6581, 0.7310] | 0.2508 [0.2326, 0.2686] |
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
| KBL | Model | 70 | 52.9% [41.3%, 64.1%] | 0.6973 [0.6368, 0.7575] | 0.2516 [0.2231, 0.2801] |
| KBL | Always home | 70 | 55.7% [44.1%, 66.8%] | 15.2957 [11.3361, 19.2430] | 0.4429 [0.3282, 0.5571] |
| KBL | Expanding league rate | 70 | 57.1% [45.5%, 68.1%] | 0.6921 [0.6596, 0.7252] | 0.2494 [0.2333, 0.2657] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 73 | 56.2% [44.8%, 67.0%] | 0.6887 [0.6272, 0.7543] | 0.2471 [0.2185, 0.2773] |
| NBA | Always home | 73 | 49.3% [38.2%, 60.5%] | 17.5060 [13.7209, 21.2910] | 0.5068 [0.3973, 0.6164] |
| NBA | Expanding league rate | 73 | 50.7% [39.5%, 61.8%] | 0.6931 [0.6838, 0.7027] | 0.2500 [0.2454, 0.2547] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 13 | 76.9% [49.7%, 91.8%] | 0.5273 [0.4147, 0.6363] | 0.1728 [0.1208, 0.2235] |
| TR_BSL | Always home | 13 | 76.9% [49.7%, 91.8%] | 7.9705 [0.0000, 15.9410] | 0.2308 [0.0000, 0.4615] |
| TR_BSL | Expanding league rate | 13 | 76.9% [49.7%, 91.8%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 34 | 64.7% [47.9%, 78.5%] | 0.5402 [0.4417, 0.6455] | 0.1828 [0.1383, 0.2307] |
| UKR | Always home | 34 | 70.6% [53.8%, 83.2%] | 10.1585 [5.0792, 15.2377] | 0.2941 [0.1471, 0.4412] |
| UKR | Expanding league rate | 34 | 64.7% [47.9%, 78.5%] | 0.6423 [0.5804, 0.7051] | 0.2253 [0.1950, 0.2558] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 229 | 55.1% | 53.7% |
| Total | 60%–70% | 194 | 64.8% | 61.3% |
| Total | 70%–80% | 142 | 75.2% | 73.9% |
| Total | 80%–90% | 80 | 84.7% | 88.8% |
| Total | 90%–100% | 36 | 94.4% | 100.0% |
| ABA | 50%–60% | 12 | 55.4% | 50.0% |
| ABA | 60%–70% | 17 | 64.4% | 47.1% |
| ABA | 70%–80% | 17 | 75.2% | 64.7% |
| ABA | 80%–90% | 11 | 86.5% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 26 | 54.8% | 53.8% |
| ARG_LNB | 60%–70% | 26 | 64.4% | 53.8% |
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
| KBL | 50%–60% | 42 | 55.4% | 45.2% |
| KBL | 60%–70% | 18 | 64.2% | 72.2% |
| KBL | 70%–80% | 9 | 72.3% | 44.4% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 39 | 55.0% | 51.3% |
| NBA | 60%–70% | 23 | 63.7% | 60.9% |
| NBA | 70%–80% | 10 | 74.9% | 60.0% |
| NBA | 80%–90% | 1 | 81.7% | 100.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 8 | 55.2% | 62.5% |
| TR_BSL | 60%–70% | 2 | 68.6% | 100.0% |
| TR_BSL | 70%–80% | 3 | 77.3% | 100.0% |
| TR_BSL | 80%–90% | 0 | — | — |
| TR_BSL | 90%–100% | 0 | — | — |
| UKR | 50%–60% | 11 | 56.1% | 27.3% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 6 | 75.8% | 100.0% |
| UKR | 80%–90% | 4 | 85.0% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 681 | 10.6993 |
| Total | Total MAE | 681 | 13.8897 |
| Total | 80% margin interval coverage | 681 | 82.5% |
| Total | 80% total interval coverage | 681 | 78.6% |
| Total | 80% margin interval mean width | 681 | 36.0516 |
| Total | 80% total interval mean width | 681 | 43.3027 |
| ABA | Margin MAE | 61 | 8.6349 |
| ABA | Total MAE | 61 | 13.6123 |
| ABA | 80% margin interval coverage | 61 | 78.7% |
| ABA | 80% total interval coverage | 61 | 78.7% |
| ABA | 80% margin interval mean width | 61 | 29.0124 |
| ABA | 80% total interval mean width | 61 | 45.4329 |
| ARG_LNB | Margin MAE | 75 | 9.6097 |
| ARG_LNB | Total MAE | 75 | 15.8318 |
| ARG_LNB | 80% margin interval coverage | 75 | 84.0% |
| ARG_LNB | 80% total interval coverage | 75 | 68.0% |
| ARG_LNB | 80% margin interval mean width | 75 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 75 | 39.7370 |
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
| KBL | Margin MAE | 70 | 8.8409 |
| KBL | Total MAE | 70 | 13.0404 |
| KBL | 80% margin interval coverage | 70 | 82.9% |
| KBL | 80% total interval coverage | 70 | 81.4% |
| KBL | 80% margin interval mean width | 70 | 31.8820 |
| KBL | 80% total interval mean width | 70 | 43.9128 |
| NBA | Margin MAE | 73 | 11.8020 |
| NBA | Total MAE | 73 | 13.0396 |
| NBA | 80% margin interval coverage | 73 | 80.8% |
| NBA | 80% total interval coverage | 73 | 84.9% |
| NBA | 80% margin interval mean width | 73 | 37.3549 |
| NBA | 80% total interval mean width | 73 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 13 | 8.8677 |
| TR_BSL | Total MAE | 13 | 14.2750 |
| TR_BSL | 80% margin interval coverage | 13 | 76.9% |
| TR_BSL | 80% total interval coverage | 13 | 76.9% |
| TR_BSL | 80% margin interval mean width | 13 | 30.6580 |
| TR_BSL | 80% total interval mean width | 13 | 42.5972 |
| UKR | Margin MAE | 34 | 11.9188 |
| UKR | Total MAE | 34 | 12.7861 |
| UKR | 80% margin interval coverage | 34 | 79.4% |
| UKR | 80% total interval coverage | 34 | 82.4% |
| UKR | 80% margin interval mean width | 34 | 33.0621 |
| UKR | 80% total interval mean width | 34 | 40.9785 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 681 | 21 | 10 | 11 |
| ABA | 61 | 0 | 0 | 0 |
| ARG_LNB | 75 | 5 | 4 | 1 |
| E | 112 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 145 | 0 | 0 | 0 |
| KBL | 70 | 12 | 5 | 7 |
| NBA | 73 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 13 | 2 | 1 | 1 |
| UKR | 34 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-20T12:52:17.194216+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 63, scored: 482.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 482 | 50.4% [46.0%, 54.9%] | 1.0183 [0.9810, 1.0540] | 0.6098 [0.5833, 0.6350] |
| Total | Always home | 482 | 42.9% [38.6%, 47.4%] | 19.7057 [18.2009, 21.2105] | 1.1411 [1.0539, 1.2282] |
| Total | Expanding league rate | 482 | 39.8% [35.6%, 44.3%] | 1.1141 [1.0881, 1.1419] | 0.6749 [0.6579, 0.6920] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 45 | 55.6% [41.2%, 69.1%] | 0.9866 [0.8445, 1.1351] | 0.5882 [0.4870, 0.6934] |
| DE1 | Always home | 45 | 51.1% [37.0%, 65.0%] | 16.8856 [12.2805, 22.2583] | 0.9778 [0.7111, 1.2889] |
| DE1 | Expanding league rate | 45 | 51.1% [37.0%, 65.0%] | 1.0853 [0.9676, 1.2125] | 0.6524 [0.5781, 0.7278] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 63 | 46.0% [34.3%, 58.2%] | 1.0524 [0.9695, 1.1361] | 0.6338 [0.5738, 0.6940] |
| EN1 | Always home | 63 | 42.9% [31.4%, 55.1%] | 19.7364 [15.3506, 24.1223] | 1.1429 [0.8889, 1.3968] |
| EN1 | Expanding league rate | 63 | 42.9% [31.4%, 55.1%] | 1.0985 [1.0414, 1.1523] | 0.6675 [0.6271, 0.7044] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 112 | 48.2% [39.2%, 57.4%] | 1.0678 [1.0045, 1.1283] | 0.6457 [0.6003, 0.6891] |
| EN2 | Always home | 112 | 44.6% [35.8%, 53.9%] | 19.1197 [16.0359, 22.2035] | 1.1071 [0.9286, 1.2857] |
| EN2 | Expanding league rate | 112 | 44.6% [35.8%, 53.9%] | 1.1013 [1.0518, 1.1504] | 0.6651 [0.6334, 0.6962] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 53 | 50.9% [37.9%, 63.9%] | 0.9855 [0.8680, 1.1104] | 0.5856 [0.5018, 0.6718] |
| ES1 | Always home | 53 | 34.0% [22.7%, 47.4%] | 22.8086 [18.2469, 27.3704] | 1.3208 [1.0566, 1.5849] |
| ES1 | Expanding league rate | 53 | 18.9% [10.6%, 31.4%] | 1.1795 [1.1251, 1.2360] | 0.7240 [0.6880, 0.7609] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 42 | 50.0% [35.5%, 64.5%] | 1.0336 [0.9216, 1.1404] | 0.6232 [0.5427, 0.6989] |
| FR1 | Always home | 42 | 40.5% [27.0%, 55.5%] | 20.5588 [15.6247, 25.4929] | 1.1905 [0.9048, 1.4762] |
| FR1 | Expanding league rate | 42 | 40.5% [27.0%, 55.5%] | 1.0525 [0.9342, 1.2003] | 0.6402 [0.5685, 0.7217] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 56 | 48.2% [35.7%, 61.0%] | 1.0119 [0.9043, 1.1274] | 0.6031 [0.5271, 0.6850] |
| IT1 | Always home | 56 | 44.6% [32.4%, 57.6%] | 19.1197 [14.8023, 24.0538] | 1.1071 [0.8571, 1.3929] |
| IT1 | Expanding league rate | 56 | 37.5% [26.0%, 50.6%] | 1.0926 [1.0373, 1.1522] | 0.6623 [0.6238, 0.7017] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 48 | 50.0% [36.4%, 63.6%] | 1.0296 [0.9035, 1.1595] | 0.6151 [0.5266, 0.7035] |
| NL1 | Always home | 48 | 39.6% [27.0%, 53.7%] | 20.8672 [15.8303, 25.9041] | 1.2083 [0.9167, 1.5000] |
| NL1 | Expanding league rate | 48 | 35.4% [23.4%, 49.6%] | 1.1208 [1.0427, 1.2034] | 0.6797 [0.6278, 0.7334] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 33 | 54.5% [38.0%, 70.2%] | 0.9542 [0.8370, 1.0785] | 0.5661 [0.4830, 0.6557] |
| PT1 | Always home | 33 | 45.5% [29.8%, 62.0%] | 18.8393 [13.6062, 24.0725] | 1.0909 [0.7879, 1.3939] |
| PT1 | Expanding league rate | 33 | 45.5% [29.8%, 62.0%] | 1.1327 [1.0254, 1.2576] | 0.6870 [0.6171, 0.7646] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9100 [0.7642, 1.0627] | 0.5336 [0.4281, 0.6447] |
| TR1 | Always home | 30 | 43.3% [27.4%, 60.8%] | 19.5720 [13.8155, 25.3284] | 1.1333 [0.8000, 1.4667] |
| TR1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.2185 [1.0869, 1.3678] | 0.7257 [0.6566, 0.8009] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 72 | 38.3% | 37.5% |
| Total | 40%–50% | 209 | 44.7% | 46.4% |
| Total | 50%–60% | 123 | 54.4% | 54.5% |
| Total | 60%–70% | 55 | 63.6% | 67.3% |
| Total | 70%–80% | 19 | 73.6% | 63.2% |
| Total | 80%–90% | 4 | 83.0% | 75.0% |
| Total | 90%–100% | 0 | — | — |
| BR1 | 30%–40% | 0 | — | — |
| BR1 | 40%–50% | 0 | — | — |
| BR1 | 50%–60% | 0 | — | — |
| BR1 | 60%–70% | 0 | — | — |
| BR1 | 70%–80% | 0 | — | — |
| BR1 | 80%–90% | 0 | — | — |
| BR1 | 90%–100% | 0 | — | — |
| DE1 | 30%–40% | 2 | 39.1% | 0.0% |
| DE1 | 40%–50% | 14 | 44.3% | 64.3% |
| DE1 | 50%–60% | 15 | 53.6% | 46.7% |
| DE1 | 60%–70% | 11 | 65.2% | 63.6% |
| DE1 | 70%–80% | 1 | 77.8% | 100.0% |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 9 | 38.2% | 22.2% |
| EN1 | 40%–50% | 34 | 45.2% | 47.1% |
| EN1 | 50%–60% | 16 | 55.1% | 62.5% |
| EN1 | 60%–70% | 4 | 60.9% | 25.0% |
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
| ES1 | 30%–40% | 9 | 38.7% | 22.2% |
| ES1 | 40%–50% | 18 | 44.7% | 44.4% |
| ES1 | 50%–60% | 15 | 54.9% | 60.0% |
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
| IT1 | 30%–40% | 9 | 38.5% | 22.2% |
| IT1 | 40%–50% | 19 | 45.0% | 42.1% |
| IT1 | 50%–60% | 18 | 54.4% | 55.6% |
| IT1 | 60%–70% | 8 | 64.3% | 75.0% |
| IT1 | 70%–80% | 2 | 73.7% | 50.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 5 | 39.2% | 60.0% |
| NL1 | 40%–50% | 23 | 44.7% | 39.1% |
| NL1 | 50%–60% | 11 | 54.0% | 54.5% |
| NL1 | 60%–70% | 3 | 62.5% | 100.0% |
| NL1 | 70%–80% | 5 | 72.4% | 40.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 5 | 38.3% | 60.0% |
| PT1 | 40%–50% | 16 | 44.3% | 43.8% |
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
| Total | home | 324 | 67.2% | 207 | 42.9% | 44.3% |
| Total | draw | 0 | 0.0% | 126 | 26.1% | 23.5% |
| Total | away | 158 | 32.8% | 149 | 30.9% | 32.2% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 36 | 80.0% | 23 | 51.1% | 49.1% |
| DE1 | draw | 0 | 0.0% | 9 | 20.0% | 20.9% |
| DE1 | away | 9 | 20.0% | 13 | 28.9% | 30.0% |
| EN1 | home | 44 | 69.8% | 27 | 42.9% | 44.7% |
| EN1 | draw | 0 | 0.0% | 21 | 33.3% | 24.7% |
| EN1 | away | 19 | 30.2% | 15 | 23.8% | 30.6% |
| EN2 | home | 77 | 68.8% | 50 | 44.6% | 43.7% |
| EN2 | draw | 0 | 0.0% | 32 | 28.6% | 24.6% |
| EN2 | away | 35 | 31.2% | 30 | 26.8% | 31.7% |
| ES1 | home | 39 | 73.6% | 18 | 34.0% | 47.1% |
| ES1 | draw | 0 | 0.0% | 15 | 28.3% | 23.3% |
| ES1 | away | 14 | 26.4% | 20 | 37.7% | 29.7% |
| FR1 | home | 29 | 69.0% | 17 | 40.5% | 43.2% |
| FR1 | draw | 0 | 0.0% | 6 | 14.3% | 23.8% |
| FR1 | away | 13 | 31.0% | 19 | 45.2% | 32.9% |
| IT1 | home | 30 | 53.6% | 25 | 44.6% | 41.7% |
| IT1 | draw | 0 | 0.0% | 14 | 25.0% | 23.8% |
| IT1 | away | 26 | 46.4% | 17 | 30.4% | 34.5% |
| NL1 | home | 27 | 56.2% | 19 | 39.6% | 42.6% |
| NL1 | draw | 0 | 0.0% | 11 | 22.9% | 20.9% |
| NL1 | away | 21 | 43.8% | 18 | 37.5% | 36.5% |
| PT1 | home | 22 | 66.7% | 15 | 45.5% | 43.3% |
| PT1 | draw | 0 | 0.0% | 10 | 30.3% | 24.7% |
| PT1 | away | 11 | 33.3% | 8 | 24.2% | 32.0% |
| TR1 | home | 20 | 66.7% | 13 | 43.3% | 43.6% |
| TR1 | draw | 0 | 0.0% | 8 | 26.7% | 22.9% |
| TR1 | away | 10 | 33.3% | 9 | 30.0% | 33.5% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 166 | 0 | 41 |
| Total | draw | 86 | 0 | 40 |
| Total | away | 72 | 0 | 77 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 20 | 0 | 3 |
| DE1 | draw | 8 | 0 | 1 |
| DE1 | away | 8 | 0 | 5 |
| EN1 | home | 22 | 0 | 5 |
| EN1 | draw | 14 | 0 | 7 |
| EN1 | away | 8 | 0 | 7 |
| EN2 | home | 39 | 0 | 11 |
| EN2 | draw | 23 | 0 | 9 |
| EN2 | away | 15 | 0 | 15 |
| ES1 | home | 17 | 0 | 1 |
| ES1 | draw | 12 | 0 | 3 |
| ES1 | away | 10 | 0 | 10 |
| FR1 | home | 13 | 0 | 4 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 11 | 0 | 8 |
| IT1 | home | 16 | 0 | 9 |
| IT1 | draw | 8 | 0 | 6 |
| IT1 | away | 6 | 0 | 11 |
| NL1 | home | 14 | 0 | 5 |
| NL1 | draw | 5 | 0 | 6 |
| NL1 | away | 8 | 0 | 10 |
| PT1 | home | 13 | 0 | 2 |
| PT1 | draw | 6 | 0 | 4 |
| PT1 | away | 3 | 0 | 5 |
| TR1 | home | 12 | 0 | 1 |
| TR1 | draw | 5 | 0 | 3 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 2 | 9.4% | 50.0% |
| Total | 10%–20% | 59 | 17.4% | 20.3% |
| Total | 20%–30% | 417 | 24.4% | 26.9% |
| Total | 30%–40% | 4 | 30.9% | 25.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 13 | 17.0% | 15.4% |
| DE1 | 20%–30% | 30 | 22.6% | 20.0% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 1 | 19.2% | 100.0% |
| EN1 | 20%–30% | 62 | 24.8% | 32.3% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 108 | 24.8% | 27.8% |
| ES1 | 0%–10% | 1 | 9.3% | 0.0% |
| ES1 | 10%–20% | 8 | 16.9% | 12.5% |
| ES1 | 20%–30% | 42 | 24.4% | 31.0% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 39 | 23.9% | 15.4% |
| FR1 | 30%–40% | 1 | 30.7% | 0.0% |
| IT1 | 10%–20% | 6 | 17.6% | 33.3% |
| IT1 | 20%–30% | 50 | 24.5% | 24.0% |
| NL1 | 10%–20% | 13 | 16.9% | 15.4% |
| NL1 | 20%–30% | 35 | 22.4% | 25.7% |
| PT1 | 10%–20% | 5 | 17.2% | 0.0% |
| PT1 | 20%–30% | 28 | 26.1% | 35.7% |
| TR1 | 10%–20% | 7 | 17.8% | 28.6% |
| TR1 | 20%–30% | 23 | 24.5% | 26.1% |
