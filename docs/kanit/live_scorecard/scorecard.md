# Live forecast scorecard

Data cutoff (UTC) **2026-12-04T15:17:12.141742+00:00**.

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

Ledger cutoff (UTC) **2026-12-04T15:16:29.469931+00:00**.
Class order is home, away.
Ledger availability: pending: 148, scored: 431.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 431 | 69.6% [65.1%, 73.8%] | 0.5693 [0.5334, 0.6043] | 0.1958 [0.1799, 0.2110] |
| Total | Always home | 431 | 58.2% [53.5%, 62.8%] | 14.4245 [12.8218, 15.9471] | 0.4176 [0.3712, 0.4617] |
| Total | Expanding league rate | 431 | 53.4% [48.6%, 58.0%] | 0.7032 [0.6863, 0.7208] | 0.2544 [0.2464, 0.2624] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 41 | 68.3% [53.0%, 80.4%] | 0.5496 [0.4314, 0.6811] | 0.1889 [0.1364, 0.2476] |
| ABA | Always home | 41 | 61.0% [45.7%, 74.3%] | 13.4785 [8.4241, 18.5330] | 0.3902 [0.2439, 0.5366] |
| ABA | Expanding league rate | 41 | 61.0% [45.7%, 74.3%] | 0.6763 [0.6159, 0.7330] | 0.2416 [0.2123, 0.2692] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 51 | 64.7% [51.0%, 76.4%] | 0.6043 [0.5263, 0.6929] | 0.2086 [0.1734, 0.2497] |
| ARG_LNB | Always home | 51 | 58.8% [45.2%, 71.2%] | 14.2218 [9.4812, 18.9625] | 0.4118 [0.2745, 0.5490] |
| ARG_LNB | Expanding league rate | 51 | 60.8% [47.1%, 73.0%] | 0.6864 [0.6509, 0.7275] | 0.2466 [0.2291, 0.2666] |
| ARG_LNB | Market (no market data) | 0 | — | — | — |
| E | Model | 79 | 58.2% [47.2%, 68.5%] | 0.6517 [0.5658, 0.7385] | 0.2325 [0.1939, 0.2714] |
| E | Always home | 79 | 53.2% [42.3%, 63.8%] | 16.1764 [12.2416, 19.6740] | 0.4684 [0.3544, 0.5696] |
| E | Expanding league rate | 79 | 53.2% [42.3%, 63.8%] | 0.6976 [0.6780, 0.7187] | 0.2522 [0.2424, 0.2626] |
| E | Market (no market data) | 0 | — | — | — |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 97 | 72.2% [62.5%, 80.1%] | 0.5802 [0.5042, 0.6609] | 0.1983 [0.1647, 0.2338] |
| FEC | Always home | 97 | 62.9% [53.0%, 71.8%] | 12.8185 [9.6139, 16.0231] | 0.3711 [0.2784, 0.4639] |
| FEC | Expanding league rate | 97 | 61.9% [51.9%, 70.9%] | 0.6928 [0.6391, 0.7454] | 0.2474 [0.2229, 0.2707] |
| FEC | Market (no market data) | 0 | — | — | — |
| KBL | Model | 42 | 59.5% [44.5%, 73.0%] | 0.6828 [0.6085, 0.7627] | 0.2439 [0.2084, 0.2815] |
| KBL | Always home | 42 | 59.5% [44.5%, 73.0%] | 13.9800 [9.0459, 18.9141] | 0.4048 [0.2619, 0.5476] |
| KBL | Expanding league rate | 42 | 61.9% [46.8%, 75.0%] | 0.6810 [0.6452, 0.7194] | 0.2439 [0.2264, 0.2626] |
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
| Total | 50%–60% | 128 | 54.8% | 57.8% |
| Total | 60%–70% | 126 | 64.9% | 62.7% |
| Total | 70%–80% | 92 | 75.5% | 75.0% |
| Total | 80%–90% | 57 | 85.1% | 87.7% |
| Total | 90%–100% | 28 | 94.7% | 100.0% |
| ABA | 50%–60% | 10 | 55.1% | 60.0% |
| ABA | 60%–70% | 10 | 64.5% | 40.0% |
| ABA | 70%–80% | 11 | 75.8% | 72.7% |
| ABA | 80%–90% | 8 | 87.4% | 100.0% |
| ABA | 90%–100% | 2 | 94.1% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 16 | 64.0% | 62.5% |
| ARG_LNB | 70%–80% | 15 | 75.7% | 86.7% |
| ARG_LNB | 80%–90% | 1 | 82.7% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 23 | 55.2% | 52.2% |
| E | 60%–70% | 23 | 65.3% | 34.8% |
| E | 70%–80% | 23 | 75.0% | 73.9% |
| E | 80%–90% | 9 | 84.2% | 88.9% |
| E | 90%–100% | 1 | 92.5% | 100.0% |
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
| KBL | 50%–60% | 24 | 55.0% | 54.2% |
| KBL | 60%–70% | 13 | 64.0% | 76.9% |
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
| Total | Margin MAE | 431 | 10.7604 |
| Total | Total MAE | 431 | 13.8303 |
| Total | 80% margin interval coverage | 431 | 83.5% |
| Total | 80% total interval coverage | 431 | 78.2% |
| Total | 80% margin interval mean width | 431 | 36.6653 |
| Total | 80% total interval mean width | 431 | 42.7933 |
| ABA | Margin MAE | 41 | 9.0122 |
| ABA | Total MAE | 41 | 14.9394 |
| ABA | 80% margin interval coverage | 41 | 75.6% |
| ABA | 80% total interval coverage | 41 | 70.7% |
| ABA | 80% margin interval mean width | 41 | 28.9872 |
| ABA | 80% total interval mean width | 41 | 45.4317 |
| ARG_LNB | Margin MAE | 51 | 9.2270 |
| ARG_LNB | Total MAE | 51 | 16.8296 |
| ARG_LNB | 80% margin interval coverage | 51 | 84.3% |
| ARG_LNB | 80% total interval coverage | 51 | 62.7% |
| ARG_LNB | 80% margin interval mean width | 51 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 51 | 39.7370 |
| E | Margin MAE | 79 | 10.1360 |
| E | Total MAE | 79 | 16.2610 |
| E | 80% margin interval coverage | 79 | 81.0% |
| E | 80% total interval coverage | 79 | 79.7% |
| E | 80% margin interval mean width | 79 | 29.7505 |
| E | 80% total interval mean width | 79 | 45.9507 |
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
| KBL | Margin MAE | 42 | 7.6302 |
| KBL | Total MAE | 42 | 12.7424 |
| KBL | 80% margin interval coverage | 42 | 90.5% |
| KBL | 80% total interval coverage | 42 | 81.0% |
| KBL | 80% margin interval mean width | 42 | 31.9353 |
| KBL | 80% total interval mean width | 42 | 43.8600 |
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
| Total | 431 | 12 | 7 | 5 |
| ABA | 41 | 0 | 0 | 0 |
| ARG_LNB | 51 | 5 | 4 | 1 |
| E | 79 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 97 | 0 | 0 | 0 |
| KBL | 42 | 5 | 3 | 2 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 23 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-04T15:17:12.141742+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 1, fixture review: 27, no verified kickoff: 128, pending: 114, scored: 254.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 254 | 53.9% [47.8%, 60.0%] | 1.0060 [0.9600, 1.0531] | 0.6001 [0.5676, 0.6333] |
| Total | Always home | 254 | 42.1% [36.2%, 48.3%] | 19.9890 [17.9493, 22.0287] | 1.1575 [1.0394, 1.2756] |
| Total | Expanding league rate | 254 | 40.9% [35.1%, 47.1%] | 1.1170 [1.0786, 1.1554] | 0.6763 [0.6525, 0.6990] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 21 | 61.9% [40.9%, 79.2%] | 0.9961 [0.7907, 1.2245] | 0.5931 [0.4466, 0.7564] |
| DE1 | Always home | 21 | 47.6% [28.3%, 67.6%] | 18.0917 [9.8682, 24.6706] | 1.0476 [0.5714, 1.4286] |
| DE1 | Expanding league rate | 21 | 47.6% [28.3%, 67.6%] | 1.1654 [0.9774, 1.3865] | 0.7022 [0.5931, 0.8189] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 39 | 48.7% [33.9%, 63.8%] | 1.0373 [0.9333, 1.1407] | 0.6221 [0.5498, 0.6956] |
| EN1 | Always home | 39 | 46.2% [31.6%, 61.4%] | 18.5978 [13.2841, 23.9115] | 1.0769 [0.7692, 1.3846] |
| EN1 | Expanding league rate | 39 | 46.2% [31.6%, 61.4%] | 1.0744 [1.0077, 1.1407] | 0.6495 [0.6014, 0.6955] |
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
| Total | 40%–50% | 121 | 44.8% | 51.2% |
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
| EN1 | 40%–50% | 23 | 45.5% | 47.8% |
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
| Total | home | 166 | 65.4% | 107 | 42.1% | 43.7% |
| Total | draw | 0 | 0.0% | 60 | 23.6% | 23.6% |
| Total | away | 88 | 34.6% | 87 | 34.3% | 32.7% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 17 | 81.0% | 10 | 47.6% | 46.9% |
| DE1 | draw | 0 | 0.0% | 5 | 23.8% | 21.1% |
| DE1 | away | 4 | 19.0% | 6 | 28.6% | 32.0% |
| EN1 | home | 28 | 71.8% | 18 | 46.2% | 43.8% |
| EN1 | draw | 0 | 0.0% | 12 | 30.8% | 24.8% |
| EN1 | away | 11 | 28.2% | 9 | 23.1% | 31.4% |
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
| Total | draw | 38 | 0 | 22 |
| Total | away | 39 | 0 | 48 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 10 | 0 | 0 |
| DE1 | draw | 4 | 0 | 1 |
| DE1 | away | 3 | 0 | 3 |
| EN1 | home | 15 | 0 | 3 |
| EN1 | draw | 8 | 0 | 4 |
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
| Total | 20%–30% | 225 | 24.4% | 24.0% |
| Total | 30%–40% | 1 | 30.7% | 0.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 5 | 17.7% | 40.0% |
| DE1 | 20%–30% | 14 | 22.4% | 14.3% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 39 | 24.8% | 30.8% |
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
