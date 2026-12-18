# Live forecast scorecard

Data cutoff (UTC) **2026-12-18T13:18:03.483906+00:00**.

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

Ledger cutoff (UTC) **2026-12-18T13:17:06.960157+00:00**.
Class order is home, away.
Ledger availability: pending: 240, scored: 635.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 635 | 67.4% [63.7%, 70.9%] | 0.5792 [0.5497, 0.6084] | 0.1999 [0.1871, 0.2126] |
| Total | Always home | 635 | 57.6% [53.8%, 61.4%] | 14.6314 [13.2716, 15.8824] | 0.4236 [0.3843, 0.4598] |
| Total | Expanding league rate | 635 | 54.5% [50.6%, 58.3%] | 0.6969 [0.6837, 0.7108] | 0.2514 [0.2452, 0.2580] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 56 | 71.4% [58.5%, 81.6%] | 0.5274 [0.4228, 0.6434] | 0.1786 [0.1335, 0.2289] |
| ABA | Always home | 56 | 62.5% [49.4%, 74.0%] | 12.9520 [8.6347, 17.2694] | 0.3750 [0.2500, 0.5000] |
| ABA | Expanding league rate | 56 | 62.5% [49.4%, 74.0%] | 0.6681 [0.6181, 0.7181] | 0.2376 [0.2131, 0.2621] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 70 | 62.9% [51.1%, 73.2%] | 0.6222 [0.5463, 0.6984] | 0.2177 [0.1833, 0.2534] |
| ARG_LNB | Always home | 70 | 54.3% [42.7%, 65.4%] | 15.7892 [11.8419, 19.7364] | 0.4571 [0.3429, 0.5714] |
| ARG_LNB | Expanding league rate | 70 | 55.7% [44.1%, 66.8%] | 0.7016 [0.6645, 0.7387] | 0.2541 [0.2358, 0.2724] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 106 | 59.4% [49.9%, 68.3%] | 0.6539 [0.5748, 0.7326] | 0.2317 [0.1969, 0.2662] |
| E | Always home | 106 | 54.7% [45.2%, 63.9%] | 15.6402 [12.3818, 18.8986] | 0.4528 [0.3585, 0.5472] |
| E | Expanding league rate | 106 | 54.7% [45.2%, 63.9%] | 0.6947 [0.6779, 0.7106] | 0.2507 [0.2424, 0.2586] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 145 | 73.1% [65.4%, 79.7%] | 0.5452 [0.4888, 0.6084] | 0.1840 [0.1594, 0.2112] |
| FEC | Always home | 145 | 62.8% [54.7%, 70.2%] | 12.8627 [10.2425, 15.4829] | 0.3724 [0.2966, 0.4483] |
| FEC | Expanding league rate | 145 | 62.1% [54.0%, 69.6%] | 0.6852 [0.6452, 0.7284] | 0.2444 [0.2258, 0.2639] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 64 | 53.1% [41.1%, 64.8%] | 0.6832 [0.6236, 0.7440] | 0.2451 [0.2165, 0.2737] |
| KBL | Always home | 64 | 57.8% [45.6%, 69.1%] | 14.5710 [10.2537, 18.8884] | 0.4219 [0.2969, 0.5469] |
| KBL | Expanding league rate | 64 | 59.4% [47.1%, 70.5%] | 0.6849 [0.6537, 0.7168] | 0.2459 [0.2305, 0.2616] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 57 | 56.1% [43.3%, 68.2%] | 0.6765 [0.6113, 0.7451] | 0.2419 [0.2114, 0.2740] |
| NBA | Always home | 57 | 49.1% [36.6%, 61.7%] | 17.5724 [13.3308, 22.4199] | 0.5088 [0.3860, 0.6491] |
| NBA | Expanding league rate | 57 | 50.9% [38.3%, 63.4%] | 0.6921 [0.6876, 0.6956] | 0.2495 [0.2472, 0.2512] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 8 | 75.0% [40.9%, 92.9%] | 0.4933 [0.3362, 0.6643] | 0.1586 [0.0870, 0.2385] |
| TR_BSL | Always home | 8 | 62.5% [30.6%, 86.3%] | 12.9520 [4.2094, 25.9041] | 0.3750 [0.1219, 0.7500] |
| TR_BSL | Expanding league rate | 8 | 62.5% [30.6%, 86.3%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 31 | 61.3% [43.8%, 76.3%] | 0.5693 [0.4636, 0.6818] | 0.1961 [0.1483, 0.2478] |
| UKR | Always home | 31 | 67.7% [50.1%, 81.4%] | 11.1415 [5.5708, 16.7123] | 0.3226 [0.1613, 0.4839] |
| UKR | Expanding league rate | 31 | 61.3% [43.8%, 76.3%] | 0.6652 [0.6066, 0.7280] | 0.2363 [0.2076, 0.2670] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 209 | 55.0% | 53.1% |
| Total | 60%–70% | 182 | 64.8% | 62.1% |
| Total | 70%–80% | 131 | 75.2% | 76.3% |
| Total | 80%–90% | 77 | 84.8% | 88.3% |
| Total | 90%–100% | 36 | 94.4% | 100.0% |
| ABA | 50%–60% | 11 | 55.2% | 54.5% |
| ABA | 60%–70% | 14 | 64.7% | 57.1% |
| ABA | 70%–80% | 16 | 75.3% | 68.8% |
| ABA | 80%–90% | 11 | 86.5% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 23 | 54.6% | 52.2% |
| ARG_LNB | 60%–70% | 26 | 64.4% | 53.8% |
| ARG_LNB | 70%–80% | 18 | 75.4% | 83.3% |
| ARG_LNB | 80%–90% | 3 | 84.4% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 28 | 54.9% | 50.0% |
| E | 60%–70% | 30 | 65.4% | 43.3% |
| E | 70%–80% | 33 | 75.0% | 72.7% |
| E | 80%–90% | 13 | 84.4% | 76.9% |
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
| KBL | 50%–60% | 38 | 55.4% | 42.1% |
| KBL | 60%–70% | 18 | 64.2% | 72.2% |
| KBL | 70%–80% | 7 | 72.5% | 57.1% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 32 | 54.9% | 50.0% |
| NBA | 60%–70% | 17 | 63.7% | 58.8% |
| NBA | 70%–80% | 7 | 74.6% | 71.4% |
| NBA | 80%–90% | 1 | 81.7% | 100.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 4 | 56.7% | 50.0% |
| TR_BSL | 60%–70% | 1 | 69.7% | 100.0% |
| TR_BSL | 70%–80% | 3 | 77.3% | 100.0% |
| TR_BSL | 80%–90% | 0 | — | — |
| TR_BSL | 90%–100% | 0 | — | — |
| UKR | 50%–60% | 11 | 56.1% | 27.3% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 4 | 74.8% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 635 | 10.7322 |
| Total | Total MAE | 635 | 13.8102 |
| Total | 80% margin interval coverage | 635 | 82.8% |
| Total | 80% total interval coverage | 635 | 78.7% |
| Total | 80% margin interval mean width | 635 | 36.2608 |
| Total | 80% total interval mean width | 635 | 43.1668 |
| ABA | Margin MAE | 56 | 8.3778 |
| ABA | Total MAE | 56 | 13.9736 |
| ABA | 80% margin interval coverage | 56 | 80.4% |
| ABA | 80% total interval coverage | 56 | 76.8% |
| ABA | 80% margin interval mean width | 56 | 29.0078 |
| ABA | 80% total interval mean width | 56 | 45.4327 |
| ARG_LNB | Margin MAE | 70 | 9.6717 |
| ARG_LNB | Total MAE | 70 | 15.8000 |
| ARG_LNB | 80% margin interval coverage | 70 | 84.3% |
| ARG_LNB | 80% total interval coverage | 70 | 68.6% |
| ARG_LNB | 80% margin interval mean width | 70 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 70 | 39.7370 |
| E | Margin MAE | 106 | 10.0165 |
| E | Total MAE | 106 | 16.3744 |
| E | 80% margin interval coverage | 106 | 79.2% |
| E | 80% total interval coverage | 106 | 75.5% |
| E | 80% margin interval mean width | 106 | 29.7505 |
| E | 80% total interval mean width | 106 | 45.9507 |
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
| KBL | Margin MAE | 64 | 8.8926 |
| KBL | Total MAE | 64 | 12.5559 |
| KBL | 80% margin interval coverage | 64 | 82.8% |
| KBL | 80% total interval coverage | 64 | 82.8% |
| KBL | 80% margin interval mean width | 64 | 31.8895 |
| KBL | 80% total interval mean width | 64 | 43.9054 |
| NBA | Margin MAE | 57 | 12.0749 |
| NBA | Total MAE | 57 | 12.9771 |
| NBA | 80% margin interval coverage | 57 | 78.9% |
| NBA | 80% total interval coverage | 57 | 86.0% |
| NBA | 80% margin interval mean width | 57 | 37.3549 |
| NBA | 80% total interval mean width | 57 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 8 | 9.2543 |
| TR_BSL | Total MAE | 8 | 16.2793 |
| TR_BSL | 80% margin interval coverage | 8 | 75.0% |
| TR_BSL | 80% total interval coverage | 8 | 62.5% |
| TR_BSL | 80% margin interval mean width | 8 | 30.6580 |
| TR_BSL | 80% total interval mean width | 8 | 42.5972 |
| UKR | Margin MAE | 31 | 12.3827 |
| UKR | Total MAE | 31 | 10.9619 |
| UKR | 80% margin interval coverage | 31 | 77.4% |
| UKR | 80% total interval coverage | 31 | 90.3% |
| UKR | 80% margin interval mean width | 31 | 33.0351 |
| UKR | 80% total interval mean width | 31 | 40.9501 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 635 | 19 | 9 | 10 |
| ABA | 56 | 0 | 0 | 0 |
| ARG_LNB | 70 | 5 | 4 | 1 |
| E | 106 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 145 | 0 | 0 | 0 |
| KBL | 64 | 10 | 4 | 6 |
| NBA | 57 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 8 | 2 | 1 | 1 |
| UKR | 31 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-18T13:18:03.483906+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 97, scored: 429.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 429 | 50.3% [45.6%, 55.1%] | 1.0213 [0.9847, 1.0590] | 0.6115 [0.5851, 0.6381] |
| Total | Always home | 429 | 42.2% [37.6%, 46.9%] | 19.9665 [18.2758, 21.5767] | 1.1562 [1.0583, 1.2494] |
| Total | Expanding league rate | 429 | 39.2% [34.7%, 43.9%] | 1.1187 [1.0907, 1.1504] | 0.6777 [0.6596, 0.6971] |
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
| ES1 | Model | 49 | 49.0% [35.6%, 62.5%] | 1.0097 [0.8889, 1.1346] | 0.6022 [0.5171, 0.6885] |
| ES1 | Always home | 49 | 32.7% [21.2%, 46.6%] | 23.2608 [19.0316, 27.4900] | 1.3469 [1.1020, 1.5918] |
| ES1 | Expanding league rate | 49 | 16.3% [8.5%, 29.0%] | 1.1898 [1.1322, 1.2455] | 0.7311 [0.6926, 0.7677] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 40 | 50.0% [35.2%, 64.8%] | 1.0364 [0.9205, 1.1565] | 0.6250 [0.5423, 0.7106] |
| FR1 | Always home | 40 | 37.5% [24.2%, 53.0%] | 21.5867 [16.4059, 26.7676] | 1.2500 [0.9500, 1.5500] |
| FR1 | Expanding league rate | 40 | 42.5% [28.5%, 57.8%] | 1.0521 [0.9190, 1.2024] | 0.6380 [0.5598, 0.7222] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 51 | 47.1% [34.1%, 60.5%] | 1.0158 [0.9023, 1.1368] | 0.6058 [0.5250, 0.6913] |
| IT1 | Always home | 51 | 47.1% [34.1%, 60.5%] | 18.2852 [13.5446, 23.0259] | 1.0588 [0.7843, 1.3333] |
| IT1 | Expanding league rate | 51 | 39.2% [27.0%, 52.9%] | 1.0821 [1.0234, 1.1427] | 0.6545 [0.6150, 0.6940] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 45 | 51.1% [37.0%, 65.0%] | 1.0231 [0.8945, 1.1568] | 0.6109 [0.5212, 0.7033] |
| NL1 | Always home | 45 | 40.0% [27.0%, 54.5%] | 20.7233 [16.1181, 25.3284] | 1.2000 [0.9333, 1.4667] |
| NL1 | Expanding league rate | 45 | 35.6% [23.2%, 50.2%] | 1.1191 [1.0360, 1.2007] | 0.6787 [0.6240, 0.7331] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 31 | 58.1% [40.8%, 73.6%] | 0.9366 [0.8067, 1.0685] | 0.5529 [0.4588, 0.6485] |
| PT1 | Always home | 31 | 48.4% [32.0%, 65.2%] | 17.8265 [12.2557, 23.3972] | 1.0323 [0.7097, 1.3548] |
| PT1 | Expanding league rate | 31 | 48.4% [32.0%, 65.2%] | 1.1256 [1.0068, 1.2528] | 0.6819 [0.6045, 0.7628] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 26 | 61.5% [42.5%, 77.6%] | 0.8806 [0.7340, 1.0346] | 0.5114 [0.4046, 0.6209] |
| TR1 | Always home | 26 | 42.3% [25.5%, 61.1%] | 19.9262 [13.2841, 26.5683] | 1.1538 [0.7692, 1.5385] |
| TR1 | Expanding league rate | 26 | 38.5% [22.4%, 57.5%] | 1.2342 [1.0874, 1.4050] | 0.7341 [0.6592, 0.8186] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 65 | 38.4% | 38.5% |
| Total | 40%–50% | 187 | 44.7% | 45.5% |
| Total | 50%–60% | 108 | 54.4% | 55.6% |
| Total | 60%–70% | 49 | 63.8% | 67.3% |
| Total | 70%–80% | 17 | 73.5% | 64.7% |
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
| ES1 | 30%–40% | 9 | 38.7% | 22.2% |
| ES1 | 40%–50% | 16 | 44.8% | 43.8% |
| ES1 | 50%–60% | 14 | 54.8% | 57.1% |
| ES1 | 60%–70% | 5 | 63.4% | 60.0% |
| ES1 | 70%–80% | 5 | 73.7% | 80.0% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 21 | 45.0% | 47.6% |
| FR1 | 50%–60% | 11 | 54.7% | 45.5% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 7 | 38.4% | 14.3% |
| IT1 | 40%–50% | 18 | 45.0% | 38.9% |
| IT1 | 50%–60% | 17 | 54.5% | 58.8% |
| IT1 | 60%–70% | 7 | 63.9% | 71.4% |
| IT1 | 70%–80% | 2 | 73.7% | 50.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 5 | 39.2% | 60.0% |
| NL1 | 40%–50% | 21 | 44.3% | 42.9% |
| NL1 | 50%–60% | 10 | 53.8% | 50.0% |
| NL1 | 60%–70% | 3 | 62.5% | 100.0% |
| NL1 | 70%–80% | 5 | 72.4% | 40.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 4 | 38.1% | 75.0% |
| PT1 | 40%–50% | 16 | 44.3% | 43.8% |
| PT1 | 50%–60% | 4 | 52.8% | 25.0% |
| PT1 | 60%–70% | 5 | 63.7% | 100.0% |
| PT1 | 70%–80% | 2 | 77.0% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 4 | 39.1% | 25.0% |
| TR1 | 40%–50% | 10 | 43.3% | 50.0% |
| TR1 | 50%–60% | 5 | 54.6% | 80.0% |
| TR1 | 60%–70% | 5 | 64.1% | 80.0% |
| TR1 | 70%–80% | 2 | 74.0% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 284 | 66.2% | 181 | 42.2% | 44.0% |
| Total | draw | 0 | 0.0% | 112 | 26.1% | 23.5% |
| Total | away | 145 | 33.8% | 136 | 31.7% | 32.5% |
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
| ES1 | home | 36 | 73.5% | 16 | 32.7% | 46.6% |
| ES1 | draw | 0 | 0.0% | 15 | 30.6% | 23.5% |
| ES1 | away | 13 | 26.5% | 18 | 36.7% | 29.9% |
| FR1 | home | 28 | 70.0% | 15 | 37.5% | 43.5% |
| FR1 | draw | 0 | 0.0% | 6 | 15.0% | 23.7% |
| FR1 | away | 12 | 30.0% | 19 | 47.5% | 32.8% |
| IT1 | home | 27 | 52.9% | 24 | 47.1% | 42.1% |
| IT1 | draw | 0 | 0.0% | 13 | 25.5% | 23.8% |
| IT1 | away | 24 | 47.1% | 14 | 27.5% | 34.1% |
| NL1 | home | 25 | 55.6% | 18 | 40.0% | 42.4% |
| NL1 | draw | 0 | 0.0% | 10 | 22.2% | 20.8% |
| NL1 | away | 20 | 44.4% | 17 | 37.8% | 36.7% |
| PT1 | home | 20 | 64.5% | 15 | 48.4% | 43.2% |
| PT1 | draw | 0 | 0.0% | 9 | 29.0% | 24.6% |
| PT1 | away | 11 | 35.5% | 7 | 22.6% | 32.2% |
| TR1 | home | 17 | 65.4% | 11 | 42.3% | 42.2% |
| TR1 | draw | 0 | 0.0% | 6 | 23.1% | 23.1% |
| TR1 | away | 9 | 34.6% | 9 | 34.6% | 34.7% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 144 | 0 | 37 |
| Total | draw | 76 | 0 | 36 |
| Total | away | 64 | 0 | 72 |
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
| ES1 | home | 15 | 0 | 1 |
| ES1 | draw | 12 | 0 | 3 |
| ES1 | away | 9 | 0 | 9 |
| FR1 | home | 12 | 0 | 3 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 11 | 0 | 8 |
| IT1 | home | 15 | 0 | 9 |
| IT1 | draw | 7 | 0 | 6 |
| IT1 | away | 5 | 0 | 9 |
| NL1 | home | 13 | 0 | 5 |
| NL1 | draw | 5 | 0 | 5 |
| NL1 | away | 7 | 0 | 10 |
| PT1 | home | 13 | 0 | 2 |
| PT1 | draw | 5 | 0 | 4 |
| PT1 | away | 2 | 0 | 5 |
| TR1 | home | 10 | 0 | 1 |
| TR1 | draw | 4 | 0 | 2 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 54 | 17.4% | 20.4% |
| Total | 20%–30% | 371 | 24.4% | 26.7% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 10 | 17.2% | 20.0% |
| DE1 | 20%–30% | 24 | 22.6% | 16.7% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 1 | 19.2% | 100.0% |
| EN1 | 20%–30% | 51 | 24.8% | 35.3% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 95 | 24.9% | 26.3% |
| ES1 | 10%–20% | 8 | 16.9% | 12.5% |
| ES1 | 20%–30% | 39 | 24.4% | 33.3% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 38 | 24.0% | 15.8% |
| IT1 | 10%–20% | 5 | 17.5% | 40.0% |
| IT1 | 20%–30% | 46 | 24.5% | 23.9% |
| NL1 | 10%–20% | 13 | 16.9% | 15.4% |
| NL1 | 20%–30% | 32 | 22.5% | 25.0% |
| PT1 | 10%–20% | 5 | 17.2% | 0.0% |
| PT1 | 20%–30% | 26 | 26.0% | 34.6% |
| TR1 | 10%–20% | 6 | 17.9% | 16.7% |
| TR1 | 20%–30% | 20 | 24.7% | 25.0% |
