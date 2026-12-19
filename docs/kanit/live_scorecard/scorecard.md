# Live forecast scorecard

Data cutoff (UTC) **2026-12-19T12:44:45.101253+00:00**.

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

Ledger cutoff (UTC) **2026-12-19T12:44:08.614282+00:00**.
Class order is home, away.
Ledger availability: pending: 219, scored: 664.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 664 | 66.9% [63.2%, 70.3%] | 0.5838 [0.5565, 0.6124] | 0.2019 [0.1898, 0.2145] |
| Total | Always home | 664 | 57.5% [53.7%, 61.2%] | 14.6686 [13.3682, 16.0210] | 0.4247 [0.3870, 0.4639] |
| Total | Expanding league rate | 664 | 54.5% [50.7%, 58.3%] | 0.6970 [0.6838, 0.7097] | 0.2515 [0.2452, 0.2575] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 58 | 69.0% [56.2%, 79.4%] | 0.5398 [0.4366, 0.6479] | 0.1844 [0.1388, 0.2312] |
| ABA | Always home | 58 | 60.3% [47.5%, 71.9%] | 13.6964 [9.5279, 17.8649] | 0.3966 [0.2759, 0.5172] |
| ABA | Expanding league rate | 58 | 60.3% [47.5%, 71.9%] | 0.6787 [0.6286, 0.7305] | 0.2428 [0.2184, 0.2680] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 74 | 63.5% [52.1%, 73.6%] | 0.6155 [0.5442, 0.6846] | 0.2146 [0.1816, 0.2470] |
| ARG_LNB | Always home | 74 | 56.8% [45.4%, 67.4%] | 14.9357 [11.2018, 18.6696] | 0.4324 [0.3243, 0.5405] |
| ARG_LNB | Expanding league rate | 74 | 58.1% [46.7%, 68.7%] | 0.6923 [0.6566, 0.7291] | 0.2495 [0.2318, 0.2677] |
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
| KBL | Model | 67 | 53.7% [41.9%, 65.1%] | 0.6899 [0.6290, 0.7500] | 0.2481 [0.2192, 0.2767] |
| KBL | Always home | 67 | 56.7% [44.8%, 67.9%] | 14.9496 [10.8256, 19.0737] | 0.4328 [0.3134, 0.5522] |
| KBL | Expanding league rate | 67 | 58.2% [46.3%, 69.3%] | 0.6886 [0.6573, 0.7200] | 0.2477 [0.2322, 0.2632] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 69 | 56.5% [44.8%, 67.6%] | 0.6845 [0.6192, 0.7540] | 0.2450 [0.2147, 0.2774] |
| NBA | Always home | 69 | 49.3% [37.8%, 60.8%] | 17.5197 [13.5152, 21.5242] | 0.5072 [0.3913, 0.6232] |
| NBA | Expanding league rate | 69 | 50.7% [39.2%, 62.2%] | 0.6923 [0.6894, 0.6952] | 0.2496 [0.2481, 0.2510] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 10 | 70.0% [39.7%, 89.2%] | 0.5046 [0.3612, 0.6550] | 0.1631 [0.0971, 0.2328] |
| TR_BSL | Always home | 10 | 70.0% [39.7%, 89.2%] | 10.3616 [0.0000, 20.7233] | 0.3000 [0.0000, 0.6000] |
| TR_BSL | Expanding league rate | 10 | 70.0% [39.7%, 89.2%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 31 | 61.3% [43.8%, 76.3%] | 0.5693 [0.4636, 0.6818] | 0.1961 [0.1483, 0.2478] |
| UKR | Always home | 31 | 67.7% [50.1%, 81.4%] | 11.1415 [5.5708, 16.7123] | 0.3226 [0.1613, 0.4839] |
| UKR | Expanding league rate | 31 | 61.3% [43.8%, 76.3%] | 0.6652 [0.6066, 0.7280] | 0.2363 [0.2076, 0.2670] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 220 | 55.0% | 52.7% |
| Total | 60%–70% | 191 | 64.8% | 62.3% |
| Total | 70%–80% | 138 | 75.2% | 74.6% |
| Total | 80%–90% | 79 | 84.8% | 88.6% |
| Total | 90%–100% | 36 | 94.4% | 100.0% |
| ABA | 50%–60% | 12 | 55.4% | 50.0% |
| ABA | 60%–70% | 15 | 64.4% | 53.3% |
| ABA | 70%–80% | 16 | 75.3% | 68.8% |
| ABA | 80%–90% | 11 | 86.5% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 25 | 54.8% | 52.0% |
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
| KBL | 50%–60% | 40 | 55.4% | 45.0% |
| KBL | 60%–70% | 18 | 64.2% | 72.2% |
| KBL | 70%–80% | 8 | 72.5% | 50.0% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 36 | 54.8% | 50.0% |
| NBA | 60%–70% | 22 | 63.8% | 63.6% |
| NBA | 70%–80% | 10 | 74.9% | 60.0% |
| NBA | 80%–90% | 1 | 81.7% | 100.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 5 | 55.5% | 40.0% |
| TR_BSL | 60%–70% | 2 | 68.6% | 100.0% |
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
| Total | Margin MAE | 664 | 10.7167 |
| Total | Total MAE | 664 | 13.8314 |
| Total | 80% margin interval coverage | 664 | 82.7% |
| Total | 80% total interval coverage | 664 | 78.8% |
| Total | 80% margin interval mean width | 664 | 36.1372 |
| Total | 80% total interval mean width | 664 | 43.2764 |
| ABA | Margin MAE | 58 | 8.5598 |
| ABA | Total MAE | 58 | 13.8007 |
| ABA | 80% margin interval coverage | 58 | 79.3% |
| ABA | 80% total interval coverage | 58 | 77.6% |
| ABA | 80% margin interval mean width | 58 | 29.0097 |
| ABA | 80% total interval mean width | 58 | 45.4328 |
| ARG_LNB | Margin MAE | 74 | 9.4592 |
| ARG_LNB | Total MAE | 74 | 15.9287 |
| ARG_LNB | 80% margin interval coverage | 74 | 85.1% |
| ARG_LNB | 80% total interval coverage | 74 | 67.6% |
| ARG_LNB | 80% margin interval mean width | 74 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 74 | 39.7370 |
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
| KBL | Margin MAE | 67 | 9.0005 |
| KBL | Total MAE | 67 | 12.7793 |
| KBL | 80% margin interval coverage | 67 | 82.1% |
| KBL | 80% total interval coverage | 67 | 82.1% |
| KBL | 80% margin interval mean width | 67 | 31.8855 |
| KBL | 80% total interval mean width | 67 | 43.9093 |
| NBA | Margin MAE | 69 | 11.7331 |
| NBA | Total MAE | 69 | 13.1188 |
| NBA | 80% margin interval coverage | 69 | 81.2% |
| NBA | 80% total interval coverage | 69 | 85.5% |
| NBA | 80% margin interval mean width | 69 | 37.3549 |
| NBA | 80% total interval mean width | 69 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 10 | 8.5112 |
| TR_BSL | Total MAE | 10 | 14.7542 |
| TR_BSL | 80% margin interval coverage | 10 | 80.0% |
| TR_BSL | 80% total interval coverage | 10 | 70.0% |
| TR_BSL | 80% margin interval mean width | 10 | 30.6580 |
| TR_BSL | 80% total interval mean width | 10 | 42.5972 |
| UKR | Margin MAE | 31 | 12.3827 |
| UKR | Total MAE | 31 | 10.9619 |
| UKR | 80% margin interval coverage | 31 | 77.4% |
| UKR | 80% total interval coverage | 31 | 90.3% |
| UKR | 80% margin interval mean width | 31 | 33.0351 |
| UKR | 80% total interval mean width | 31 | 40.9501 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 664 | 20 | 10 | 10 |
| ABA | 58 | 0 | 0 | 0 |
| ARG_LNB | 74 | 5 | 4 | 1 |
| E | 112 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 145 | 0 | 0 | 0 |
| KBL | 67 | 11 | 5 | 6 |
| NBA | 69 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 10 | 2 | 1 | 1 |
| UKR | 31 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-19T12:44:45.101253+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 92, scored: 434.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 434 | 50.9% [46.2%, 55.6%] | 1.0164 [0.9795, 1.0539] | 0.6080 [0.5817, 0.6344] |
| Total | Always home | 434 | 42.4% [37.8%, 47.1%] | 19.8956 [18.2244, 21.4892] | 1.1521 [1.0553, 1.2444] |
| Total | Expanding league rate | 434 | 39.2% [34.7%, 43.8%] | 1.1178 [1.0888, 1.1471] | 0.6771 [0.6591, 0.6950] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 37 | 56.8% [40.9%, 71.3%] | 0.9643 [0.7997, 1.1210] | 0.5715 [0.4544, 0.6842] |
| DE1 | Always home | 37 | 51.4% [35.9%, 66.6%] | 16.8026 [11.2018, 22.4035] | 0.9730 [0.6486, 1.2973] |
| DE1 | Expanding league rate | 37 | 51.4% [35.9%, 66.6%] | 1.0907 [0.9574, 1.2262] | 0.6560 [0.5753, 0.7364] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 52 | 42.3% [29.9%, 55.8%] | 1.0833 [0.9920, 1.1739] | 0.6555 [0.5900, 0.7190] |
| EN1 | Always home | 52 | 38.5% [26.5%, 52.0%] | 21.2546 [16.6052, 25.9041] | 1.2308 [0.9615, 1.5000] |
| EN1 | Expanding league rate | 52 | 38.5% [26.5%, 52.0%] | 1.1147 [1.0520, 1.1787] | 0.6786 [0.6343, 0.7226] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 100 | 50.0% [40.4%, 59.6%] | 1.0648 [0.9982, 1.1295] | 0.6430 [0.5950, 0.6902] |
| EN2 | Always home | 100 | 45.0% [35.6%, 54.8%] | 18.9963 [15.5424, 22.4502] | 1.1000 [0.9000, 1.3000] |
| EN2 | Expanding league rate | 100 | 45.0% [35.6%, 54.8%] | 1.1024 [1.0471, 1.1599] | 0.6656 [0.6306, 0.7013] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 49 | 49.0% [35.6%, 62.5%] | 1.0097 [0.8889, 1.1346] | 0.6022 [0.5171, 0.6885] |
| ES1 | Always home | 49 | 32.7% [21.2%, 46.6%] | 23.2608 [19.0316, 27.4900] | 1.3469 [1.1020, 1.5918] |
| ES1 | Expanding league rate | 49 | 16.3% [8.5%, 29.0%] | 1.1898 [1.1322, 1.2455] | 0.7311 [0.6926, 0.7677] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 40 | 50.0% [35.2%, 64.8%] | 1.0364 [0.9205, 1.1565] | 0.6250 [0.5423, 0.7106] |
| FR1 | Always home | 40 | 37.5% [24.2%, 53.0%] | 21.5867 [16.4059, 26.7676] | 1.2500 [0.9500, 1.5500] |
| FR1 | Expanding league rate | 40 | 42.5% [28.5%, 57.8%] | 1.0521 [0.9190, 1.2024] | 0.6380 [0.5598, 0.7222] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 53 | 49.1% [36.1%, 62.1%] | 1.0023 [0.8922, 1.1212] | 0.5964 [0.5194, 0.6790] |
| IT1 | Always home | 53 | 45.3% [32.7%, 58.5%] | 18.8986 [14.3369, 23.4603] | 1.0943 [0.8302, 1.3585] |
| IT1 | Expanding league rate | 53 | 37.7% [25.9%, 51.2%] | 1.0900 [1.0344, 1.1493] | 0.6604 [0.6233, 0.7000] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 46 | 52.2% [38.1%, 65.9%] | 1.0135 [0.8825, 1.1489] | 0.6040 [0.5125, 0.6971] |
| NL1 | Always home | 46 | 41.3% [28.3%, 55.7%] | 20.2728 [15.7677, 24.7778] | 1.1739 [0.9130, 1.4348] |
| NL1 | Expanding league rate | 46 | 34.8% [22.7%, 49.2%] | 1.1176 [1.0340, 1.1957] | 0.6779 [0.6229, 0.7309] |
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
| Total | 30%–40% | 66 | 38.4% | 39.4% |
| Total | 40%–50% | 188 | 44.7% | 45.7% |
| Total | 50%–60% | 109 | 54.4% | 56.0% |
| Total | 60%–70% | 50 | 63.9% | 68.0% |
| Total | 70%–80% | 18 | 73.8% | 66.7% |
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
| DE1 | 70%–80% | 1 | 77.8% | 100.0% |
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
| EN2 | 40%–50% | 45 | 44.9% | 48.9% |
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
| IT1 | 30%–40% | 8 | 38.6% | 25.0% |
| IT1 | 40%–50% | 18 | 45.0% | 38.9% |
| IT1 | 50%–60% | 17 | 54.5% | 58.8% |
| IT1 | 60%–70% | 8 | 64.3% | 75.0% |
| IT1 | 70%–80% | 2 | 73.7% | 50.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 5 | 39.2% | 60.0% |
| NL1 | 40%–50% | 21 | 44.3% | 42.9% |
| NL1 | 50%–60% | 11 | 54.0% | 54.5% |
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
| Total | home | 287 | 66.1% | 184 | 42.4% | 44.0% |
| Total | draw | 0 | 0.0% | 112 | 25.8% | 23.5% |
| Total | away | 147 | 33.9% | 138 | 31.8% | 32.5% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 30 | 81.1% | 19 | 51.4% | 49.9% |
| DE1 | draw | 0 | 0.0% | 7 | 18.9% | 20.7% |
| DE1 | away | 7 | 18.9% | 11 | 29.7% | 29.4% |
| EN1 | home | 36 | 69.2% | 20 | 38.5% | 43.7% |
| EN1 | draw | 0 | 0.0% | 19 | 36.5% | 24.7% |
| EN1 | away | 16 | 30.8% | 13 | 25.0% | 31.5% |
| EN2 | home | 67 | 67.0% | 45 | 45.0% | 43.5% |
| EN2 | draw | 0 | 0.0% | 27 | 27.0% | 24.6% |
| EN2 | away | 33 | 33.0% | 28 | 28.0% | 31.9% |
| ES1 | home | 36 | 73.5% | 16 | 32.7% | 46.6% |
| ES1 | draw | 0 | 0.0% | 15 | 30.6% | 23.5% |
| ES1 | away | 13 | 26.5% | 18 | 36.7% | 29.9% |
| FR1 | home | 28 | 70.0% | 15 | 37.5% | 43.5% |
| FR1 | draw | 0 | 0.0% | 6 | 15.0% | 23.7% |
| FR1 | away | 12 | 30.0% | 19 | 47.5% | 32.8% |
| IT1 | home | 27 | 50.9% | 24 | 45.3% | 41.5% |
| IT1 | draw | 0 | 0.0% | 13 | 24.5% | 23.7% |
| IT1 | away | 26 | 49.1% | 16 | 30.2% | 34.8% |
| NL1 | home | 26 | 56.5% | 19 | 41.3% | 42.7% |
| NL1 | draw | 0 | 0.0% | 10 | 21.7% | 20.9% |
| NL1 | away | 20 | 43.5% | 17 | 37.0% | 36.4% |
| PT1 | home | 20 | 64.5% | 15 | 48.4% | 43.2% |
| PT1 | draw | 0 | 0.0% | 9 | 29.0% | 24.6% |
| PT1 | away | 11 | 35.5% | 7 | 22.6% | 32.2% |
| TR1 | home | 17 | 65.4% | 11 | 42.3% | 42.2% |
| TR1 | draw | 0 | 0.0% | 6 | 23.1% | 23.1% |
| TR1 | away | 9 | 34.6% | 9 | 34.6% | 34.7% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 147 | 0 | 37 |
| Total | draw | 76 | 0 | 36 |
| Total | away | 64 | 0 | 74 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 17 | 0 | 2 |
| DE1 | draw | 6 | 0 | 1 |
| DE1 | away | 7 | 0 | 4 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 13 | 0 | 6 |
| EN1 | away | 7 | 0 | 6 |
| EN2 | home | 35 | 0 | 10 |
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
| IT1 | away | 5 | 0 | 11 |
| NL1 | home | 14 | 0 | 5 |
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
| Total | 10%–20% | 56 | 17.3% | 19.6% |
| Total | 20%–30% | 374 | 24.4% | 26.5% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 11 | 16.8% | 18.2% |
| DE1 | 20%–30% | 24 | 22.6% | 16.7% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 1 | 19.2% | 100.0% |
| EN1 | 20%–30% | 51 | 24.8% | 35.3% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 96 | 24.9% | 26.0% |
| ES1 | 10%–20% | 8 | 16.9% | 12.5% |
| ES1 | 20%–30% | 39 | 24.4% | 33.3% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 38 | 24.0% | 15.8% |
| IT1 | 10%–20% | 6 | 17.6% | 33.3% |
| IT1 | 20%–30% | 47 | 24.5% | 23.4% |
| NL1 | 10%–20% | 13 | 16.9% | 15.4% |
| NL1 | 20%–30% | 33 | 22.4% | 24.2% |
| PT1 | 10%–20% | 5 | 17.2% | 0.0% |
| PT1 | 20%–30% | 26 | 26.0% | 34.6% |
| TR1 | 10%–20% | 6 | 17.9% | 16.7% |
| TR1 | 20%–30% | 20 | 24.7% | 25.0% |
