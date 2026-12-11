# Live forecast scorecard

Data cutoff (UTC) **2026-12-11T23:56:10.063122+00:00**.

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

Ledger cutoff (UTC) **2026-12-11T23:54:57.076617+00:00**.
Class order is home, away.
Ledger availability: pending: 217, scored: 514.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 514 | 68.1% [63.9%, 72.0%] | 0.5738 [0.5401, 0.6092] | 0.1978 [0.1832, 0.2131] |
| Total | Always home | 514 | 58.0% [53.7%, 62.2%] | 14.5143 [13.1032, 16.0599] | 0.4202 [0.3794, 0.4650] |
| Total | Expanding league rate | 514 | 53.9% [49.6%, 58.2%] | 0.7009 [0.6863, 0.7164] | 0.2533 [0.2464, 0.2606] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 51 | 70.6% [57.0%, 81.3%] | 0.5350 [0.4189, 0.6474] | 0.1816 [0.1319, 0.2313] |
| ABA | Always home | 51 | 62.7% [49.0%, 74.7%] | 12.8674 [8.1268, 17.6080] | 0.3725 [0.2353, 0.5098] |
| ABA | Expanding league rate | 51 | 62.7% [49.0%, 74.7%] | 0.6673 [0.6162, 0.7215] | 0.2372 [0.2121, 0.2636] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 58 | 63.8% [50.9%, 74.9%] | 0.6093 [0.5309, 0.6906] | 0.2116 [0.1756, 0.2494] |
| ARG_LNB | Always home | 58 | 58.6% [45.8%, 70.4%] | 14.2919 [10.1234, 18.4604] | 0.4138 [0.2931, 0.5345] |
| ARG_LNB | Expanding league rate | 58 | 60.3% [47.5%, 71.9%] | 0.6857 [0.6505, 0.7237] | 0.2462 [0.2290, 0.2650] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 92 | 58.7% [48.5%, 68.2%] | 0.6452 [0.5659, 0.7294] | 0.2296 [0.1944, 0.2668] |
| E | Always home | 92 | 55.4% [45.3%, 65.2%] | 15.3923 [12.0135, 18.7711] | 0.4457 [0.3478, 0.5435] |
| E | Expanding league rate | 92 | 55.4% [45.3%, 65.2%] | 0.6947 [0.6767, 0.7136] | 0.2507 [0.2418, 0.2600] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 121 | 71.1% [62.4%, 78.4%] | 0.5685 [0.5030, 0.6402] | 0.1935 [0.1648, 0.2249] |
| FEC | Always home | 121 | 59.5% [50.6%, 67.8%] | 13.9868 [11.1323, 16.8412] | 0.4050 [0.3223, 0.4876] |
| FEC | Expanding league rate | 121 | 58.7% [49.8%, 67.1%] | 0.7036 [0.6568, 0.7533] | 0.2532 [0.2320, 0.2751] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 53 | 56.6% [43.3%, 69.0%] | 0.6801 [0.6165, 0.7481] | 0.2432 [0.2131, 0.2758] |
| KBL | Always home | 53 | 58.5% [45.1%, 70.7%] | 14.3369 [9.7751, 18.8986] | 0.4151 [0.2830, 0.5472] |
| KBL | Expanding league rate | 53 | 60.4% [46.9%, 72.4%] | 0.6820 [0.6484, 0.7175] | 0.2444 [0.2280, 0.2620] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 13 | 38.5% [17.7%, 64.5%] | 0.7868 [0.6743, 0.8981] | 0.2950 [0.2405, 0.3481] |
| NBA | Always home | 13 | 46.2% [23.2%, 70.9%] | 18.5978 [10.6273, 26.5683] | 0.5385 [0.3077, 0.7692] |
| NBA | Expanding league rate | 13 | 46.2% [23.2%, 70.9%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 28 | 64.3% [45.8%, 79.3%] | 0.5501 [0.4424, 0.6610] | 0.1874 [0.1392, 0.2372] |
| UKR | Always home | 28 | 67.9% [49.3%, 82.1%] | 11.1017 [4.9341, 17.2694] | 0.3214 [0.1429, 0.5000] |
| UKR | Expanding league rate | 28 | 60.7% [42.4%, 76.4%] | 0.6677 [0.6081, 0.7287] | 0.2375 [0.2084, 0.2674] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 158 | 54.8% | 53.2% |
| Total | 60%–70% | 147 | 64.9% | 62.6% |
| Total | 70%–80% | 110 | 75.3% | 75.5% |
| Total | 80%–90% | 67 | 84.8% | 88.1% |
| Total | 90%–100% | 32 | 94.4% | 100.0% |
| ABA | 50%–60% | 11 | 55.2% | 54.5% |
| ABA | 60%–70% | 13 | 64.4% | 53.8% |
| ABA | 70%–80% | 14 | 75.8% | 71.4% |
| ABA | 80%–90% | 10 | 86.5% | 100.0% |
| ABA | 90%–100% | 3 | 93.2% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 19 | 64.1% | 57.9% |
| ARG_LNB | 70%–80% | 18 | 75.4% | 83.3% |
| ARG_LNB | 80%–90% | 2 | 85.3% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 25 | 55.1% | 48.0% |
| E | 60%–70% | 27 | 65.4% | 40.7% |
| E | 70%–80% | 27 | 75.2% | 74.1% |
| E | 80%–90% | 11 | 83.8% | 81.8% |
| E | 90%–100% | 2 | 94.5% | 100.0% |
| ECW | 50%–60% | 21 | 54.7% | 81.0% |
| ECW | 60%–70% | 18 | 64.9% | 83.3% |
| ECW | 70%–80% | 14 | 76.1% | 78.6% |
| ECW | 80%–90% | 24 | 85.0% | 83.3% |
| ECW | 90%–100% | 21 | 95.1% | 100.0% |
| FEC | 50%–60% | 35 | 54.5% | 57.1% |
| FEC | 60%–70% | 39 | 65.4% | 69.2% |
| FEC | 70%–80% | 26 | 75.8% | 76.9% |
| FEC | 80%–90% | 16 | 83.9% | 87.5% |
| FEC | 90%–100% | 5 | 93.3% | 100.0% |
| KBL | 50%–60% | 31 | 55.1% | 48.4% |
| KBL | 60%–70% | 15 | 64.1% | 73.3% |
| KBL | 70%–80% | 6 | 72.4% | 50.0% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 8 | 54.5% | 37.5% |
| NBA | 60%–70% | 4 | 62.9% | 50.0% |
| NBA | 70%–80% | 1 | 70.3% | 0.0% |
| NBA | 80%–90% | 0 | — | — |
| NBA | 90%–100% | 0 | — | — |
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
| UKR | 50%–60% | 8 | 55.6% | 25.0% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 4 | 74.8% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 514 | 10.8381 |
| Total | Total MAE | 514 | 13.7994 |
| Total | 80% margin interval coverage | 514 | 83.1% |
| Total | 80% total interval coverage | 514 | 78.4% |
| Total | 80% margin interval mean width | 514 | 36.4275 |
| Total | 80% total interval mean width | 514 | 42.8752 |
| ABA | Margin MAE | 51 | 8.5907 |
| ABA | Total MAE | 51 | 14.3585 |
| ABA | 80% margin interval coverage | 51 | 78.4% |
| ABA | 80% total interval coverage | 51 | 74.5% |
| ABA | 80% margin interval mean width | 51 | 29.0023 |
| ABA | 80% total interval mean width | 51 | 45.4324 |
| ARG_LNB | Margin MAE | 58 | 9.5996 |
| ARG_LNB | Total MAE | 58 | 15.8738 |
| ARG_LNB | 80% margin interval coverage | 58 | 84.5% |
| ARG_LNB | 80% total interval coverage | 58 | 67.2% |
| ARG_LNB | 80% margin interval mean width | 58 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 58 | 39.7370 |
| E | Margin MAE | 92 | 10.2775 |
| E | Total MAE | 92 | 16.2505 |
| E | 80% margin interval coverage | 92 | 79.3% |
| E | 80% total interval coverage | 92 | 77.2% |
| E | 80% margin interval mean width | 92 | 29.7505 |
| E | 80% total interval mean width | 92 | 45.9507 |
| ECW | Margin MAE | 98 | 13.1501 |
| ECW | Total MAE | 98 | 12.8026 |
| ECW | 80% margin interval coverage | 98 | 81.6% |
| ECW | 80% total interval coverage | 98 | 84.7% |
| ECW | 80% margin interval mean width | 98 | 45.1193 |
| ECW | 80% total interval mean width | 98 | 44.1885 |
| FEC | Margin MAE | 121 | 11.1377 |
| FEC | Total MAE | 121 | 12.7443 |
| FEC | 80% margin interval coverage | 121 | 89.3% |
| FEC | 80% total interval coverage | 121 | 76.9% |
| FEC | 80% margin interval mean width | 121 | 42.3996 |
| FEC | 80% total interval mean width | 121 | 39.3057 |
| KBL | Margin MAE | 53 | 8.3978 |
| KBL | Total MAE | 53 | 12.4659 |
| KBL | 80% margin interval coverage | 53 | 84.9% |
| KBL | 80% total interval coverage | 53 | 81.1% |
| KBL | 80% margin interval mean width | 53 | 31.9076 |
| KBL | 80% total interval mean width | 53 | 43.8874 |
| NBA | Margin MAE | 13 | 16.3892 |
| NBA | Total MAE | 13 | 14.0371 |
| NBA | 80% margin interval coverage | 13 | 76.9% |
| NBA | 80% total interval coverage | 13 | 84.6% |
| NBA | 80% margin interval mean width | 13 | 37.3549 |
| NBA | 80% total interval mean width | 13 | 48.4967 |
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
| UKR | Margin MAE | 28 | 11.9935 |
| UKR | Total MAE | 28 | 10.8919 |
| UKR | 80% margin interval coverage | 28 | 78.6% |
| UKR | 80% total interval coverage | 28 | 89.3% |
| UKR | 80% margin interval mean width | 28 | 33.0023 |
| UKR | 80% total interval mean width | 28 | 40.9157 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 514 | 15 | 8 | 7 |
| ABA | 51 | 0 | 0 | 0 |
| ARG_LNB | 58 | 5 | 4 | 1 |
| E | 92 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 121 | 0 | 0 | 0 |
| KBL | 53 | 8 | 4 | 4 |
| NBA | 13 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 28 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-11T23:56:10.063122+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 97, scored: 356.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 356 | 50.8% [45.7%, 56.0%] | 1.0249 [0.9835, 1.0670] | 0.6135 [0.5844, 0.6435] |
| Total | Always home | 356 | 41.9% [36.8%, 47.0%] | 20.0829 [18.4336, 21.7323] | 1.1629 [1.0674, 1.2584] |
| Total | Expanding league rate | 356 | 39.6% [34.7%, 44.8%] | 1.1217 [1.0897, 1.1535] | 0.6790 [0.6594, 0.6983] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9681 [0.7892, 1.1602] | 0.5745 [0.4480, 0.7088] |
| DE1 | Always home | 30 | 50.0% [33.2%, 66.8%] | 17.2694 [11.5129, 23.0259] | 1.0000 [0.6667, 1.3333] |
| DE1 | Expanding league rate | 30 | 50.0% [33.2%, 66.8%] | 1.1154 [0.9567, 1.2742] | 0.6718 [0.5731, 0.7671] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 48 | 41.7% [28.8%, 55.7%] | 1.0742 [0.9793, 1.1650] | 0.6484 [0.5803, 0.7131] |
| EN1 | Always home | 48 | 41.7% [28.8%, 55.7%] | 20.1476 [15.1107, 24.4650] | 1.1667 [0.8750, 1.4167] |
| EN1 | Expanding league rate | 48 | 41.7% [28.8%, 55.7%] | 1.0970 [1.0293, 1.1582] | 0.6662 [0.6187, 0.7085] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 88 | 47.7% [37.6%, 58.0%] | 1.0770 [1.0077, 1.1467] | 0.6514 [0.6017, 0.7015] |
| EN2 | Always home | 88 | 43.2% [33.3%, 53.6%] | 19.6243 [16.0919, 23.1567] | 1.1364 [0.9318, 1.3409] |
| EN2 | Expanding league rate | 88 | 43.2% [33.3%, 53.6%] | 1.1157 [1.0546, 1.1716] | 0.6743 [0.6357, 0.7096] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 39 | 51.3% [36.2%, 66.1%] | 1.0030 [0.8765, 1.1374] | 0.5972 [0.5076, 0.6893] |
| ES1 | Always home | 39 | 33.3% [20.6%, 49.0%] | 23.0259 [17.7122, 28.3395] | 1.3333 [1.0256, 1.6410] |
| ES1 | Expanding league rate | 39 | 17.9% [9.0%, 32.7%] | 1.1681 [1.1042, 1.2347] | 0.7181 [0.6757, 0.7615] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 33 | 54.5% [38.0%, 70.2%] | 1.0157 [0.8880, 1.1451] | 0.6100 [0.5183, 0.7009] |
| FR1 | Always home | 33 | 36.4% [22.2%, 53.4%] | 21.9792 [16.7461, 27.2124] | 1.2727 [0.9697, 1.5758] |
| FR1 | Expanding league rate | 33 | 42.4% [27.2%, 59.2%] | 1.0559 [0.9092, 1.2212] | 0.6392 [0.5524, 0.7302] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 41 | 51.2% [36.5%, 65.7%] | 0.9850 [0.8625, 1.1175] | 0.5821 [0.4964, 0.6737] |
| IT1 | Always home | 41 | 48.8% [34.3%, 63.5%] | 17.6906 [12.6361, 22.7450] | 1.0244 [0.7317, 1.3171] |
| IT1 | Expanding league rate | 41 | 39.0% [25.7%, 54.3%] | 1.0791 [1.0190, 1.1424] | 0.6523 [0.6128, 0.6928] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 37 | 51.4% [35.9%, 66.6%] | 1.0514 [0.8974, 1.2119] | 0.6295 [0.5260, 0.7363] |
| NL1 | Always home | 37 | 35.1% [21.8%, 51.2%] | 22.4035 [16.8026, 27.0709] | 1.2973 [0.9730, 1.5676] |
| NL1 | Expanding league rate | 37 | 37.8% [24.1%, 53.9%] | 1.1233 [1.0233, 1.2275] | 0.6801 [0.6137, 0.7474] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 22 | 59.1% [38.7%, 76.7%] | 0.9314 [0.7698, 1.0902] | 0.5499 [0.4338, 0.6644] |
| PT1 | Always home | 22 | 50.0% [30.7%, 69.3%] | 17.2694 [10.9896, 23.5492] | 1.0000 [0.6364, 1.3636] |
| PT1 | Expanding league rate | 22 | 50.0% [30.7%, 69.3%] | 1.1449 [0.9997, 1.3095] | 0.6939 [0.5993, 0.7929] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 18 | 55.6% [33.7%, 75.4%] | 0.9495 [0.7431, 1.1487] | 0.5591 [0.4094, 0.7059] |
| TR1 | Always home | 18 | 38.9% [20.3%, 61.4%] | 21.1070 [13.4317, 28.7823] | 1.2222 [0.7778, 1.6667] |
| TR1 | Expanding league rate | 18 | 33.3% [16.3%, 56.3%] | 1.3124 [1.1036, 1.5537] | 0.7759 [0.6721, 0.8955] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 51 | 38.3% | 39.2% |
| Total | 40%–50% | 161 | 44.8% | 47.2% |
| Total | 50%–60% | 90 | 54.5% | 54.4% |
| Total | 60%–70% | 40 | 64.0% | 70.0% |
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
| DE1 | 40%–50% | 8 | 44.7% | 75.0% |
| DE1 | 50%–60% | 11 | 53.3% | 63.6% |
| DE1 | 60%–70% | 7 | 66.0% | 57.1% |
| DE1 | 70%–80% | 0 | — | — |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 7 | 38.3% | 28.6% |
| EN1 | 40%–50% | 28 | 45.2% | 39.3% |
| EN1 | 50%–60% | 11 | 55.1% | 54.5% |
| EN1 | 60%–70% | 2 | 60.5% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 20 | 38.0% | 40.0% |
| EN2 | 40%–50% | 42 | 44.7% | 47.6% |
| EN2 | 50%–60% | 19 | 54.5% | 63.2% |
| EN2 | 60%–70% | 6 | 62.8% | 33.3% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 6 | 38.3% | 33.3% |
| ES1 | 40%–50% | 15 | 44.9% | 46.7% |
| ES1 | 50%–60% | 12 | 54.9% | 50.0% |
| ES1 | 60%–70% | 3 | 63.7% | 100.0% |
| ES1 | 70%–80% | 3 | 73.1% | 66.7% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 17 | 45.6% | 52.9% |
| FR1 | 50%–60% | 8 | 54.5% | 50.0% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 4 | 38.8% | 25.0% |
| IT1 | 40%–50% | 15 | 44.9% | 40.0% |
| IT1 | 50%–60% | 15 | 54.9% | 53.3% |
| IT1 | 60%–70% | 6 | 64.2% | 83.3% |
| IT1 | 70%–80% | 1 | 75.9% | 100.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 4 | 39.2% | 75.0% |
| NL1 | 40%–50% | 18 | 44.1% | 44.4% |
| NL1 | 50%–60% | 8 | 54.1% | 50.0% |
| NL1 | 60%–70% | 2 | 62.6% | 100.0% |
| NL1 | 70%–80% | 4 | 71.8% | 25.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 2 | 38.4% | 50.0% |
| PT1 | 40%–50% | 11 | 43.9% | 54.5% |
| PT1 | 50%–60% | 4 | 52.8% | 25.0% |
| PT1 | 60%–70% | 4 | 64.2% | 100.0% |
| PT1 | 70%–80% | 1 | 79.9% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 3 | 38.9% | 33.3% |
| TR1 | 40%–50% | 7 | 43.5% | 42.9% |
| TR1 | 50%–60% | 2 | 54.9% | 50.0% |
| TR1 | 60%–70% | 5 | 64.1% | 80.0% |
| TR1 | 70%–80% | 1 | 72.5% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 236 | 66.3% | 149 | 41.9% | 44.0% |
| Total | draw | 0 | 0.0% | 94 | 26.4% | 23.6% |
| Total | away | 120 | 33.7% | 113 | 31.7% | 32.5% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 24 | 80.0% | 15 | 50.0% | 48.5% |
| DE1 | draw | 0 | 0.0% | 6 | 20.0% | 20.8% |
| DE1 | away | 6 | 20.0% | 9 | 30.0% | 30.7% |
| EN1 | home | 34 | 70.8% | 20 | 41.7% | 43.7% |
| EN1 | draw | 0 | 0.0% | 17 | 35.4% | 24.8% |
| EN1 | away | 14 | 29.2% | 11 | 22.9% | 31.5% |
| EN2 | home | 59 | 67.0% | 38 | 43.2% | 43.6% |
| EN2 | draw | 0 | 0.0% | 25 | 28.4% | 24.6% |
| EN2 | away | 29 | 33.0% | 25 | 28.4% | 31.8% |
| ES1 | home | 27 | 69.2% | 13 | 33.3% | 46.4% |
| ES1 | draw | 0 | 0.0% | 9 | 23.1% | 23.7% |
| ES1 | away | 12 | 30.8% | 17 | 43.6% | 29.9% |
| FR1 | home | 25 | 75.8% | 12 | 36.4% | 44.3% |
| FR1 | draw | 0 | 0.0% | 5 | 15.2% | 23.7% |
| FR1 | away | 8 | 24.2% | 16 | 48.5% | 32.0% |
| IT1 | home | 20 | 48.8% | 20 | 48.8% | 41.3% |
| IT1 | draw | 0 | 0.0% | 10 | 24.4% | 23.7% |
| IT1 | away | 21 | 51.2% | 11 | 26.8% | 35.0% |
| NL1 | home | 19 | 51.4% | 13 | 35.1% | 41.5% |
| NL1 | draw | 0 | 0.0% | 9 | 24.3% | 20.9% |
| NL1 | away | 18 | 48.6% | 15 | 40.5% | 37.6% |
| PT1 | home | 15 | 68.2% | 11 | 50.0% | 43.6% |
| PT1 | draw | 0 | 0.0% | 7 | 31.8% | 24.6% |
| PT1 | away | 7 | 31.8% | 4 | 18.2% | 31.9% |
| TR1 | home | 13 | 72.2% | 7 | 38.9% | 45.2% |
| TR1 | draw | 0 | 0.0% | 6 | 33.3% | 23.0% |
| TR1 | away | 5 | 27.8% | 5 | 27.8% | 31.8% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 121 | 0 | 28 |
| Total | draw | 62 | 0 | 32 |
| Total | away | 53 | 0 | 60 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 14 | 0 | 1 |
| DE1 | draw | 5 | 0 | 1 |
| DE1 | away | 5 | 0 | 4 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 11 | 0 | 6 |
| EN1 | away | 7 | 0 | 4 |
| EN2 | home | 29 | 0 | 9 |
| EN2 | draw | 18 | 0 | 7 |
| EN2 | away | 12 | 0 | 13 |
| ES1 | home | 12 | 0 | 1 |
| ES1 | draw | 6 | 0 | 3 |
| ES1 | away | 9 | 0 | 8 |
| FR1 | home | 11 | 0 | 1 |
| FR1 | draw | 5 | 0 | 0 |
| FR1 | away | 9 | 0 | 7 |
| IT1 | home | 13 | 0 | 7 |
| IT1 | draw | 4 | 0 | 6 |
| IT1 | away | 3 | 0 | 8 |
| NL1 | home | 9 | 0 | 4 |
| NL1 | draw | 5 | 0 | 4 |
| NL1 | away | 5 | 0 | 10 |
| PT1 | home | 10 | 0 | 1 |
| PT1 | draw | 4 | 0 | 3 |
| PT1 | away | 1 | 0 | 3 |
| TR1 | home | 7 | 0 | 0 |
| TR1 | draw | 4 | 0 | 2 |
| TR1 | away | 2 | 0 | 3 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 43 | 17.5% | 18.6% |
| Total | 20%–30% | 309 | 24.4% | 27.2% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 8 | 16.7% | 25.0% |
| DE1 | 20%–30% | 20 | 22.6% | 15.0% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 48 | 24.8% | 35.4% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 84 | 24.9% | 27.4% |
| ES1 | 10%–20% | 5 | 17.2% | 0.0% |
| ES1 | 20%–30% | 32 | 24.3% | 25.0% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 31 | 24.0% | 16.1% |
| IT1 | 10%–20% | 4 | 17.9% | 25.0% |
| IT1 | 20%–30% | 37 | 24.3% | 24.3% |
| NL1 | 10%–20% | 11 | 17.0% | 18.2% |
| NL1 | 20%–30% | 26 | 22.5% | 26.9% |
| PT1 | 10%–20% | 4 | 17.4% | 0.0% |
| PT1 | 20%–30% | 18 | 26.2% | 38.9% |
| TR1 | 10%–20% | 5 | 18.4% | 20.0% |
| TR1 | 20%–30% | 13 | 24.8% | 38.5% |
