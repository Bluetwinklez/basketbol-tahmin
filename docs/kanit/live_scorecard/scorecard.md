# Live forecast scorecard

Data cutoff (UTC) **2026-12-03T08:05:42.992229+00:00**.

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

Ledger cutoff (UTC) **2026-12-03T08:04:39.391702+00:00**.
Class order is home, away.
Ledger availability: pending: 151, scored: 409.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 409 | 69.4% [64.8%, 73.7%] | 0.5726 [0.5340, 0.6109] | 0.1971 [0.1803, 0.2139] |
| Total | Always home | 409 | 57.7% [52.9%, 62.4%] | 14.6093 [13.0048, 16.2982] | 0.4230 [0.3765, 0.4719] |
| Total | Expanding league rate | 409 | 54.5% [49.7%, 59.3%] | 0.7013 [0.6833, 0.7191] | 0.2534 [0.2449, 0.2617] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 41 | 68.3% [53.0%, 80.4%] | 0.5496 [0.4314, 0.6811] | 0.1889 [0.1364, 0.2476] |
| ABA | Always home | 41 | 61.0% [45.7%, 74.3%] | 13.4785 [8.4241, 18.5330] | 0.3902 [0.2439, 0.5366] |
| ABA | Expanding league rate | 41 | 61.0% [45.7%, 74.3%] | 0.6763 [0.6159, 0.7330] | 0.2416 [0.2123, 0.2692] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 50 | 66.0% [52.2%, 77.6%] | 0.5951 [0.5153, 0.6843] | 0.2042 [0.1677, 0.2453] |
| ARG_LNB | Always home | 50 | 60.0% [46.2%, 72.4%] | 13.8155 [8.9801, 18.6509] | 0.4000 [0.2600, 0.5400] |
| ARG_LNB | Expanding league rate | 50 | 62.0% [48.2%, 74.1%] | 0.6820 [0.6455, 0.7191] | 0.2444 [0.2265, 0.2628] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 72 | 58.3% [46.8%, 69.0%] | 0.6523 [0.5650, 0.7444] | 0.2330 [0.1938, 0.2751] |
| E | Always home | 72 | 54.2% [42.7%, 65.2%] | 15.8303 [11.9926, 19.6679] | 0.4583 [0.3472, 0.5694] |
| E | Expanding league rate | 72 | 54.2% [42.7%, 65.2%] | 0.6966 [0.6748, 0.7180] | 0.2517 [0.2409, 0.2622] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 88 | 84.1% [75.0%, 90.3%] | 0.4467 [0.3587, 0.5463] | 0.1447 [0.1083, 0.1852] |
| ECW | Always home | 88 | 50.0% [39.8%, 60.2%] | 17.2694 [13.7370, 20.8018] | 0.5000 [0.3977, 0.6023] |
| ECW | Expanding league rate | 88 | 36.4% [27.1%, 46.8%] | 0.7462 [0.7136, 0.7799] | 0.2760 [0.2600, 0.2924] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 97 | 72.2% [62.5%, 80.1%] | 0.5802 [0.5042, 0.6609] | 0.1983 [0.1647, 0.2338] |
| FEC | Always home | 97 | 62.9% [53.0%, 71.8%] | 12.8185 [9.6139, 16.0231] | 0.3711 [0.2784, 0.4639] |
| FEC | Expanding league rate | 97 | 61.9% [51.9%, 70.9%] | 0.6928 [0.6391, 0.7454] | 0.2474 [0.2229, 0.2707] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 38 | 60.5% [44.7%, 74.4%] | 0.6899 [0.6107, 0.7787] | 0.2472 [0.2095, 0.2894] |
| KBL | Always home | 38 | 57.9% [42.2%, 72.1%] | 14.5426 [9.0892, 19.9961] | 0.4211 [0.2632, 0.5789] |
| KBL | Expanding league rate | 38 | 60.5% [44.7%, 74.4%] | 0.6865 [0.6500, 0.7249] | 0.2466 [0.2287, 0.2655] |
| KBL | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 23 | 60.9% [40.8%, 77.8%] | 0.5710 [0.4526, 0.7058] | 0.1965 [0.1418, 0.2592] |
| UKR | Always home | 23 | 65.2% [44.9%, 81.2%] | 12.0135 [6.0067, 19.5219] | 0.3478 [0.1739, 0.5652] |
| UKR | Expanding league rate | 23 | 56.5% [36.8%, 74.4%] | 0.6908 [0.6407, 0.7507] | 0.2488 [0.2242, 0.2783] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 118 | 54.9% | 57.6% |
| Total | 60%–70% | 123 | 64.9% | 62.6% |
| Total | 70%–80% | 88 | 75.6% | 75.0% |
| Total | 80%–90% | 55 | 85.1% | 87.3% |
| Total | 90%–100% | 25 | 94.7% | 100.0% |
| ABA | 50%–60% | 10 | 55.1% | 60.0% |
| ABA | 60%–70% | 10 | 64.5% | 40.0% |
| ABA | 70%–80% | 11 | 75.8% | 72.7% |
| ABA | 80%–90% | 8 | 87.4% | 100.0% |
| ABA | 90%–100% | 2 | 94.1% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 15 | 63.9% | 66.7% |
| ARG_LNB | 70%–80% | 15 | 75.7% | 86.7% |
| ARG_LNB | 80%–90% | 1 | 82.7% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 19 | 55.7% | 52.6% |
| E | 60%–70% | 23 | 65.3% | 34.8% |
| E | 70%–80% | 20 | 75.0% | 75.0% |
| E | 80%–90% | 9 | 84.2% | 88.9% |
| E | 90%–100% | 1 | 92.5% | 100.0% |
| ECW | 50%–60% | 18 | 54.9% | 77.8% |
| ECW | 60%–70% | 17 | 64.7% | 82.4% |
| ECW | 70%–80% | 13 | 76.5% | 76.9% |
| ECW | 80%–90% | 22 | 85.2% | 81.8% |
| ECW | 90%–100% | 18 | 95.1% | 100.0% |
| FEC | 50%–60% | 25 | 54.6% | 64.0% |
| FEC | 60%–70% | 35 | 65.3% | 71.4% |
| FEC | 70%–80% | 21 | 76.3% | 71.4% |
| FEC | 80%–90% | 12 | 84.1% | 83.3% |
| FEC | 90%–100% | 4 | 93.5% | 100.0% |
| KBL | 50%–60% | 21 | 55.0% | 57.1% |
| KBL | 60%–70% | 12 | 63.7% | 75.0% |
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
| UKR | 60%–70% | 11 | 65.6% | 63.6% |
| UKR | 70%–80% | 3 | 74.1% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 0 | — | — |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 409 | 10.6823 |
| Total | Total MAE | 409 | 13.7581 |
| Total | 80% margin interval coverage | 409 | 84.1% |
| Total | 80% total interval coverage | 409 | 78.2% |
| Total | 80% margin interval mean width | 409 | 36.6450 |
| Total | 80% total interval mean width | 409 | 42.7018 |
| ABA | Margin MAE | 41 | 9.0122 |
| ABA | Total MAE | 41 | 14.9394 |
| ABA | 80% margin interval coverage | 41 | 75.6% |
| ABA | 80% total interval coverage | 41 | 70.7% |
| ABA | 80% margin interval mean width | 41 | 28.9872 |
| ABA | 80% total interval mean width | 41 | 45.4317 |
| ARG_LNB | Margin MAE | 50 | 9.0034 |
| ARG_LNB | Total MAE | 50 | 16.3517 |
| ARG_LNB | 80% margin interval coverage | 50 | 86.0% |
| ARG_LNB | 80% total interval coverage | 50 | 64.0% |
| ARG_LNB | 80% margin interval mean width | 50 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 50 | 39.7370 |
| E | Margin MAE | 72 | 10.2523 |
| E | Total MAE | 72 | 16.1762 |
| E | 80% margin interval coverage | 72 | 81.9% |
| E | 80% total interval coverage | 72 | 79.2% |
| E | 80% margin interval mean width | 72 | 29.7505 |
| E | 80% total interval mean width | 72 | 45.9507 |
| ECW | Margin MAE | 88 | 12.8326 |
| ECW | Total MAE | 88 | 12.7836 |
| ECW | 80% margin interval coverage | 88 | 83.0% |
| ECW | 80% total interval coverage | 88 | 85.2% |
| ECW | 80% margin interval mean width | 88 | 45.1613 |
| ECW | 80% total interval mean width | 88 | 44.1927 |
| FEC | Margin MAE | 97 | 11.4181 |
| FEC | Total MAE | 97 | 12.1863 |
| FEC | 80% margin interval coverage | 97 | 88.7% |
| FEC | 80% total interval coverage | 97 | 78.4% |
| FEC | 80% margin interval mean width | 97 | 42.3996 |
| FEC | 80% total interval mean width | 97 | 39.3057 |
| KBL | Margin MAE | 38 | 7.7432 |
| KBL | Total MAE | 38 | 12.9400 |
| KBL | 80% margin interval coverage | 38 | 89.5% |
| KBL | 80% total interval coverage | 38 | 81.6% |
| KBL | 80% margin interval mean width | 38 | 31.9493 |
| KBL | 80% total interval mean width | 38 | 43.8461 |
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
| UKR | Margin MAE | 23 | 12.1813 |
| UKR | Total MAE | 23 | 10.1534 |
| UKR | 80% margin interval coverage | 23 | 78.3% |
| UKR | 80% total interval coverage | 23 | 87.0% |
| UKR | 80% margin interval mean width | 23 | 32.9287 |
| UKR | 80% total interval mean width | 23 | 40.8383 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 409 | 10 | 6 | 4 |
| ABA | 41 | 0 | 0 | 0 |
| ARG_LNB | 50 | 5 | 4 | 1 |
| E | 72 | 0 | 0 | 0 |
| ECW | 88 | 0 | 0 | 0 |
| FEC | 97 | 0 | 0 | 0 |
| KBL | 38 | 3 | 2 | 1 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 23 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-03T08:05:42.992229+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 1, fixture review: 27, no verified kickoff: 128, pending: 111, scored: 253.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 253 | 54.2% [48.0%, 60.2%] | 1.0049 [0.9561, 1.0535] | 0.5994 [0.5655, 0.6337] |
| Total | Always home | 253 | 42.3% [36.4%, 48.5%] | 19.9315 [17.8837, 22.1157] | 1.1542 [1.0356, 1.2806] |
| Total | Expanding league rate | 253 | 41.1% [35.2%, 47.3%] | 1.1164 [1.0779, 1.1553] | 0.6758 [0.6523, 0.6998] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 21 | 61.9% [40.9%, 79.2%] | 0.9961 [0.7907, 1.2245] | 0.5931 [0.4466, 0.7564] |
| DE1 | Always home | 21 | 47.6% [28.3%, 67.6%] | 18.0917 [9.8682, 24.6706] | 1.0476 [0.5714, 1.4286] |
| DE1 | Expanding league rate | 21 | 47.6% [28.3%, 67.6%] | 1.1654 [0.9774, 1.3865] | 0.7022 [0.5931, 0.8189] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 38 | 50.0% [34.8%, 65.2%] | 1.0312 [0.9280, 1.1287] | 0.6179 [0.5443, 0.6875] |
| EN1 | Always home | 38 | 47.4% [32.5%, 62.7%] | 18.1783 [12.7248, 23.6318] | 1.0526 [0.7368, 1.3684] |
| EN1 | Expanding league rate | 38 | 47.4% [32.5%, 62.7%] | 1.0697 [1.0056, 1.1359] | 0.6457 [0.6010, 0.6912] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 64 | 51.6% [39.6%, 63.4%] | 1.0388 [0.9524, 1.1256] | 0.6219 [0.5602, 0.6823] |
| EN2 | Always home | 64 | 46.9% [35.2%, 58.9%] | 18.3487 [14.0314, 22.6661] | 1.0625 [0.8125, 1.3125] |
| EN2 | Expanding league rate | 64 | 46.9% [35.2%, 58.9%] | 1.1061 [1.0381, 1.1777] | 0.6663 [0.6240, 0.7090] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 28 | 53.6% [35.8%, 70.5%] | 1.0175 [0.8619, 1.1809] | 0.6056 [0.4966, 0.7169] |
| ES1 | Always home | 28 | 28.6% [15.3%, 47.1%] | 24.6706 [18.5029, 29.6047] | 1.4286 [1.0714, 1.7143] |
| ES1 | Expanding league rate | 28 | 14.3% [5.7%, 31.5%] | 1.1864 [1.1258, 1.2484] | 0.7313 [0.6899, 0.7722] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 23 | 52.2% [33.0%, 70.8%] | 1.0342 [0.9046, 1.1698] | 0.6239 [0.5308, 0.7193] |
| FR1 | Always home | 23 | 34.8% [18.8%, 55.1%] | 22.5253 [16.4810, 28.5320] | 1.3043 [0.9543, 1.6522] |
| FR1 | Expanding league rate | 23 | 43.5% [25.6%, 63.2%] | 1.0718 [0.8920, 1.2936] | 0.6442 [0.5398, 0.7657] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 30 | 56.7% [39.2%, 72.6%] | 0.9245 [0.7862, 1.0588] | 0.5426 [0.4439, 0.6374] |
| IT1 | Always home | 30 | 50.0% [33.2%, 66.8%] | 17.2694 [11.5129, 24.1771] | 1.0000 [0.6667, 1.4000] |
| IT1 | Expanding league rate | 30 | 36.7% [21.9%, 54.5%] | 1.0904 [1.0318, 1.1552] | 0.6607 [0.6235, 0.7008] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 29 | 51.7% [34.4%, 68.6%] | 1.0291 [0.8724, 1.1867] | 0.6173 [0.5095, 0.7250] |
| NL1 | Always home | 29 | 31.0% [17.3%, 49.2%] | 23.8198 [17.8649, 29.7748] | 1.3793 [1.0345, 1.7241] |
| NL1 | Expanding league rate | 29 | 41.4% [25.5%, 59.3%] | 1.1243 [1.0170, 1.2309] | 0.6812 [0.6079, 0.7539] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 13 | 61.5% [35.5%, 82.3%] | 0.9481 [0.7514, 1.1439] | 0.5622 [0.4177, 0.7084] |
| PT1 | Always home | 13 | 46.2% [23.2%, 70.9%] | 18.5978 [7.9705, 26.5683] | 1.0769 [0.4615, 1.5385] |
| PT1 | Expanding league rate | 13 | 46.2% [23.2%, 70.9%] | 1.2053 [0.9506, 1.4719] | 0.7326 [0.5712, 0.8938] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 7 | 71.4% [35.9%, 91.8%] | 0.7819 [0.5633, 0.9746] | 0.4443 [0.2866, 0.5833] |
| TR1 | Always home | 7 | 42.9% [15.8%, 75.0%] | 19.7364 [9.8682, 29.6047] | 1.1429 [0.5714, 1.7143] |
| TR1 | Expanding league rate | 7 | 42.9% [15.8%, 75.0%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 38 | 38.5% | 42.1% |
| Total | 40%–50% | 120 | 44.8% | 51.7% |
| Total | 50%–60% | 61 | 54.4% | 57.4% |
| Total | 60%–70% | 24 | 63.5% | 79.2% |
| Total | 70%–80% | 8 | 72.0% | 50.0% |
| Total | 80%–90% | 2 | 82.9% | 50.0% |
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
| DE1 | 80%–90% | 1 | 84.8% | 0.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 6 | 38.3% | 33.3% |
| EN1 | 40%–50% | 22 | 45.7% | 50.0% |
| EN1 | 50%–60% | 8 | 54.8% | 62.5% |
| EN1 | 60%–70% | 2 | 60.5% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 12 | 38.2% | 33.3% |
| EN2 | 40%–50% | 34 | 44.9% | 50.0% |
| EN2 | 50%–60% | 14 | 54.4% | 71.4% |
| EN2 | 60%–70% | 3 | 62.2% | 66.7% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 5 | 38.6% | 40.0% |
| ES1 | 40%–50% | 9 | 44.3% | 55.6% |
| ES1 | 50%–60% | 9 | 54.4% | 44.4% |
| ES1 | 60%–70% | 3 | 63.7% | 100.0% |
| ES1 | 70%–80% | 2 | 72.5% | 50.0% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 14 | 45.5% | 50.0% |
| FR1 | 50%–60% | 4 | 54.4% | 50.0% |
| FR1 | 60%–70% | 2 | 63.0% | 50.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 3 | 38.6% | 33.3% |
| IT1 | 40%–50% | 13 | 44.9% | 46.2% |
| IT1 | 50%–60% | 9 | 55.4% | 55.6% |
| IT1 | 60%–70% | 4 | 64.2% | 100.0% |
| IT1 | 70%–80% | 1 | 75.9% | 100.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 4 | 39.2% | 75.0% |
| NL1 | 40%–50% | 15 | 43.7% | 46.7% |
| NL1 | 50%–60% | 5 | 54.5% | 40.0% |
| NL1 | 60%–70% | 1 | 63.5% | 100.0% |
| NL1 | 70%–80% | 3 | 71.0% | 33.3% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 1 | 38.3% | 100.0% |
| PT1 | 40%–50% | 6 | 43.8% | 50.0% |
| PT1 | 50%–60% | 3 | 53.5% | 33.3% |
| PT1 | 60%–70% | 3 | 63.6% | 100.0% |
| PT1 | 70%–80% | 0 | — | — |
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
| Total | home | 165 | 65.2% | 107 | 42.3% | 43.7% |
| Total | draw | 0 | 0.0% | 59 | 23.3% | 23.6% |
| Total | away | 88 | 34.8% | 87 | 34.4% | 32.7% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 17 | 81.0% | 10 | 47.6% | 46.9% |
| DE1 | draw | 0 | 0.0% | 5 | 23.8% | 21.1% |
| DE1 | away | 4 | 19.0% | 6 | 28.6% | 32.0% |
| EN1 | home | 27 | 71.1% | 18 | 47.4% | 43.9% |
| EN1 | draw | 0 | 0.0% | 11 | 28.9% | 24.7% |
| EN1 | away | 11 | 28.9% | 9 | 23.7% | 31.4% |
| EN2 | home | 41 | 64.1% | 30 | 46.9% | 43.2% |
| EN2 | draw | 0 | 0.0% | 16 | 25.0% | 24.6% |
| EN2 | away | 23 | 35.9% | 18 | 28.1% | 32.2% |
| ES1 | home | 17 | 60.7% | 8 | 28.6% | 45.6% |
| ES1 | draw | 0 | 0.0% | 6 | 21.4% | 23.5% |
| ES1 | away | 11 | 39.3% | 14 | 50.0% | 31.0% |
| FR1 | home | 17 | 73.9% | 8 | 34.8% | 41.7% |
| FR1 | draw | 0 | 0.0% | 3 | 13.0% | 24.3% |
| FR1 | away | 6 | 26.1% | 12 | 52.2% | 34.0% |
| IT1 | home | 15 | 50.0% | 15 | 50.0% | 42.2% |
| IT1 | draw | 0 | 0.0% | 7 | 23.3% | 23.7% |
| IT1 | away | 15 | 50.0% | 8 | 26.7% | 34.1% |
| NL1 | home | 16 | 55.2% | 9 | 31.0% | 43.0% |
| NL1 | draw | 0 | 0.0% | 7 | 24.1% | 21.1% |
| NL1 | away | 13 | 44.8% | 13 | 44.8% | 35.9% |
| PT1 | home | 10 | 76.9% | 6 | 46.2% | 46.6% |
| PT1 | draw | 0 | 0.0% | 4 | 30.8% | 24.7% |
| PT1 | away | 3 | 23.1% | 3 | 23.1% | 28.7% |
| TR1 | home | 5 | 71.4% | 3 | 42.9% | 39.4% |
| TR1 | draw | 0 | 0.0% | 0 | 0.0% | 23.5% |
| TR1 | away | 2 | 28.6% | 4 | 57.1% | 37.1% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 89 | 0 | 18 |
| Total | draw | 37 | 0 | 22 |
| Total | away | 39 | 0 | 48 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 10 | 0 | 0 |
| DE1 | draw | 4 | 0 | 1 |
| DE1 | away | 3 | 0 | 3 |
| EN1 | home | 15 | 0 | 3 |
| EN1 | draw | 7 | 0 | 4 |
| EN1 | away | 5 | 0 | 4 |
| EN2 | home | 23 | 0 | 7 |
| EN2 | draw | 10 | 0 | 6 |
| EN2 | away | 8 | 0 | 10 |
| ES1 | home | 7 | 0 | 1 |
| ES1 | draw | 4 | 0 | 2 |
| ES1 | away | 6 | 0 | 8 |
| FR1 | home | 7 | 0 | 1 |
| FR1 | draw | 3 | 0 | 0 |
| FR1 | away | 7 | 0 | 5 |
| IT1 | home | 11 | 0 | 4 |
| IT1 | draw | 2 | 0 | 5 |
| IT1 | away | 2 | 0 | 6 |
| NL1 | home | 7 | 0 | 2 |
| NL1 | draw | 4 | 0 | 3 |
| NL1 | away | 5 | 0 | 8 |
| PT1 | home | 6 | 0 | 0 |
| PT1 | draw | 3 | 0 | 1 |
| PT1 | away | 1 | 0 | 2 |
| TR1 | home | 3 | 0 | 0 |
| TR1 | draw | 0 | 0 | 0 |
| TR1 | away | 2 | 0 | 2 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 27 | 17.6% | 18.5% |
| Total | 20%–30% | 224 | 24.4% | 23.7% |
| Total | 30%–40% | 1 | 30.7% | 0.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 5 | 17.7% | 40.0% |
| DE1 | 20%–30% | 14 | 22.4% | 14.3% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 38 | 24.7% | 28.9% |
| EN2 | 10%–20% | 3 | 18.6% | 33.3% |
| EN2 | 20%–30% | 61 | 24.9% | 24.6% |
| ES1 | 10%–20% | 4 | 17.7% | 0.0% |
| ES1 | 20%–30% | 24 | 24.4% | 25.0% |
| FR1 | 10%–20% | 1 | 19.0% | 0.0% |
| FR1 | 20%–30% | 22 | 24.5% | 13.6% |
| IT1 | 10%–20% | 3 | 17.5% | 0.0% |
| IT1 | 20%–30% | 27 | 24.4% | 25.9% |
| NL1 | 10%–20% | 8 | 16.7% | 25.0% |
| NL1 | 20%–30% | 21 | 22.7% | 23.8% |
| PT1 | 10%–20% | 2 | 18.9% | 0.0% |
| PT1 | 20%–30% | 11 | 25.7% | 36.4% |
| TR1 | 10%–20% | 1 | 16.8% | 0.0% |
| TR1 | 20%–30% | 6 | 24.6% | 0.0% |
