# Live forecast scorecard

Data cutoff (UTC) **2026-12-13T22:10:17.289695+00:00**.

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

Ledger cutoff (UTC) **2026-12-13T22:09:31.395894+00:00**.
Class order is home, away.
Ledger availability: pending: 237, scored: 538.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 538 | 66.7% [62.6%, 70.6%] | 0.5782 [0.5485, 0.6113] | 0.1999 [0.1869, 0.2145] |
| Total | Always home | 538 | 57.2% [53.0%, 61.4%] | 14.7656 [13.3533, 16.1138] | 0.4275 [0.3866, 0.4665] |
| Total | Expanding league rate | 538 | 53.3% [49.1%, 57.5%] | 0.7018 [0.6857, 0.7163] | 0.2538 [0.2462, 0.2606] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 53 | 71.7% [58.4%, 82.0%] | 0.5238 [0.4151, 0.6405] | 0.1766 [0.1294, 0.2279] |
| ABA | Always home | 53 | 62.3% [48.8%, 74.1%] | 13.0335 [9.1235, 17.5952] | 0.3774 [0.2642, 0.5094] |
| ABA | Expanding league rate | 53 | 62.3% [48.8%, 74.1%] | 0.6692 [0.6196, 0.7219] | 0.2382 [0.2138, 0.2639] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 63 | 61.9% [49.6%, 72.9%] | 0.6167 [0.5387, 0.6992] | 0.2154 [0.1797, 0.2532] |
| ARG_LNB | Always home | 63 | 55.6% [43.3%, 67.2%] | 15.3506 [11.5129, 19.7364] | 0.4444 [0.3333, 0.5714] |
| ARG_LNB | Expanding league rate | 63 | 57.1% [44.9%, 68.6%] | 0.6974 [0.6610, 0.7372] | 0.2520 [0.2340, 0.2716] |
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
| KBL | Model | 59 | 54.2% [41.7%, 66.3%] | 0.6797 [0.6146, 0.7457] | 0.2434 [0.2127, 0.2748] |
| KBL | Always home | 59 | 59.3% [46.6%, 70.9%] | 14.0497 [9.9519, 18.7329] | 0.4068 [0.2881, 0.5424] |
| KBL | Expanding league rate | 59 | 61.0% [48.3%, 72.4%] | 0.6799 [0.6491, 0.7129] | 0.2434 [0.2282, 0.2597] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 22 | 36.4% [19.7%, 57.0%] | 0.7559 [0.6689, 0.8422] | 0.2807 [0.2388, 0.3222] |
| NBA | Always home | 22 | 40.9% [23.3%, 61.3%] | 20.4093 [14.0903, 26.6891] | 0.5909 [0.4080, 0.7727] |
| NBA | Expanding league rate | 22 | 40.9% [23.3%, 61.3%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 30 | 60.0% [42.3%, 75.4%] | 0.5703 [0.4665, 0.6786] | 0.1968 [0.1503, 0.2462] |
| UKR | Always home | 30 | 66.7% [48.8%, 80.8%] | 11.5129 [5.7565, 17.2694] | 0.3333 [0.1667, 0.5000] |
| UKR | Expanding league rate | 30 | 60.0% [42.3%, 75.4%] | 0.6727 [0.6106, 0.7400] | 0.2399 [0.2097, 0.2727] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 171 | 54.9% | 49.7% |
| Total | 60%–70% | 153 | 64.9% | 62.1% |
| Total | 70%–80% | 113 | 75.3% | 76.1% |
| Total | 80%–90% | 69 | 84.8% | 88.4% |
| Total | 90%–100% | 32 | 94.4% | 100.0% |
| ABA | 50%–60% | 11 | 55.2% | 54.5% |
| ABA | 60%–70% | 13 | 64.4% | 53.8% |
| ABA | 70%–80% | 15 | 75.5% | 73.3% |
| ABA | 80%–90% | 11 | 86.5% | 100.0% |
| ABA | 90%–100% | 3 | 93.2% | 100.0% |
| ARG_LNB | 50%–60% | 20 | 54.5% | 45.0% |
| ARG_LNB | 60%–70% | 22 | 64.2% | 54.5% |
| ARG_LNB | 70%–80% | 18 | 75.4% | 83.3% |
| ARG_LNB | 80%–90% | 3 | 84.4% | 100.0% |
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
| KBL | 50%–60% | 35 | 55.3% | 42.9% |
| KBL | 60%–70% | 16 | 64.5% | 75.0% |
| KBL | 70%–80% | 7 | 72.5% | 57.1% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 14 | 54.4% | 28.6% |
| NBA | 60%–70% | 6 | 63.3% | 50.0% |
| NBA | 70%–80% | 2 | 71.4% | 50.0% |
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
| UKR | 50%–60% | 10 | 55.9% | 20.0% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 4 | 74.8% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 538 | 10.8804 |
| Total | Total MAE | 538 | 13.9806 |
| Total | 80% margin interval coverage | 538 | 82.7% |
| Total | 80% total interval coverage | 538 | 77.9% |
| Total | 80% margin interval mean width | 538 | 36.3112 |
| Total | 80% total interval mean width | 538 | 42.9561 |
| ABA | Margin MAE | 53 | 8.3902 |
| ABA | Total MAE | 53 | 14.0855 |
| ABA | 80% margin interval coverage | 53 | 79.2% |
| ABA | 80% total interval coverage | 53 | 75.5% |
| ABA | 80% margin interval mean width | 53 | 29.0046 |
| ABA | 80% total interval mean width | 53 | 45.4326 |
| ARG_LNB | Margin MAE | 63 | 9.7325 |
| ARG_LNB | Total MAE | 63 | 16.3349 |
| ARG_LNB | 80% margin interval coverage | 63 | 84.1% |
| ARG_LNB | 80% total interval coverage | 63 | 65.1% |
| ARG_LNB | 80% margin interval mean width | 63 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 63 | 39.7370 |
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
| KBL | Margin MAE | 59 | 8.6611 |
| KBL | Total MAE | 59 | 12.6750 |
| KBL | 80% margin interval coverage | 59 | 83.1% |
| KBL | 80% total interval coverage | 59 | 81.4% |
| KBL | 80% margin interval mean width | 59 | 31.8969 |
| KBL | 80% total interval mean width | 59 | 43.8980 |
| NBA | Margin MAE | 22 | 15.1519 |
| NBA | Total MAE | 22 | 16.9374 |
| NBA | 80% margin interval coverage | 22 | 77.3% |
| NBA | 80% total interval coverage | 22 | 72.7% |
| NBA | 80% margin interval mean width | 22 | 37.3549 |
| NBA | 80% total interval mean width | 22 | 48.4967 |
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
| UKR | Margin MAE | 30 | 12.3188 |
| UKR | Total MAE | 30 | 11.1235 |
| UKR | 80% margin interval coverage | 30 | 76.7% |
| UKR | 80% total interval coverage | 30 | 90.0% |
| UKR | 80% margin interval mean width | 30 | 33.0249 |
| UKR | 80% total interval mean width | 30 | 40.9394 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 538 | 17 | 8 | 9 |
| ABA | 53 | 0 | 0 | 0 |
| ARG_LNB | 63 | 5 | 4 | 1 |
| E | 92 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 121 | 0 | 0 | 0 |
| KBL | 59 | 10 | 4 | 6 |
| NBA | 22 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 30 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-13T22:10:17.289695+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 119, scored: 402.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 402 | 50.5% [45.6%, 55.4%] | 1.0246 [0.9869, 1.0609] | 0.6136 [0.5866, 0.6395] |
| Total | Always home | 402 | 41.3% [36.6%, 46.2%] | 20.2765 [18.7300, 21.9111] | 1.1741 [1.0846, 1.2688] |
| Total | Expanding league rate | 402 | 38.8% [34.2%, 43.7%] | 1.1205 [1.0895, 1.1508] | 0.6787 [0.6598, 0.6972] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 36 | 55.6% [39.6%, 70.5%] | 0.9841 [0.8177, 1.1515] | 0.5852 [0.4670, 0.7059] |
| DE1 | Always home | 36 | 50.0% [34.5%, 65.5%] | 17.2694 [11.5129, 23.0259] | 1.0000 [0.6667, 1.3333] |
| DE1 | Expanding league rate | 36 | 50.0% [34.5%, 65.5%] | 1.1010 [0.9714, 1.2440] | 0.6631 [0.5815, 0.7466] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 52 | 42.3% [29.9%, 55.8%] | 1.0833 [0.9920, 1.1739] | 0.6555 [0.5900, 0.7190] |
| EN1 | Always home | 52 | 38.5% [26.5%, 52.0%] | 21.2546 [16.6052, 25.9041] | 1.2308 [0.9615, 1.5000] |
| EN1 | Expanding league rate | 52 | 38.5% [26.5%, 52.0%] | 1.1147 [1.0520, 1.1787] | 0.6786 [0.6343, 0.7226] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 99 | 49.5% [39.9%, 59.2%] | 1.0675 [1.0012, 1.1290] | 0.6449 [0.5973, 0.6886] |
| EN2 | Always home | 99 | 44.4% [35.0%, 54.3%] | 19.1882 [16.0483, 22.3281] | 1.1111 [0.9293, 1.2929] |
| EN2 | Expanding league rate | 99 | 44.4% [35.0%, 54.3%] | 1.1051 [1.0494, 1.1589] | 0.6675 [0.6311, 0.7020] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 44 | 50.0% [35.8%, 64.2%] | 1.0087 [0.8840, 1.1366] | 0.6007 [0.5129, 0.6905] |
| ES1 | Always home | 44 | 31.8% [20.0%, 46.6%] | 23.5492 [18.8393, 28.2590] | 1.3636 [1.0909, 1.6364] |
| ES1 | Expanding league rate | 44 | 18.2% [9.5%, 32.0%] | 1.1764 [1.1140, 1.2370] | 0.7225 [0.6808, 0.7616] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 39 | 51.3% [36.2%, 66.1%] | 1.0355 [0.9200, 1.1626] | 0.6240 [0.5400, 0.7150] |
| FR1 | Always home | 39 | 38.5% [24.9%, 54.1%] | 21.2546 [15.9410, 26.5683] | 1.2308 [0.9231, 1.5385] |
| FR1 | Expanding league rate | 39 | 41.0% [27.1%, 56.6%] | 1.0599 [0.9285, 1.2088] | 0.6431 [0.5669, 0.7262] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 45 | 51.1% [37.0%, 65.0%] | 0.9792 [0.8564, 1.1063] | 0.5788 [0.4922, 0.6677] |
| IT1 | Always home | 45 | 46.7% [32.9%, 60.9%] | 18.4207 [13.8155, 23.0259] | 1.0667 [0.8000, 1.3333] |
| IT1 | Expanding league rate | 45 | 37.8% [25.1%, 52.4%] | 1.0852 [1.0254, 1.1451] | 0.6570 [0.6167, 0.6959] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 40 | 52.5% [37.5%, 67.1%] | 1.0341 [0.8976, 1.1744] | 0.6179 [0.5226, 0.7112] |
| NL1 | Always home | 40 | 37.5% [24.2%, 53.0%] | 21.5867 [16.4059, 26.7676] | 1.2500 [0.9500, 1.5500] |
| NL1 | Expanding league rate | 40 | 37.5% [24.2%, 53.0%] | 1.1202 [1.0294, 1.2161] | 0.6785 [0.6179, 0.7424] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 26 | 53.8% [35.5%, 71.2%] | 0.9619 [0.8193, 1.0977] | 0.5714 [0.4703, 0.6700] |
| PT1 | Always home | 26 | 46.2% [28.8%, 64.5%] | 18.5978 [11.9557, 25.2399] | 1.0769 [0.6923, 1.4615] |
| PT1 | Expanding league rate | 26 | 46.2% [28.8%, 64.5%] | 1.1524 [1.0221, 1.2921] | 0.6994 [0.6133, 0.7881] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 21 | 57.1% [36.5%, 75.5%] | 0.9160 [0.7360, 1.0883] | 0.5364 [0.4069, 0.6613] |
| TR1 | Always home | 21 | 33.3% [17.2%, 54.6%] | 23.0259 [14.8023, 29.6047] | 1.3333 [0.8571, 1.7143] |
| TR1 | Expanding league rate | 21 | 28.6% [13.8%, 50.0%] | 1.2737 [1.0949, 1.4606] | 0.7551 [0.6665, 0.8493] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 58 | 38.4% | 39.7% |
| Total | 40%–50% | 181 | 44.7% | 46.4% |
| Total | 50%–60% | 102 | 54.4% | 53.9% |
| Total | 60%–70% | 45 | 63.9% | 68.9% |
| Total | 70%–80% | 13 | 73.7% | 61.5% |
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
| DE1 | 40%–50% | 10 | 44.5% | 60.0% |
| DE1 | 50%–60% | 13 | 53.3% | 53.8% |
| DE1 | 60%–70% | 9 | 65.9% | 66.7% |
| DE1 | 70%–80% | 0 | — | — |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 7 | 38.3% | 28.6% |
| EN1 | 40%–50% | 31 | 45.1% | 41.9% |
| EN1 | 50%–60% | 11 | 55.1% | 54.5% |
| EN1 | 60%–70% | 3 | 61.1% | 33.3% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 24 | 38.1% | 45.8% |
| EN2 | 40%–50% | 44 | 44.9% | 47.7% |
| EN2 | 50%–60% | 23 | 54.6% | 60.9% |
| EN2 | 60%–70% | 7 | 62.6% | 42.9% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 7 | 38.5% | 28.6% |
| ES1 | 40%–50% | 16 | 44.8% | 43.8% |
| ES1 | 50%–60% | 13 | 55.0% | 53.8% |
| ES1 | 60%–70% | 4 | 63.3% | 75.0% |
| ES1 | 70%–80% | 4 | 74.4% | 75.0% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 20 | 45.1% | 50.0% |
| FR1 | 50%–60% | 11 | 54.7% | 45.5% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 5 | 38.5% | 20.0% |
| IT1 | 40%–50% | 17 | 45.1% | 41.2% |
| IT1 | 50%–60% | 16 | 54.7% | 56.2% |
| IT1 | 60%–70% | 6 | 64.2% | 83.3% |
| IT1 | 70%–80% | 1 | 75.9% | 100.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 5 | 39.2% | 60.0% |
| NL1 | 40%–50% | 19 | 44.0% | 47.4% |
| NL1 | 50%–60% | 9 | 54.1% | 55.6% |
| NL1 | 60%–70% | 2 | 62.6% | 100.0% |
| NL1 | 70%–80% | 4 | 71.8% | 25.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 2 | 38.4% | 50.0% |
| PT1 | 40%–50% | 15 | 44.5% | 46.7% |
| PT1 | 50%–60% | 4 | 52.8% | 25.0% |
| PT1 | 60%–70% | 4 | 64.2% | 100.0% |
| PT1 | 70%–80% | 1 | 79.9% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 3 | 38.9% | 33.3% |
| TR1 | 40%–50% | 9 | 43.3% | 44.4% |
| TR1 | 50%–60% | 2 | 54.9% | 50.0% |
| TR1 | 60%–70% | 5 | 64.1% | 80.0% |
| TR1 | 70%–80% | 2 | 74.0% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 265 | 65.9% | 166 | 41.3% | 43.7% |
| Total | draw | 0 | 0.0% | 105 | 26.1% | 23.6% |
| Total | away | 137 | 34.1% | 131 | 32.6% | 32.7% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 29 | 80.6% | 18 | 50.0% | 49.1% |
| DE1 | draw | 0 | 0.0% | 7 | 19.4% | 21.0% |
| DE1 | away | 7 | 19.4% | 11 | 30.6% | 30.0% |
| EN1 | home | 36 | 69.2% | 20 | 38.5% | 43.7% |
| EN1 | draw | 0 | 0.0% | 19 | 36.5% | 24.7% |
| EN1 | away | 16 | 30.8% | 13 | 25.0% | 31.5% |
| EN2 | home | 66 | 66.7% | 44 | 44.4% | 43.5% |
| EN2 | draw | 0 | 0.0% | 27 | 27.3% | 24.6% |
| EN2 | away | 33 | 33.3% | 28 | 28.3% | 31.9% |
| ES1 | home | 31 | 70.5% | 14 | 31.8% | 45.9% |
| ES1 | draw | 0 | 0.0% | 12 | 27.3% | 23.4% |
| ES1 | away | 13 | 29.5% | 18 | 40.9% | 30.7% |
| FR1 | home | 27 | 69.2% | 15 | 38.5% | 43.6% |
| FR1 | draw | 0 | 0.0% | 6 | 15.4% | 23.7% |
| FR1 | away | 12 | 30.8% | 18 | 46.2% | 32.7% |
| IT1 | home | 23 | 51.1% | 21 | 46.7% | 41.3% |
| IT1 | draw | 0 | 0.0% | 11 | 24.4% | 23.9% |
| IT1 | away | 22 | 48.9% | 13 | 28.9% | 34.8% |
| NL1 | home | 22 | 55.0% | 15 | 37.5% | 41.8% |
| NL1 | draw | 0 | 0.0% | 9 | 22.5% | 21.0% |
| NL1 | away | 18 | 45.0% | 16 | 40.0% | 37.2% |
| PT1 | home | 17 | 65.4% | 12 | 46.2% | 42.1% |
| PT1 | draw | 0 | 0.0% | 8 | 30.8% | 24.7% |
| PT1 | away | 9 | 34.6% | 6 | 23.1% | 33.2% |
| TR1 | home | 14 | 66.7% | 7 | 33.3% | 42.4% |
| TR1 | draw | 0 | 0.0% | 6 | 28.6% | 22.9% |
| TR1 | away | 7 | 33.3% | 8 | 38.1% | 34.7% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 133 | 0 | 33 |
| Total | draw | 71 | 0 | 34 |
| Total | away | 61 | 0 | 70 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 16 | 0 | 2 |
| DE1 | draw | 6 | 0 | 1 |
| DE1 | away | 7 | 0 | 4 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 13 | 0 | 6 |
| EN1 | away | 7 | 0 | 6 |
| EN2 | home | 34 | 0 | 10 |
| EN2 | draw | 19 | 0 | 8 |
| EN2 | away | 13 | 0 | 15 |
| ES1 | home | 13 | 0 | 1 |
| ES1 | draw | 9 | 0 | 3 |
| ES1 | away | 9 | 0 | 9 |
| FR1 | home | 12 | 0 | 3 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 10 | 0 | 8 |
| IT1 | home | 14 | 0 | 7 |
| IT1 | draw | 5 | 0 | 6 |
| IT1 | away | 4 | 0 | 9 |
| NL1 | home | 11 | 0 | 4 |
| NL1 | draw | 5 | 0 | 4 |
| NL1 | away | 6 | 0 | 10 |
| PT1 | home | 10 | 0 | 2 |
| PT1 | draw | 5 | 0 | 3 |
| PT1 | away | 2 | 0 | 4 |
| TR1 | home | 7 | 0 | 0 |
| TR1 | draw | 4 | 0 | 2 |
| TR1 | away | 3 | 0 | 5 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 49 | 17.5% | 20.4% |
| Total | 20%–30% | 349 | 24.4% | 26.6% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 10 | 17.2% | 20.0% |
| DE1 | 20%–30% | 24 | 22.6% | 16.7% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 1 | 19.2% | 100.0% |
| EN1 | 20%–30% | 51 | 24.8% | 35.3% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 95 | 24.9% | 26.3% |
| ES1 | 10%–20% | 7 | 16.8% | 14.3% |
| ES1 | 20%–30% | 35 | 24.3% | 28.6% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 37 | 24.0% | 16.2% |
| IT1 | 10%–20% | 4 | 17.9% | 25.0% |
| IT1 | 20%–30% | 41 | 24.4% | 24.4% |
| NL1 | 10%–20% | 11 | 17.0% | 18.2% |
| NL1 | 20%–30% | 29 | 22.5% | 24.1% |
| PT1 | 10%–20% | 4 | 17.4% | 0.0% |
| PT1 | 20%–30% | 22 | 26.0% | 36.4% |
| TR1 | 10%–20% | 6 | 17.9% | 16.7% |
| TR1 | 20%–30% | 15 | 24.9% | 33.3% |
