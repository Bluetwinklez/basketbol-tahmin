# Live forecast scorecard

Data cutoff (UTC) **2026-12-07T20:06:51.406185+00:00**.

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

Ledger cutoff (UTC) **2026-12-07T20:06:14.934411+00:00**.
Class order is home, away.
Ledger availability: pending: 153, scored: 456.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 456 | 69.7% [65.4%, 73.8%] | 0.5669 [0.5305, 0.6021] | 0.1948 [0.1792, 0.2102] |
| Total | Always home | 456 | 58.3% [53.8%, 62.8%] | 14.3912 [12.8006, 16.0575] | 0.4167 [0.3706, 0.4649] |
| Total | Expanding league rate | 456 | 53.7% [49.1%, 58.3%] | 0.7008 [0.6850, 0.7177] | 0.2532 [0.2456, 0.2611] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 49 | 69.4% [55.5%, 80.5%] | 0.5475 [0.4337, 0.6612] | 0.1873 [0.1367, 0.2373] |
| ABA | Always home | 49 | 61.2% [47.2%, 73.6%] | 13.3926 [8.4585, 18.3267] | 0.3878 [0.2449, 0.5306] |
| ABA | Expanding league rate | 49 | 61.2% [47.2%, 73.6%] | 0.6740 [0.6210, 0.7276] | 0.2405 [0.2148, 0.2667] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 54 | 66.7% [53.4%, 77.8%] | 0.5876 [0.5092, 0.6772] | 0.2012 [0.1649, 0.2430] |
| ARG_LNB | Always home | 54 | 61.1% [47.8%, 73.0%] | 13.4317 [8.9545, 17.9090] | 0.3889 [0.2593, 0.5185] |
| ARG_LNB | Expanding league rate | 54 | 63.0% [49.6%, 74.6%] | 0.6770 [0.6411, 0.7173] | 0.2419 [0.2243, 0.2618] |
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
| KBL | Model | 49 | 57.1% [43.3%, 70.0%] | 0.6876 [0.6194, 0.7641] | 0.2464 [0.2140, 0.2826] |
| KBL | Always home | 49 | 57.1% [43.3%, 70.0%] | 14.8023 [10.5555, 19.7364] | 0.4286 [0.3056, 0.5714] |
| KBL | Expanding league rate | 49 | 59.2% [45.2%, 71.8%] | 0.6874 [0.6526, 0.7235] | 0.2471 [0.2299, 0.2649] |
| KBL | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 27 | 66.7% [47.8%, 81.4%] | 0.5398 [0.4287, 0.6578] | 0.1826 [0.1331, 0.2363] |
| UKR | Always home | 27 | 66.7% [47.8%, 81.4%] | 11.5129 [5.1169, 17.9090] | 0.3333 [0.1481, 0.5185] |
| UKR | Expanding league rate | 27 | 59.3% [40.7%, 75.5%] | 0.6759 [0.6145, 0.7423] | 0.2415 [0.2114, 0.2741] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 135 | 54.9% | 57.0% |
| Total | 60%–70% | 134 | 64.9% | 63.4% |
| Total | 70%–80% | 97 | 75.5% | 75.3% |
| Total | 80%–90% | 59 | 85.1% | 88.1% |
| Total | 90%–100% | 31 | 94.5% | 100.0% |
| ABA | 50%–60% | 11 | 55.2% | 54.5% |
| ABA | 60%–70% | 13 | 64.4% | 53.8% |
| ABA | 70%–80% | 13 | 75.7% | 69.2% |
| ABA | 80%–90% | 9 | 86.8% | 100.0% |
| ABA | 90%–100% | 3 | 93.2% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 17 | 64.0% | 64.7% |
| ARG_LNB | 70%–80% | 16 | 75.6% | 87.5% |
| ARG_LNB | 80%–90% | 2 | 85.3% | 100.0% |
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
| KBL | 50%–60% | 29 | 55.0% | 51.7% |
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
| UKR | 70%–80% | 4 | 74.8% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 456 | 10.7178 |
| Total | Total MAE | 456 | 13.7757 |
| Total | 80% margin interval coverage | 456 | 82.9% |
| Total | 80% total interval coverage | 456 | 78.5% |
| Total | 80% margin interval mean width | 456 | 36.3518 |
| Total | 80% total interval mean width | 456 | 42.8454 |
| ABA | Margin MAE | 49 | 8.6506 |
| ABA | Total MAE | 49 | 14.4461 |
| ABA | 80% margin interval coverage | 49 | 77.6% |
| ABA | 80% total interval coverage | 49 | 73.5% |
| ABA | 80% margin interval mean width | 49 | 28.9997 |
| ABA | 80% total interval mean width | 49 | 45.4323 |
| ARG_LNB | Margin MAE | 54 | 9.0547 |
| ARG_LNB | Total MAE | 54 | 16.3874 |
| ARG_LNB | 80% margin interval coverage | 54 | 85.2% |
| ARG_LNB | 80% total interval coverage | 54 | 64.8% |
| ARG_LNB | 80% margin interval mean width | 54 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 54 | 39.7370 |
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
| KBL | Margin MAE | 49 | 8.5325 |
| KBL | Total MAE | 49 | 13.0752 |
| KBL | 80% margin interval coverage | 49 | 83.7% |
| KBL | 80% total interval coverage | 49 | 79.6% |
| KBL | 80% margin interval mean width | 49 | 31.9162 |
| KBL | 80% total interval mean width | 49 | 43.8789 |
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
| UKR | Margin MAE | 27 | 11.9958 |
| UKR | Total MAE | 27 | 10.7022 |
| UKR | 80% margin interval coverage | 27 | 77.8% |
| UKR | 80% total interval coverage | 27 | 88.9% |
| UKR | 80% margin interval mean width | 27 | 32.9898 |
| UKR | 80% total interval mean width | 27 | 40.9025 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 456 | 14 | 8 | 6 |
| ABA | 49 | 0 | 0 | 0 |
| ARG_LNB | 54 | 5 | 4 | 1 |
| E | 82 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 97 | 0 | 0 | 0 |
| KBL | 49 | 7 | 4 | 3 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 27 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-07T20:06:51.406185+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 93, scored: 340.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 340 | 51.8% [46.5%, 57.0%] | 1.0185 [0.9768, 1.0621] | 0.6086 [0.5789, 0.6388] |
| Total | Always home | 340 | 42.1% [36.9%, 47.4%] | 20.0122 [18.0821, 21.7391] | 1.1588 [1.0471, 1.2588] |
| Total | Expanding league rate | 340 | 40.0% [34.9%, 45.3%] | 1.1173 [1.0834, 1.1501] | 0.6766 [0.6555, 0.6963] |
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
| EN2 | Model | 76 | 51.3% [40.3%, 62.2%] | 1.0525 [0.9771, 1.1273] | 0.6322 [0.5795, 0.6851] |
| EN2 | Always home | 76 | 46.1% [35.3%, 57.2%] | 18.6328 [14.5426, 22.2684] | 1.0789 [0.8421, 1.2895] |
| EN2 | Expanding league rate | 76 | 46.1% [35.3%, 57.2%] | 1.1049 [1.0397, 1.1690] | 0.6660 [0.6260, 0.7060] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 38 | 50.0% [34.8%, 65.2%] | 1.0154 [0.8864, 1.1539] | 0.6061 [0.5170, 0.7008] |
| ES1 | Always home | 38 | 31.6% [19.1%, 47.5%] | 23.6318 [18.1783, 28.1764] | 1.3684 [1.0526, 1.6316] |
| ES1 | Expanding league rate | 38 | 18.4% [9.2%, 33.4%] | 1.1663 [1.1053, 1.2327] | 0.7163 [0.6759, 0.7596] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 33 | 54.5% [38.0%, 70.2%] | 1.0157 [0.8880, 1.1451] | 0.6100 [0.5183, 0.7009] |
| FR1 | Always home | 33 | 36.4% [22.2%, 53.4%] | 21.9792 [16.7461, 27.2124] | 1.2727 [0.9697, 1.5758] |
| FR1 | Expanding league rate | 33 | 42.4% [27.2%, 59.2%] | 1.0559 [0.9092, 1.2212] | 0.6392 [0.5524, 0.7302] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 40 | 52.5% [37.5%, 67.1%] | 0.9828 [0.8558, 1.1190] | 0.5803 [0.4910, 0.6748] |
| IT1 | Always home | 40 | 47.5% [32.9%, 62.5%] | 18.1329 [12.9520, 23.3137] | 1.0500 [0.7500, 1.3500] |
| IT1 | Expanding league rate | 40 | 37.5% [24.2%, 53.0%] | 1.0872 [1.0267, 1.1504] | 0.6580 [0.6181, 0.6980] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 37 | 51.4% [35.9%, 66.6%] | 1.0514 [0.8974, 1.2119] | 0.6295 [0.5260, 0.7363] |
| NL1 | Always home | 37 | 35.1% [21.8%, 51.2%] | 22.4035 [16.8026, 27.0709] | 1.2973 [0.9730, 1.5676] |
| NL1 | Expanding league rate | 37 | 37.8% [24.1%, 53.9%] | 1.1233 [1.0233, 1.2275] | 0.6801 [0.6137, 0.7474] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 21 | 57.1% [36.5%, 75.5%] | 0.9386 [0.7754, 1.1029] | 0.5551 [0.4383, 0.6740] |
| PT1 | Always home | 21 | 47.6% [28.3%, 67.6%] | 18.0917 [11.5129, 24.6706] | 1.0476 [0.6667, 1.4286] |
| PT1 | Expanding league rate | 21 | 47.6% [28.3%, 67.6%] | 1.1601 [1.0097, 1.3187] | 0.7042 [0.6045, 0.8073] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 17 | 58.8% [36.0%, 78.4%] | 0.9220 [0.7275, 1.1283] | 0.5411 [0.4013, 0.6897] |
| TR1 | Always home | 17 | 41.2% [21.6%, 64.0%] | 20.3169 [12.1902, 28.4437] | 1.1765 [0.7059, 1.6471] |
| TR1 | Expanding league rate | 17 | 35.3% [17.3%, 58.7%] | 1.2485 [1.0745, 1.4383] | 0.7477 [0.6574, 0.8459] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 46 | 38.4% | 41.3% |
| Total | 40%–50% | 156 | 44.8% | 47.4% |
| Total | 50%–60% | 86 | 54.4% | 54.7% |
| Total | 60%–70% | 38 | 64.0% | 73.7% |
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
| EN2 | 30%–40% | 16 | 38.0% | 43.8% |
| EN2 | 40%–50% | 39 | 44.9% | 48.7% |
| EN2 | 50%–60% | 16 | 54.4% | 68.8% |
| EN2 | 60%–70% | 4 | 62.3% | 50.0% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 6 | 38.3% | 33.3% |
| ES1 | 40%–50% | 15 | 44.9% | 46.7% |
| ES1 | 50%–60% | 11 | 54.6% | 45.5% |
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
| IT1 | 30%–40% | 3 | 38.6% | 33.3% |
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
| PT1 | 40%–50% | 10 | 43.7% | 50.0% |
| PT1 | 50%–60% | 4 | 52.8% | 25.0% |
| PT1 | 60%–70% | 4 | 64.2% | 100.0% |
| PT1 | 70%–80% | 1 | 79.9% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 3 | 38.9% | 33.3% |
| TR1 | 40%–50% | 6 | 43.6% | 50.0% |
| TR1 | 50%–60% | 2 | 54.9% | 50.0% |
| TR1 | 60%–70% | 5 | 64.1% | 80.0% |
| TR1 | 70%–80% | 1 | 72.5% | 100.0% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 224 | 65.9% | 143 | 42.1% | 43.9% |
| Total | draw | 0 | 0.0% | 88 | 25.9% | 23.5% |
| Total | away | 116 | 34.1% | 109 | 32.1% | 32.6% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 24 | 80.0% | 15 | 50.0% | 48.5% |
| DE1 | draw | 0 | 0.0% | 6 | 20.0% | 20.8% |
| DE1 | away | 6 | 20.0% | 9 | 30.0% | 30.7% |
| EN1 | home | 34 | 70.8% | 20 | 41.7% | 43.7% |
| EN1 | draw | 0 | 0.0% | 17 | 35.4% | 24.8% |
| EN1 | away | 14 | 29.2% | 11 | 22.9% | 31.5% |
| EN2 | home | 50 | 65.8% | 35 | 46.1% | 43.1% |
| EN2 | draw | 0 | 0.0% | 20 | 26.3% | 24.6% |
| EN2 | away | 26 | 34.2% | 21 | 27.6% | 32.2% |
| ES1 | home | 26 | 68.4% | 12 | 31.6% | 46.0% |
| ES1 | draw | 0 | 0.0% | 9 | 23.7% | 23.8% |
| ES1 | away | 12 | 31.6% | 17 | 44.7% | 30.2% |
| FR1 | home | 25 | 75.8% | 12 | 36.4% | 44.3% |
| FR1 | draw | 0 | 0.0% | 5 | 15.2% | 23.7% |
| FR1 | away | 8 | 24.2% | 16 | 48.5% | 32.0% |
| IT1 | home | 20 | 50.0% | 19 | 47.5% | 41.5% |
| IT1 | draw | 0 | 0.0% | 10 | 25.0% | 23.6% |
| IT1 | away | 20 | 50.0% | 11 | 27.5% | 34.9% |
| NL1 | home | 19 | 51.4% | 13 | 35.1% | 41.5% |
| NL1 | draw | 0 | 0.0% | 9 | 24.3% | 20.9% |
| NL1 | away | 18 | 48.6% | 15 | 40.5% | 37.6% |
| PT1 | home | 14 | 66.7% | 10 | 47.6% | 43.5% |
| PT1 | draw | 0 | 0.0% | 7 | 33.3% | 24.5% |
| PT1 | away | 7 | 33.3% | 4 | 19.0% | 32.1% |
| TR1 | home | 12 | 70.6% | 7 | 41.2% | 45.3% |
| TR1 | draw | 0 | 0.0% | 5 | 29.4% | 22.9% |
| TR1 | away | 5 | 29.4% | 5 | 29.4% | 31.8% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 117 | 0 | 26 |
| Total | draw | 57 | 0 | 31 |
| Total | away | 50 | 0 | 59 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 14 | 0 | 1 |
| DE1 | draw | 5 | 0 | 1 |
| DE1 | away | 5 | 0 | 4 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 11 | 0 | 6 |
| EN1 | away | 7 | 0 | 4 |
| EN2 | home | 27 | 0 | 8 |
| EN2 | draw | 14 | 0 | 6 |
| EN2 | away | 9 | 0 | 12 |
| ES1 | home | 11 | 0 | 1 |
| ES1 | draw | 6 | 0 | 3 |
| ES1 | away | 9 | 0 | 8 |
| FR1 | home | 11 | 0 | 1 |
| FR1 | draw | 5 | 0 | 0 |
| FR1 | away | 9 | 0 | 7 |
| IT1 | home | 13 | 0 | 6 |
| IT1 | draw | 4 | 0 | 6 |
| IT1 | away | 3 | 0 | 8 |
| NL1 | home | 9 | 0 | 4 |
| NL1 | draw | 5 | 0 | 4 |
| NL1 | away | 5 | 0 | 10 |
| PT1 | home | 9 | 0 | 1 |
| PT1 | draw | 4 | 0 | 3 |
| PT1 | away | 1 | 0 | 3 |
| TR1 | home | 7 | 0 | 0 |
| TR1 | draw | 3 | 0 | 2 |
| TR1 | away | 2 | 0 | 3 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 42 | 17.5% | 16.7% |
| Total | 20%–30% | 294 | 24.4% | 26.9% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 8 | 16.7% | 25.0% |
| DE1 | 20%–30% | 20 | 22.6% | 15.0% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 48 | 24.8% | 35.4% |
| EN2 | 10%–20% | 3 | 18.6% | 33.3% |
| EN2 | 20%–30% | 73 | 24.9% | 26.0% |
| ES1 | 10%–20% | 5 | 17.2% | 0.0% |
| ES1 | 20%–30% | 31 | 24.4% | 25.8% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 31 | 24.0% | 16.1% |
| IT1 | 10%–20% | 4 | 17.9% | 25.0% |
| IT1 | 20%–30% | 36 | 24.2% | 25.0% |
| NL1 | 10%–20% | 11 | 17.0% | 18.2% |
| NL1 | 20%–30% | 26 | 22.5% | 26.9% |
| PT1 | 10%–20% | 4 | 17.4% | 0.0% |
| PT1 | 20%–30% | 17 | 26.1% | 41.2% |
| TR1 | 10%–20% | 5 | 18.4% | 20.0% |
| TR1 | 20%–30% | 12 | 24.8% | 33.3% |
