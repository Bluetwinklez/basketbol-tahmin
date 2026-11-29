# Live forecast scorecard

Data cutoff (UTC) **2026-11-29T09:32:14.427570+00:00**.

## Definitions

- **Cohort**. One game per league and event ID, using the earliest checksum-verified frozen forecast. A timezone-aware start must be present and strictly later than the freeze. Basketball finals are joined by forecast checksum and fixture identity across saved settlement checks, including checks that reference earlier Argentina and prospective forecast records. Football uses publisher finals from the saved daily report joined to immutable forecasts by fixture identity and freeze time. Community publisher finals lack official verification. Football finals with date-only kickoff evidence and matches flagged for fixture review are excluded.
- **Cutoff**. Latest saved settlement check timestamp used, with each sport's cutoff reported separately. Basketball includes the per-record check timestamps, which can follow the report's start time.
- **Accuracy**. Fraction of games where the highest-probability class occurred. Ties break in class order.
- **Log loss**. Mean negative natural log of the realized class probability, floored at 1e-15.
- **Brier**. Mean squared error of the home-win probability for basketball, (p_home − y_home)². Football sums the squared probability errors over home, draw and away before averaging.
- **Confidence intervals**. 95% Wilson score intervals for accuracy. Log loss and Brier use the 2.5th and 97.5th percentiles of 2,000 bootstrap samples of games with replacement (NumPy default_rng seed 20261124, reset per cohort). Games are the resampling unit.
- **Always home**. Assigns probability 1 to home and 0 to every other class.
- **Expanding rate**. Per-league class counts from eligible ledger finals known strictly before each forecast was frozen. Add one prior count per class, giving a uniform forecast at cold start. Basketball uses the earliest saved final capture time. Football uses the saved report's check time because it has no per-game final observation times. All football forecasts in that single snapshot therefore receive uniform rates.
- **Market**. Use only complete decimal odds greater than 1 from the frozen prediction. Read decimal_odds by class, or oran_ev and oran_dep for basketball. Normalize reciprocals to sum to one. The market row and its companion model row cover the same odds-available games.
- **Calibration**. Group by highest forecast probability in left-closed 10 percentage-point bins, with 100% included in the last bin. Observed frequency is the fraction whose top pick occurred. Bins begin at 50% for basketball and 30% for football to cover all 1X2 favourites.

## Basketball

Ledger cutoff (UTC) **2026-11-29T09:31:35.645036+00:00**.
Class order is home, away.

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
| UKR | 50%–60% | 6 | 55.4% | 16.7% |
| UKR | 60%–70% | 11 | 65.6% | 63.6% |
| UKR | 70%–80% | 3 | 74.1% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 0 | — | — |

## Football

