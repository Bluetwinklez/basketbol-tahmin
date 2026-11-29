# Live forecast scorecard

Data cutoff (UTC) **2026-11-29T09:58:57.079937+00:00**.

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

Ledger cutoff (UTC) **2026-11-29T09:58:11.778290+00:00**.
Class order is home, away.
Ledger availability: pending: 126, scored: 394.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 394 | 69.0% [64.3%, 73.4%] | 0.5790 [0.5407, 0.6169] | 0.1997 [0.1834, 0.2160] |
| Total | Always home | 394 | 57.9% [52.9%, 62.6%] | 14.5519 [12.8863, 16.2174] | 0.4213 [0.3731, 0.4695] |
| Total | Expanding league rate | 394 | 55.1% [50.1%, 59.9%] | 0.7002 [0.6831, 0.7183] | 0.2528 [0.2448, 0.2612] |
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
| ECW | Model | 74 | 83.8% [73.8%, 90.5%] | 0.4636 [0.3622, 0.5722] | 0.1519 [0.1114, 0.1957] |
| ECW | Always home | 74 | 48.6% [37.6%, 59.8%] | 17.7361 [14.0022, 21.4701] | 0.5135 [0.4054, 0.6216] |
| ECW | Expanding league rate | 74 | 35.1% [25.2%, 46.5%] | 0.7532 [0.7164, 0.7887] | 0.2794 [0.2615, 0.2967] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 96 | 72.9% [63.3%, 80.8%] | 0.5752 [0.4988, 0.6582] | 0.1959 [0.1618, 0.2320] |
| FEC | Always home | 96 | 63.5% [53.6%, 72.5%] | 12.5923 [9.3543, 16.1901] | 0.3646 [0.2708, 0.4688] |
| FEC | Expanding league rate | 96 | 62.5% [52.5%, 71.5%] | 0.6896 [0.6353, 0.7449] | 0.2458 [0.2214, 0.2703] |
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
| Total | 50%–60% | 117 | 54.9% | 58.1% |
| Total | 60%–70% | 119 | 64.8% | 62.2% |
| Total | 70%–80% | 86 | 75.6% | 75.6% |
| Total | 80%–90% | 49 | 85.1% | 85.7% |
| Total | 90%–100% | 23 | 95.0% | 100.0% |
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
| ECW | 50%–60% | 17 | 54.7% | 82.4% |
| ECW | 60%–70% | 14 | 64.4% | 78.6% |
| ECW | 70%–80% | 11 | 76.8% | 81.8% |
| ECW | 80%–90% | 16 | 85.0% | 75.0% |
| ECW | 90%–100% | 16 | 95.6% | 100.0% |
| FEC | 50%–60% | 25 | 54.6% | 64.0% |
| FEC | 60%–70% | 34 | 65.3% | 73.5% |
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
| Total | Margin MAE | 394 | 10.6757 |
| Total | Total MAE | 394 | 13.6528 |
| Total | 80% margin interval coverage | 394 | 84.0% |
| Total | 80% total interval coverage | 394 | 78.7% |
| Total | 80% margin interval mean width | 394 | 36.3424 |
| Total | 80% total interval mean width | 394 | 42.6590 |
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
| ECW | Margin MAE | 74 | 13.3383 |
| ECW | Total MAE | 74 | 12.0383 |
| ECW | 80% margin interval coverage | 74 | 82.4% |
| ECW | 80% total interval coverage | 74 | 89.2% |
| ECW | 80% margin interval mean width | 74 | 45.2391 |
| ECW | 80% total interval mean width | 74 | 44.2005 |
| FEC | Margin MAE | 96 | 11.3225 |
| FEC | Total MAE | 96 | 12.1700 |
| FEC | 80% margin interval coverage | 96 | 88.5% |
| FEC | 80% total interval coverage | 96 | 78.1% |
| FEC | 80% margin interval mean width | 96 | 42.3996 |
| FEC | 80% total interval mean width | 96 | 39.3057 |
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
| Total | 394 | 10 | 6 | 4 |
| ABA | 41 | 0 | 0 | 0 |
| ARG_LNB | 50 | 5 | 4 | 1 |
| E | 72 | 0 | 0 | 0 |
| ECW | 74 | 0 | 0 | 0 |
| FEC | 96 | 0 | 0 | 0 |
| KBL | 38 | 3 | 2 | 1 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 23 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-11-29T09:58:57.079937+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 1, fixture review: 27, no verified kickoff: 128, pending: 112, scored: 211, scored without observation: 1.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 211 | 54.5% [47.8%, 61.1%] | 1.0086 [0.9577, 1.0616] | 0.6019 [0.5660, 0.6392] |
| Total | Always home | 211 | 43.6% [37.1%, 50.3%] | 19.4792 [17.1875, 21.7709] | 1.1280 [0.9953, 1.2607] |
| Total | Expanding league rate | 211 | 40.3% [33.9%, 47.0%] | 1.1308 [1.0909, 1.1728] | 0.6852 [0.6609, 0.7100] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 18 | 72.2% [49.1%, 87.5%] | 0.9262 [0.7056, 1.1796] | 0.5433 [0.3853, 0.7235] |
| DE1 | Always home | 18 | 55.6% [33.7%, 75.4%] | 15.3506 [7.6753, 23.0259] | 0.8889 [0.4444, 1.3333] |
| DE1 | Expanding league rate | 18 | 55.6% [33.7%, 75.4%] | 1.1336 [0.9264, 1.3530] | 0.6765 [0.5531, 0.7976] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 23 | 47.8% [29.2%, 67.0%] | 1.0452 [0.9197, 1.1751] | 0.6296 [0.5407, 0.7213] |
| EN1 | Always home | 23 | 52.2% [33.0%, 70.8%] | 16.5185 [9.0101, 24.0270] | 0.9565 [0.5217, 1.3913] |
| EN1 | Expanding league rate | 23 | 52.2% [33.0%, 70.8%] | 1.0724 [1.0086, 1.1397] | 0.6472 [0.6043, 0.6907] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 63 | 50.8% [38.8%, 62.7%] | 1.0443 [0.9649, 1.1295] | 0.6258 [0.5695, 0.6854] |
| EN2 | Always home | 63 | 46.0% [34.3%, 58.2%] | 18.6400 [14.2541, 23.0259] | 1.0794 [0.8254, 1.3333] |
| EN2 | Expanding league rate | 63 | 46.0% [34.3%, 58.2%] | 1.1119 [1.0444, 1.1893] | 0.6703 [0.6291, 0.7157] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 24 | 58.3% [38.8%, 75.5%] | 1.0116 [0.8376, 1.1897] | 0.6000 [0.4805, 0.7216] |
| ES1 | Always home | 24 | 33.3% [18.0%, 53.3%] | 23.0259 [15.8303, 28.7823] | 1.3333 [0.9167, 1.6667] |
| ES1 | Expanding league rate | 24 | 16.7% [6.7%, 35.9%] | 1.1959 [1.1239, 1.2663] | 0.7365 [0.6888, 0.7829] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 20 | 50.0% [29.9%, 70.1%] | 1.0488 [0.8989, 1.2033] | 0.6339 [0.5265, 0.7431] |
| FR1 | Always home | 20 | 35.0% [18.1%, 56.7%] | 22.4502 [15.5424, 29.3580] | 1.3000 [0.9000, 1.7000] |
| FR1 | Expanding league rate | 20 | 40.0% [21.9%, 61.3%] | 1.1025 [0.9010, 1.3589] | 0.6645 [0.5508, 0.7979] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 26 | 57.7% [38.9%, 74.5%] | 0.9263 [0.7818, 1.0727] | 0.5427 [0.4398, 0.6469] |
| IT1 | Always home | 26 | 46.2% [28.8%, 64.5%] | 18.5978 [11.9557, 25.2399] | 1.0769 [0.6923, 1.4615] |
| IT1 | Expanding league rate | 26 | 30.8% [16.5%, 50.0%] | 1.0976 [1.0478, 1.1533] | 0.6670 [0.6358, 0.7017] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 24 | 50.0% [31.4%, 68.6%] | 1.0167 [0.8400, 1.1921] | 0.6099 [0.4863, 0.7302] |
| NL1 | Always home | 24 | 37.5% [21.2%, 57.3%] | 21.5867 [14.3912, 27.3432] | 1.2500 [0.8333, 1.5833] |
| NL1 | Expanding league rate | 24 | 37.5% [21.2%, 57.3%] | 1.1277 [1.0297, 1.2277] | 0.6879 [0.6171, 0.7602] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 9 | 55.6% [26.7%, 81.1%] | 0.9933 [0.7379, 1.2201] | 0.5931 [0.4079, 0.7602] |
| PT1 | Always home | 9 | 33.3% [12.1%, 64.6%] | 23.0259 [11.5129, 30.7011] | 1.3333 [0.6667, 1.7778] |
| PT1 | Expanding league rate | 9 | 33.3% [12.1%, 64.6%] | 1.4153 [1.1671, 1.6806] | 0.8677 [0.7302, 1.0053] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 4 | 75.0% [30.1%, 95.4%] | 0.9100 [0.7307, 1.0875] | 0.5358 [0.4037, 0.6632] |
| TR1 | Always home | 4 | 50.0% [15.0%, 85.0%] | 17.2694 [0.0000, 34.5388] | 1.0000 [0.0000, 2.0000] |
| TR1 | Expanding league rate | 4 | 50.0% [15.0%, 85.0%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 29 | 38.5% | 44.8% |
| Total | 40%–50% | 103 | 44.6% | 50.5% |
| Total | 50%–60% | 51 | 54.4% | 62.7% |
| Total | 60%–70% | 20 | 64.0% | 75.0% |
| Total | 70%–80% | 6 | 71.3% | 33.3% |
| Total | 80%–90% | 2 | 82.9% | 50.0% |
| Total | 90%–100% | 0 | — | — |
| BR1 | 30%–40% | 0 | — | — |
| BR1 | 40%–50% | 0 | — | — |
| BR1 | 50%–60% | 0 | — | — |
| BR1 | 60%–70% | 0 | — | — |
| BR1 | 70%–80% | 0 | — | — |
| BR1 | 80%–90% | 0 | — | — |
| BR1 | 90%–100% | 0 | — | — |
| DE1 | 30%–40% | 1 | 38.9% | 0.0% |
| DE1 | 40%–50% | 5 | 44.7% | 100.0% |
| DE1 | 50%–60% | 6 | 53.2% | 83.3% |
| DE1 | 60%–70% | 5 | 65.5% | 60.0% |
| DE1 | 70%–80% | 0 | — | — |
| DE1 | 80%–90% | 1 | 84.8% | 0.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 1 | 39.6% | 0.0% |
| EN1 | 40%–50% | 16 | 45.3% | 50.0% |
| EN1 | 50%–60% | 5 | 53.0% | 60.0% |
| EN1 | 60%–70% | 1 | 60.6% | 0.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 12 | 38.2% | 33.3% |
| EN2 | 40%–50% | 33 | 44.7% | 48.5% |
| EN2 | 50%–60% | 14 | 54.4% | 71.4% |
| EN2 | 60%–70% | 3 | 62.2% | 66.7% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 4 | 38.7% | 50.0% |
| ES1 | 40%–50% | 8 | 44.0% | 62.5% |
| ES1 | 50%–60% | 8 | 54.7% | 50.0% |
| ES1 | 60%–70% | 2 | 64.7% | 100.0% |
| ES1 | 70%–80% | 2 | 72.5% | 50.0% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 11 | 45.2% | 45.5% |
| FR1 | 50%–60% | 4 | 54.4% | 50.0% |
| FR1 | 60%–70% | 2 | 63.0% | 50.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 3 | 38.6% | 33.3% |
| IT1 | 40%–50% | 11 | 45.4% | 45.5% |
| IT1 | 50%–60% | 8 | 55.6% | 62.5% |
| IT1 | 60%–70% | 4 | 64.2% | 100.0% |
| IT1 | 70%–80% | 0 | — | — |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 3 | 39.2% | 66.7% |
| NL1 | 40%–50% | 12 | 43.3% | 41.7% |
| NL1 | 50%–60% | 4 | 54.6% | 50.0% |
| NL1 | 60%–70% | 1 | 63.5% | 100.0% |
| NL1 | 70%–80% | 3 | 71.0% | 33.3% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 1 | 38.3% | 100.0% |
| PT1 | 40%–50% | 5 | 43.8% | 40.0% |
| PT1 | 50%–60% | 1 | 55.9% | 0.0% |
| PT1 | 60%–70% | 2 | 65.1% | 100.0% |
| PT1 | 70%–80% | 0 | — | — |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 1 | 38.1% | 100.0% |
| TR1 | 40%–50% | 2 | 41.5% | 50.0% |
| TR1 | 50%–60% | 1 | 52.1% | 100.0% |
| TR1 | 60%–70% | 0 | — | — |
| TR1 | 70%–80% | 0 | — | — |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 137 | 64.9% | 92 | 43.6% | 43.8% |
| Total | draw | 0 | 0.0% | 48 | 22.7% | 23.6% |
| Total | away | 74 | 35.1% | 71 | 33.6% | 32.5% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 14 | 77.8% | 10 | 55.6% | 46.6% |
| DE1 | draw | 0 | 0.0% | 4 | 22.2% | 20.9% |
| DE1 | away | 4 | 22.2% | 4 | 22.2% | 32.4% |
| EN1 | home | 16 | 69.6% | 12 | 52.2% | 42.7% |
| EN1 | draw | 0 | 0.0% | 6 | 26.1% | 24.6% |
| EN1 | away | 7 | 30.4% | 5 | 21.7% | 32.7% |
| EN2 | home | 40 | 63.5% | 29 | 46.0% | 43.1% |
| EN2 | draw | 0 | 0.0% | 16 | 25.4% | 24.6% |
| EN2 | away | 23 | 36.5% | 18 | 28.6% | 32.3% |
| ES1 | home | 14 | 58.3% | 8 | 33.3% | 46.7% |
| ES1 | draw | 0 | 0.0% | 5 | 20.8% | 23.4% |
| ES1 | away | 10 | 41.7% | 11 | 45.8% | 29.9% |
| FR1 | home | 15 | 75.0% | 7 | 35.0% | 42.0% |
| FR1 | draw | 0 | 0.0% | 3 | 15.0% | 24.4% |
| FR1 | away | 5 | 25.0% | 10 | 50.0% | 33.6% |
| IT1 | home | 13 | 50.0% | 12 | 46.2% | 41.9% |
| IT1 | draw | 0 | 0.0% | 6 | 23.1% | 23.9% |
| IT1 | away | 13 | 50.0% | 8 | 30.8% | 34.2% |
| NL1 | home | 15 | 62.5% | 9 | 37.5% | 45.2% |
| NL1 | draw | 0 | 0.0% | 5 | 20.8% | 20.8% |
| NL1 | away | 9 | 37.5% | 10 | 41.7% | 34.0% |
| PT1 | home | 7 | 77.8% | 3 | 33.3% | 47.8% |
| PT1 | draw | 0 | 0.0% | 3 | 33.3% | 24.8% |
| PT1 | away | 2 | 22.2% | 3 | 33.3% | 27.4% |
| TR1 | home | 3 | 75.0% | 2 | 50.0% | 36.6% |
| TR1 | draw | 0 | 0.0% | 0 | 0.0% | 25.4% |
| TR1 | away | 1 | 25.0% | 2 | 50.0% | 38.0% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 75 | 0 | 17 |
| Total | draw | 31 | 0 | 17 |
| Total | away | 31 | 0 | 40 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 10 | 0 | 0 |
| DE1 | draw | 3 | 0 | 1 |
| DE1 | away | 1 | 0 | 3 |
| EN1 | home | 9 | 0 | 3 |
| EN1 | draw | 4 | 0 | 2 |
| EN1 | away | 3 | 0 | 2 |
| EN2 | home | 22 | 0 | 7 |
| EN2 | draw | 10 | 0 | 6 |
| EN2 | away | 8 | 0 | 10 |
| ES1 | home | 7 | 0 | 1 |
| ES1 | draw | 3 | 0 | 2 |
| ES1 | away | 4 | 0 | 7 |
| FR1 | home | 6 | 0 | 1 |
| FR1 | draw | 3 | 0 | 0 |
| FR1 | away | 6 | 0 | 4 |
| IT1 | home | 9 | 0 | 3 |
| IT1 | draw | 2 | 0 | 4 |
| IT1 | away | 2 | 0 | 6 |
| NL1 | home | 7 | 0 | 2 |
| NL1 | draw | 3 | 0 | 2 |
| NL1 | away | 5 | 0 | 5 |
| PT1 | home | 3 | 0 | 0 |
| PT1 | draw | 3 | 0 | 0 |
| PT1 | away | 1 | 0 | 2 |
| TR1 | home | 2 | 0 | 0 |
| TR1 | draw | 0 | 0 | 0 |
| TR1 | away | 1 | 0 | 1 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 24 | 17.7% | 20.8% |
| Total | 20%–30% | 185 | 24.5% | 22.7% |
| Total | 30%–40% | 1 | 30.7% | 0.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 5 | 17.7% | 40.0% |
| DE1 | 20%–30% | 11 | 22.5% | 9.1% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 23 | 24.6% | 26.1% |
| EN2 | 10%–20% | 3 | 18.6% | 33.3% |
| EN2 | 20%–30% | 60 | 24.9% | 25.0% |
| ES1 | 10%–20% | 3 | 17.2% | 0.0% |
| ES1 | 20%–30% | 21 | 24.3% | 23.8% |
| FR1 | 10%–20% | 1 | 19.0% | 0.0% |
| FR1 | 20%–30% | 19 | 24.7% | 15.8% |
| IT1 | 10%–20% | 2 | 19.2% | 0.0% |
| IT1 | 20%–30% | 24 | 24.3% | 25.0% |
| NL1 | 10%–20% | 8 | 16.7% | 25.0% |
| NL1 | 20%–30% | 16 | 22.8% | 18.8% |
| PT1 | 10%–20% | 2 | 18.9% | 0.0% |
| PT1 | 20%–30% | 7 | 26.5% | 42.9% |
| TR1 | 20%–30% | 4 | 25.4% | 0.0% |
