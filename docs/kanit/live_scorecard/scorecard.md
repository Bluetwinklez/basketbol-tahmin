# Live forecast scorecard

Data cutoff (UTC) **2026-12-06T15:58:30.896059+00:00**.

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

Ledger cutoff (UTC) **2026-12-06T15:57:30.254827+00:00**.
Class order is home, away.
Ledger availability: pending: 154, scored: 450.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 450 | 69.6% [65.2%, 73.6%] | 0.5689 [0.5314, 0.6061] | 0.1957 [0.1796, 0.2118] |
| Total | Always home | 450 | 58.0% [53.4%, 62.5%] | 14.5063 [12.8177, 16.1948] | 0.4200 [0.3711, 0.4689] |
| Total | Expanding league rate | 450 | 53.3% [48.7%, 57.9%] | 0.7025 [0.6865, 0.7195] | 0.2540 [0.2464, 0.2622] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 46 | 69.6% [55.2%, 80.9%] | 0.5490 [0.4277, 0.6834] | 0.1884 [0.1361, 0.2476] |
| ABA | Always home | 46 | 60.9% [46.5%, 73.6%] | 13.5152 [9.0101, 18.0202] | 0.3913 [0.2609, 0.5217] |
| ABA | Expanding league rate | 46 | 60.9% [46.5%, 73.6%] | 0.6759 [0.6237, 0.7328] | 0.2415 [0.2161, 0.2690] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 53 | 66.0% [52.6%, 77.3%] | 0.5962 [0.5199, 0.6799] | 0.2047 [0.1696, 0.2435] |
| ARG_LNB | Always home | 53 | 60.4% [46.9%, 72.4%] | 13.6852 [9.1235, 18.2469] | 0.3962 [0.2642, 0.5283] |
| ARG_LNB | Expanding league rate | 53 | 62.3% [48.8%, 74.1%] | 0.6800 [0.6459, 0.7185] | 0.2434 [0.2266, 0.2624] |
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
| KBL | Model | 48 | 56.2% [42.3%, 69.3%] | 0.6907 [0.6215, 0.7628] | 0.2480 [0.2147, 0.2822] |
| KBL | Always home | 48 | 56.2% [42.3%, 69.3%] | 15.1107 [10.0738, 19.4281] | 0.4375 [0.2917, 0.5625] |
| KBL | Expanding league rate | 48 | 58.3% [44.3%, 71.2%] | 0.6902 [0.6560, 0.7277] | 0.2485 [0.2317, 0.2668] |
| KBL | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 26 | 65.4% [46.2%, 80.6%] | 0.5505 [0.4375, 0.6731] | 0.1875 [0.1363, 0.2442] |
| UKR | Always home | 26 | 65.4% [46.2%, 80.6%] | 11.9557 [5.3137, 18.5978] | 0.3462 [0.1538, 0.5385] |
| UKR | Expanding league rate | 26 | 57.7% [38.9%, 74.5%] | 0.6847 [0.6279, 0.7468] | 0.2458 [0.2179, 0.2764] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 133 | 54.8% | 57.1% |
| Total | 60%–70% | 133 | 64.9% | 63.2% |
| Total | 70%–80% | 95 | 75.5% | 74.7% |
| Total | 80%–90% | 58 | 85.0% | 87.9% |
| Total | 90%–100% | 31 | 94.5% | 100.0% |
| ABA | 50%–60% | 10 | 55.1% | 60.0% |
| ABA | 60%–70% | 12 | 64.3% | 50.0% |
| ABA | 70%–80% | 12 | 76.0% | 66.7% |
| ABA | 80%–90% | 9 | 86.8% | 100.0% |
| ABA | 90%–100% | 3 | 93.2% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 17 | 64.0% | 64.7% |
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
| KBL | 50%–60% | 28 | 54.9% | 50.0% |
| KBL | 60%–70% | 14 | 64.3% | 71.4% |
| KBL | 70%–80% | 6 | 72.4% | 50.0% |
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
| UKR | 50%–60% | 7 | 55.4% | 28.6% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 3 | 74.1% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 450 | 10.7694 |
| Total | Total MAE | 450 | 13.7794 |
| Total | 80% margin interval coverage | 450 | 82.9% |
| Total | 80% total interval coverage | 450 | 78.4% |
| Total | 80% margin interval mean width | 450 | 36.4269 |
| Total | 80% total interval mean width | 450 | 42.8360 |
| ABA | Margin MAE | 46 | 8.9678 |
| ABA | Total MAE | 46 | 14.2898 |
| ABA | 80% margin interval coverage | 46 | 76.1% |
| ABA | 80% total interval coverage | 46 | 73.9% |
| ABA | 80% margin interval mean width | 46 | 28.9955 |
| ABA | 80% total interval mean width | 46 | 45.4321 |
| ARG_LNB | Margin MAE | 53 | 9.1447 |
| ARG_LNB | Total MAE | 53 | 16.5079 |
| ARG_LNB | 80% margin interval coverage | 53 | 84.9% |
| ARG_LNB | 80% total interval coverage | 53 | 64.2% |
| ARG_LNB | 80% margin interval mean width | 53 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 53 | 39.7370 |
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
| KBL | Margin MAE | 48 | 8.1889 |
| KBL | Total MAE | 48 | 13.1313 |
| KBL | 80% margin interval coverage | 48 | 85.4% |
| KBL | 80% total interval coverage | 48 | 79.2% |
| KBL | 80% margin interval mean width | 48 | 31.9186 |
| KBL | 80% total interval mean width | 48 | 43.8765 |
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
| UKR | Margin MAE | 26 | 12.4397 |
| UKR | Total MAE | 26 | 10.7251 |
| UKR | 80% margin interval coverage | 26 | 76.9% |
| UKR | 80% total interval coverage | 26 | 88.5% |
| UKR | 80% margin interval mean width | 26 | 32.9763 |
| UKR | 80% total interval mean width | 26 | 40.8883 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 450 | 13 | 7 | 6 |
| ABA | 46 | 0 | 0 | 0 |
| ARG_LNB | 53 | 5 | 4 | 1 |
| E | 82 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 97 | 0 | 0 | 0 |
| KBL | 48 | 6 | 3 | 3 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 26 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-06T15:58:30.896059+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 122, scored: 311.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 311 | 52.4% [46.9%, 57.9%] | 1.0198 [0.9782, 1.0638] | 0.6095 [0.5804, 0.6401] |
| Total | Always home | 311 | 41.5% [36.1%, 47.0%] | 20.2124 [18.4355, 22.1032] | 1.1704 [1.0675, 1.2799] |
| Total | Expanding league rate | 311 | 40.5% [35.2%, 46.1%] | 1.1166 [1.0815, 1.1535] | 0.6758 [0.6545, 0.6977] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 28 | 60.7% [42.4%, 76.4%] | 0.9791 [0.7764, 1.1710] | 0.5818 [0.4379, 0.7177] |
| DE1 | Always home | 28 | 50.0% [32.6%, 67.4%] | 17.2694 [11.1017, 23.4370] | 1.0000 [0.6429, 1.3571] |
| DE1 | Expanding league rate | 28 | 50.0% [32.6%, 67.4%] | 1.1160 [0.9620, 1.2862] | 0.6715 [0.5809, 0.7683] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 45 | 44.4% [30.9%, 58.8%] | 1.0578 [0.9570, 1.1586] | 0.6364 [0.5634, 0.7071] |
| EN1 | Always home | 45 | 44.4% [30.9%, 58.8%] | 19.1882 [13.8155, 23.7934] | 1.1111 [0.8000, 1.3778] |
| EN1 | Expanding league rate | 45 | 44.4% [30.9%, 58.8%] | 1.0815 [1.0134, 1.1463] | 0.6555 [0.6071, 0.7020] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 75 | 52.0% [40.9%, 62.9%] | 1.0472 [0.9712, 1.1193] | 0.6286 [0.5750, 0.6798] |
| EN2 | Always home | 75 | 46.7% [35.8%, 57.8%] | 18.4207 [14.7250, 22.1048] | 1.0667 [0.8527, 1.2800] |
| EN2 | Expanding league rate | 75 | 46.7% [35.8%, 57.8%] | 1.1015 [1.0362, 1.1651] | 0.6637 [0.6230, 0.7028] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 34 | 52.9% [36.7%, 68.5%] | 0.9895 [0.8466, 1.1334] | 0.5875 [0.4874, 0.6843] |
| ES1 | Always home | 34 | 32.4% [19.1%, 49.2%] | 23.3645 [18.2852, 28.4437] | 1.3529 [1.0588, 1.6471] |
| ES1 | Expanding league rate | 34 | 14.7% [6.4%, 30.1%] | 1.1843 [1.1246, 1.2412] | 0.7297 [0.6916, 0.7674] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 30 | 50.0% [33.2%, 66.8%] | 1.0460 [0.9069, 1.1864] | 0.6319 [0.5317, 0.7310] |
| FR1 | Always home | 30 | 33.3% [19.2%, 51.2%] | 23.0259 [17.2694, 28.7823] | 1.3333 [1.0000, 1.6667] |
| FR1 | Expanding league rate | 30 | 43.3% [27.4%, 60.8%] | 1.0693 [0.9243, 1.2494] | 0.6444 [0.5584, 0.7435] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 36 | 52.8% [37.0%, 68.0%] | 0.9889 [0.8464, 1.1233] | 0.5851 [0.4869, 0.6773] |
| IT1 | Always home | 36 | 47.2% [32.0%, 63.0%] | 18.2288 [12.4723, 23.9853] | 1.0556 [0.7222, 1.3889] |
| IT1 | Expanding league rate | 36 | 36.1% [22.5%, 52.4%] | 1.0863 [1.0282, 1.1474] | 0.6586 [0.6201, 0.6966] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 34 | 50.0% [34.1%, 65.9%] | 1.0671 [0.9153, 1.2203] | 0.6401 [0.5356, 0.7453] |
| NL1 | Always home | 34 | 29.4% [16.8%, 46.2%] | 24.3803 [19.3011, 29.4595] | 1.4118 [1.1176, 1.7059] |
| NL1 | Expanding league rate | 34 | 41.2% [26.4%, 57.8%] | 1.1347 [1.0260, 1.2377] | 0.6861 [0.6132, 0.7545] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 17 | 64.7% [41.3%, 82.7%] | 0.8824 [0.7046, 1.0624] | 0.5170 [0.3870, 0.6481] |
| PT1 | Always home | 17 | 47.1% [26.2%, 69.0%] | 18.2852 [10.1585, 26.4120] | 1.0588 [0.5882, 1.5294] |
| PT1 | Expanding league rate | 17 | 47.1% [26.2%, 69.0%] | 1.1802 [0.9809, 1.3842] | 0.7171 [0.5882, 0.8403] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 12 | 58.3% [32.0%, 80.7%] | 0.9753 [0.7510, 1.2014] | 0.5778 [0.4191, 0.7376] |
| TR1 | Always home | 12 | 33.3% [13.8%, 60.9%] | 23.0259 [14.3192, 31.6605] | 1.3333 [0.8292, 1.8333] |
| TR1 | Expanding league rate | 12 | 33.3% [13.8%, 60.9%] | 1.2189 [1.0567, 1.4312] | 0.7279 [0.6440, 0.8370] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 44 | 38.4% | 43.2% |
| Total | 40%–50% | 142 | 44.8% | 49.3% |
| Total | 50%–60% | 78 | 54.4% | 55.1% |
| Total | 60%–70% | 33 | 63.9% | 69.7% |
| Total | 70%–80% | 11 | 73.2% | 54.5% |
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
| DE1 | 40%–50% | 7 | 45.1% | 85.7% |
| DE1 | 50%–60% | 10 | 53.1% | 60.0% |
| DE1 | 60%–70% | 7 | 66.0% | 57.1% |
| DE1 | 70%–80% | 0 | — | — |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 7 | 38.3% | 28.6% |
| EN1 | 40%–50% | 26 | 45.2% | 42.3% |
| EN1 | 50%–60% | 10 | 55.6% | 60.0% |
| EN1 | 60%–70% | 2 | 60.5% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 16 | 38.0% | 43.8% |
| EN2 | 40%–50% | 38 | 44.7% | 50.0% |
| EN2 | 50%–60% | 16 | 54.4% | 68.8% |
| EN2 | 60%–70% | 4 | 62.3% | 50.0% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 5 | 38.6% | 40.0% |
| ES1 | 40%–50% | 13 | 44.8% | 46.2% |
| ES1 | 50%–60% | 10 | 54.6% | 50.0% |
| ES1 | 60%–70% | 3 | 63.7% | 100.0% |
| ES1 | 70%–80% | 3 | 73.1% | 66.7% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 15 | 45.5% | 46.7% |
| FR1 | 50%–60% | 7 | 54.6% | 42.9% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 3 | 38.6% | 33.3% |
| IT1 | 40%–50% | 13 | 44.9% | 46.2% |
| IT1 | 50%–60% | 14 | 54.7% | 50.0% |
| IT1 | 60%–70% | 5 | 64.0% | 80.0% |
| IT1 | 70%–80% | 1 | 75.9% | 100.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 4 | 39.2% | 75.0% |
| NL1 | 40%–50% | 18 | 44.1% | 44.4% |
| NL1 | 50%–60% | 6 | 54.4% | 50.0% |
| NL1 | 60%–70% | 1 | 63.5% | 100.0% |
| NL1 | 70%–80% | 4 | 71.8% | 25.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 1 | 38.3% | 100.0% |
| PT1 | 40%–50% | 7 | 44.4% | 57.1% |
| PT1 | 50%–60% | 4 | 52.8% | 25.0% |
| PT1 | 60%–70% | 4 | 64.2% | 100.0% |
| PT1 | 70%–80% | 1 | 79.9% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 3 | 38.9% | 33.3% |
| TR1 | 40%–50% | 5 | 44.1% | 60.0% |
| TR1 | 50%–60% | 1 | 52.1% | 100.0% |
| TR1 | 60%–70% | 2 | 62.8% | 50.0% |
| TR1 | 70%–80% | 1 | 72.5% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 204 | 65.6% | 129 | 41.5% | 43.9% |
| Total | draw | 0 | 0.0% | 78 | 25.1% | 23.5% |
| Total | away | 107 | 34.4% | 104 | 33.4% | 32.7% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 24 | 85.7% | 14 | 50.0% | 50.0% |
| DE1 | draw | 0 | 0.0% | 6 | 21.4% | 20.6% |
| DE1 | away | 4 | 14.3% | 8 | 28.6% | 29.4% |
| EN1 | home | 32 | 71.1% | 20 | 44.4% | 44.0% |
| EN1 | draw | 0 | 0.0% | 15 | 33.3% | 24.7% |
| EN1 | away | 13 | 28.9% | 10 | 22.2% | 31.3% |
| EN2 | home | 49 | 65.3% | 35 | 46.7% | 43.0% |
| EN2 | draw | 0 | 0.0% | 19 | 25.3% | 24.7% |
| EN2 | away | 26 | 34.7% | 21 | 28.0% | 32.3% |
| ES1 | home | 23 | 67.6% | 11 | 32.4% | 46.8% |
| ES1 | draw | 0 | 0.0% | 8 | 23.5% | 23.5% |
| ES1 | away | 11 | 32.4% | 15 | 44.1% | 29.7% |
| FR1 | home | 23 | 76.7% | 10 | 33.3% | 44.6% |
| FR1 | draw | 0 | 0.0% | 5 | 16.7% | 23.8% |
| FR1 | away | 7 | 23.3% | 15 | 50.0% | 31.6% |
| IT1 | home | 16 | 44.4% | 17 | 47.2% | 40.2% |
| IT1 | draw | 0 | 0.0% | 8 | 22.2% | 23.6% |
| IT1 | away | 20 | 55.6% | 11 | 30.6% | 36.2% |
| NL1 | home | 17 | 50.0% | 10 | 29.4% | 41.1% |
| NL1 | draw | 0 | 0.0% | 9 | 26.5% | 20.9% |
| NL1 | away | 17 | 50.0% | 15 | 44.1% | 37.9% |
| PT1 | home | 12 | 70.6% | 8 | 47.1% | 45.3% |
| PT1 | draw | 0 | 0.0% | 5 | 29.4% | 23.9% |
| PT1 | away | 5 | 29.4% | 4 | 23.5% | 30.8% |
| TR1 | home | 8 | 66.7% | 4 | 33.3% | 40.7% |
| TR1 | draw | 0 | 0.0% | 3 | 25.0% | 23.4% |
| TR1 | away | 4 | 33.3% | 5 | 41.7% | 35.9% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 106 | 0 | 23 |
| Total | draw | 51 | 0 | 27 |
| Total | away | 47 | 0 | 57 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 14 | 0 | 0 |
| DE1 | draw | 5 | 0 | 1 |
| DE1 | away | 5 | 0 | 3 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 10 | 0 | 5 |
| EN1 | away | 6 | 0 | 4 |
| EN2 | home | 27 | 0 | 8 |
| EN2 | draw | 13 | 0 | 6 |
| EN2 | away | 9 | 0 | 12 |
| ES1 | home | 10 | 0 | 1 |
| ES1 | draw | 6 | 0 | 2 |
| ES1 | away | 7 | 0 | 8 |
| FR1 | home | 9 | 0 | 1 |
| FR1 | draw | 5 | 0 | 0 |
| FR1 | away | 9 | 0 | 6 |
| IT1 | home | 11 | 0 | 6 |
| IT1 | draw | 2 | 0 | 6 |
| IT1 | away | 3 | 0 | 8 |
| NL1 | home | 7 | 0 | 3 |
| NL1 | draw | 5 | 0 | 4 |
| NL1 | away | 5 | 0 | 10 |
| PT1 | home | 8 | 0 | 0 |
| PT1 | draw | 3 | 0 | 2 |
| PT1 | away | 1 | 0 | 3 |
| TR1 | home | 4 | 0 | 0 |
| TR1 | draw | 2 | 0 | 1 |
| TR1 | away | 2 | 0 | 3 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 38 | 17.4% | 18.4% |
| Total | 20%–30% | 270 | 24.3% | 25.6% |
| Total | 30%–40% | 2 | 30.6% | 50.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 8 | 16.7% | 25.0% |
| DE1 | 20%–30% | 18 | 22.4% | 16.7% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 45 | 24.7% | 33.3% |
| EN2 | 10%–20% | 3 | 18.6% | 33.3% |
| EN2 | 20%–30% | 72 | 24.9% | 25.0% |
| ES1 | 10%–20% | 5 | 17.2% | 0.0% |
| ES1 | 20%–30% | 28 | 24.4% | 25.0% |
| ES1 | 30%–40% | 1 | 30.5% | 100.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 28 | 24.1% | 17.9% |
| IT1 | 10%–20% | 4 | 17.9% | 25.0% |
| IT1 | 20%–30% | 32 | 24.3% | 21.9% |
| NL1 | 10%–20% | 10 | 16.8% | 20.0% |
| NL1 | 20%–30% | 24 | 22.7% | 29.2% |
| PT1 | 10%–20% | 4 | 17.4% | 0.0% |
| PT1 | 20%–30% | 13 | 25.9% | 38.5% |
| TR1 | 10%–20% | 2 | 17.9% | 50.0% |
| TR1 | 20%–30% | 10 | 24.5% | 20.0% |