Ledger cutoff (UTC) **2026-11-29T09:32:14.427570+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 212 | 54.2% [47.5%, 60.8%] | 1.0093 [0.9589, 1.0598] | 0.6024 [0.5665, 0.6384] |
| Total | Always home | 212 | 43.4% [36.9%, 50.1%] | 19.5503 [17.2694, 21.9940] | 1.1321 [1.0000, 1.2736] |
| Total | Expanding league rate | 212 | 43.4% [36.9%, 50.1%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| Total | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 18 | 72.2% [49.1%, 87.5%] | 0.9262 [0.7056, 1.1796] | 0.5433 [0.3853, 0.7235] |
| DE1 | Always home | 18 | 55.6% [33.7%, 75.4%] | 15.3506 [7.6753, 23.0259] | 0.8889 [0.4444, 1.3333] |
| DE1 | Expanding league rate | 18 | 55.6% [33.7%, 75.4%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 23 | 47.8% [29.2%, 67.0%] | 1.0452 [0.9197, 1.1751] | 0.6296 [0.5407, 0.7213] |
| EN1 | Always home | 23 | 52.2% [33.0%, 70.8%] | 16.5185 [9.0101, 24.0270] | 0.9565 [0.5217, 1.3913] |
| EN1 | Expanding league rate | 23 | 52.2% [33.0%, 70.8%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 63 | 50.8% [38.8%, 62.7%] | 1.0443 [0.9649, 1.1295] | 0.6258 [0.5695, 0.6854] |
| EN2 | Always home | 63 | 46.0% [34.3%, 58.2%] | 18.6400 [14.2541, 23.0259] | 1.0794 [0.8254, 1.3333] |
| EN2 | Expanding league rate | 63 | 46.0% [34.3%, 58.2%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 24 | 58.3% [38.8%, 75.5%] | 1.0116 [0.8376, 1.1897] | 0.6000 [0.4805, 0.7216] |
| ES1 | Always home | 24 | 33.3% [18.0%, 53.3%] | 23.0259 [15.8303, 28.7823] | 1.3333 [0.9167, 1.6667] |
| ES1 | Expanding league rate | 24 | 33.3% [18.0%, 53.3%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 21 | 47.6% [28.3%, 67.6%] | 1.0537 [0.9162, 1.1957] | 0.6374 [0.5389, 0.7385] |
| FR1 | Always home | 21 | 33.3% [17.2%, 54.6%] | 23.0259 [16.4470, 29.6047] | 1.3333 [0.9524, 1.7143] |
| FR1 | Expanding league rate | 21 | 33.3% [17.2%, 54.6%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 26 | 57.7% [38.9%, 74.5%] | 0.9263 [0.7818, 1.0727] | 0.5427 [0.4398, 0.6469] |
| IT1 | Always home | 26 | 46.2% [28.8%, 64.5%] | 18.5978 [11.9557, 25.2399] | 1.0769 [0.6923, 1.4615] |
| IT1 | Expanding league rate | 26 | 46.2% [28.8%, 64.5%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 24 | 50.0% [31.4%, 68.6%] | 1.0167 [0.8400, 1.1921] | 0.6099 [0.4863, 0.7302] |
| NL1 | Always home | 24 | 37.5% [21.2%, 57.3%] | 21.5867 [14.3912, 27.3432] | 1.2500 [0.8333, 1.5833] |
| NL1 | Expanding league rate | 24 | 37.5% [21.2%, 57.3%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 9 | 55.6% [26.7%, 81.1%] | 0.9933 [0.7379, 1.2201] | 0.5931 [0.4079, 0.7602] |
| PT1 | Always home | 9 | 33.3% [12.1%, 64.6%] | 23.0259 [11.5129, 30.7011] | 1.3333 [0.6667, 1.7778] |
| PT1 | Expanding league rate | 9 | 33.3% [12.1%, 64.6%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 4 | 75.0% [30.1%, 95.4%] | 0.9100 [0.7307, 1.0875] | 0.5358 [0.4037, 0.6632] |
| TR1 | Always home | 4 | 50.0% [15.0%, 85.0%] | 17.2694 [0.0000, 34.5388] | 1.0000 [0.0000, 2.0000] |
| TR1 | Expanding league rate | 4 | 50.0% [15.0%, 85.0%] | 1.0986 [1.0986, 1.0986] | 0.6667 [0.6667, 0.6667] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 30 | 38.5% | 43.3% |
| Total | 40%–50% | 103 | 44.6% | 50.5% |
| Total | 50%–60% | 51 | 54.4% | 62.7% |
| Total | 60%–70% | 20 | 64.0% | 75.0% |
| Total | 70%–80% | 6 | 71.3% | 33.3% |
| Total | 80%–90% | 2 | 82.9% | 50.0% |
| Total | 90%–100% | 0 | — | — |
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
| FR1 | 30%–40% | 4 | 38.4% | 50.0% |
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

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate |
|---|---|---:|---:|---:|---:|
| Total | home | 138 | 65.1% | 92 | 43.4% |
| Total | draw | 0 | 0.0% | 48 | 22.6% |
| Total | away | 74 | 34.9% | 72 | 34.0% |
| DE1 | home | 14 | 77.8% | 10 | 55.6% |
| DE1 | draw | 0 | 0.0% | 4 | 22.2% |
| DE1 | away | 4 | 22.2% | 4 | 22.2% |
| EN1 | home | 16 | 69.6% | 12 | 52.2% |
| EN1 | draw | 0 | 0.0% | 6 | 26.1% |
| EN1 | away | 7 | 30.4% | 5 | 21.7% |
| EN2 | home | 40 | 63.5% | 29 | 46.0% |
| EN2 | draw | 0 | 0.0% | 16 | 25.4% |
| EN2 | away | 23 | 36.5% | 18 | 28.6% |
| ES1 | home | 14 | 58.3% | 8 | 33.3% |
| ES1 | draw | 0 | 0.0% | 5 | 20.8% |
| ES1 | away | 10 | 41.7% | 11 | 45.8% |
| FR1 | home | 16 | 76.2% | 7 | 33.3% |
| FR1 | draw | 0 | 0.0% | 3 | 14.3% |
| FR1 | away | 5 | 23.8% | 11 | 52.4% |
| IT1 | home | 13 | 50.0% | 12 | 46.2% |
| IT1 | draw | 0 | 0.0% | 6 | 23.1% |
| IT1 | away | 13 | 50.0% | 8 | 30.8% |
| NL1 | home | 15 | 62.5% | 9 | 37.5% |
| NL1 | draw | 0 | 0.0% | 5 | 20.8% |
| NL1 | away | 9 | 37.5% | 10 | 41.7% |
| PT1 | home | 7 | 77.8% | 3 | 33.3% |
| PT1 | draw | 0 | 0.0% | 3 | 33.3% |
| PT1 | away | 2 | 22.2% | 3 | 33.3% |
| TR1 | home | 3 | 75.0% | 2 | 50.0% |
| TR1 | draw | 0 | 0.0% | 0 | 0.0% |
| TR1 | away | 1 | 25.0% | 2 | 50.0% |
