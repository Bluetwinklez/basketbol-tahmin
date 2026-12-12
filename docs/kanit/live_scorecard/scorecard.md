# Live forecast scorecard

Data cutoff (UTC) **2026-12-12T22:41:40.022072+00:00**.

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

Ledger cutoff (UTC) **2026-12-12T22:40:55.302486+00:00**.
Class order is home, away.
Ledger availability: pending: 238, scored: 520.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 520 | 67.9% [63.8%, 71.8%] | 0.5735 [0.5406, 0.6080] | 0.1977 [0.1836, 0.2128] |
| Total | Always home | 520 | 58.3% [54.0%, 62.4%] | 14.4133 [12.8856, 15.8746] | 0.4173 [0.3731, 0.4596] |
| Total | Expanding league rate | 520 | 54.2% [49.9%, 58.5%] | 0.6998 [0.6840, 0.7143] | 0.2528 [0.2452, 0.2596] |
| Total | Market (no market data) | 0 | — | — | — |
| ABA | Model | 51 | 70.6% [57.0%, 81.3%] | 0.5350 [0.4189, 0.6474] | 0.1816 [0.1319, 0.2313] |
| ABA | Always home | 51 | 62.7% [49.0%, 74.7%] | 12.8674 [8.1268, 17.6080] | 0.3725 [0.2353, 0.5098] |
| ABA | Expanding league rate | 51 | 62.7% [49.0%, 74.7%] | 0.6673 [0.6162, 0.7215] | 0.2372 [0.2121, 0.2636] |
| ABA | Market (no market data) | 0 | — | — | — |
| ARG_LNB | Model | 59 | 64.4% [51.7%, 75.4%] | 0.6022 [0.5166, 0.6887] | 0.2085 [0.1685, 0.2482] |
| ARG_LNB | Always home | 59 | 59.3% [46.6%, 70.9%] | 14.0497 [9.9519, 18.1475] | 0.4068 [0.2881, 0.5254] |
| ARG_LNB | Expanding league rate | 59 | 61.0% [48.3%, 72.4%] | 0.6829 [0.6476, 0.7186] | 0.2449 [0.2275, 0.2625] |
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
| KBL | Model | 56 | 57.1% [44.1%, 69.2%] | 0.6717 [0.6039, 0.7390] | 0.2394 [0.2076, 0.2714] |
| KBL | Always home | 56 | 58.9% [45.9%, 70.8%] | 14.1856 [9.2515, 19.1197] | 0.4107 [0.2679, 0.5536] |
| KBL | Expanding league rate | 56 | 60.7% [47.6%, 72.4%] | 0.6810 [0.6490, 0.7148] | 0.2439 [0.2281, 0.2605] |
| KBL | Market (no market data) | 0 | — | — | — |
| NBA | Model | 14 | 35.7% [16.3%, 61.2%] | 0.7812 [0.6755, 0.8833] | 0.2923 [0.2414, 0.3409] |
| NBA | Always home | 14 | 50.0% [26.8%, 73.2%] | 17.2694 [9.8682, 27.1376] | 0.5000 [0.2857, 0.7857] |
| NBA | Expanding league rate | 14 | 50.0% [26.8%, 73.2%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| NBA | Market (no market data) | 0 | — | — | — |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 0 | — | — | — |
| TR_BSL | Always home | 0 | — | — | — |
| TR_BSL | Expanding league rate | 0 | — | — | — |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 29 | 62.1% [44.0%, 77.3%] | 0.5600 [0.4487, 0.6772] | 0.1920 [0.1417, 0.2457] |
| UKR | Always home | 29 | 69.0% [50.8%, 82.7%] | 10.7189 [4.7640, 16.6739] | 0.3103 [0.1379, 0.4828] |
| UKR | Expanding league rate | 29 | 62.1% [44.0%, 77.3%] | 0.6593 [0.6017, 0.7189] | 0.2335 [0.2054, 0.2626] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 161 | 54.8% | 52.2% |
| Total | 60%–70% | 148 | 64.9% | 62.8% |
| Total | 70%–80% | 111 | 75.3% | 75.7% |
| Total | 80%–90% | 68 | 84.7% | 88.2% |
| Total | 90%–100% | 32 | 94.4% | 100.0% |
| ABA | 50%–60% | 11 | 55.2% | 54.5% |
| ABA | 60%–70% | 13 | 64.4% | 53.8% |
| ABA | 70%–80% | 14 | 75.8% | 71.4% |
| ABA | 80%–90% | 10 | 86.5% | 100.0% |
| ABA | 90%–100% | 3 | 93.2% | 100.0% |
| ARG_LNB | 50%–60% | 19 | 54.3% | 47.4% |
| ARG_LNB | 60%–70% | 19 | 64.1% | 57.9% |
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
| KBL | 50%–60% | 32 | 55.2% | 46.9% |
| KBL | 60%–70% | 16 | 64.5% | 75.0% |
| KBL | 70%–80% | 7 | 72.5% | 57.1% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 9 | 54.0% | 33.3% |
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
| UKR | 50%–60% | 9 | 55.7% | 22.2% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 4 | 74.8% | 100.0% |
| UKR | 80%–90% | 3 | 86.4% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 520 | 10.8315 |
| Total | Total MAE | 520 | 13.8219 |
| Total | 80% margin interval coverage | 520 | 83.1% |
| Total | 80% total interval coverage | 520 | 78.5% |
| Total | 80% margin interval mean width | 520 | 36.3881 |
| Total | 80% total interval mean width | 520 | 42.8834 |
| ABA | Margin MAE | 51 | 8.5907 |
| ABA | Total MAE | 51 | 14.3585 |
| ABA | 80% margin interval coverage | 51 | 78.4% |
| ABA | 80% total interval coverage | 51 | 74.5% |
| ABA | 80% margin interval mean width | 51 | 29.0023 |
| ABA | 80% total interval mean width | 51 | 45.4324 |
| ARG_LNB | Margin MAE | 59 | 9.5119 |
| ARG_LNB | Total MAE | 59 | 15.7936 |
| ARG_LNB | 80% margin interval coverage | 59 | 84.7% |
| ARG_LNB | 80% total interval coverage | 59 | 67.8% |
| ARG_LNB | 80% margin interval mean width | 59 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 59 | 39.7370 |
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
| KBL | Margin MAE | 56 | 8.5238 |
| KBL | Total MAE | 56 | 12.2211 |
| KBL | 80% margin interval coverage | 56 | 83.9% |
| KBL | 80% total interval coverage | 56 | 82.1% |
| KBL | 80% margin interval mean width | 56 | 31.9020 |
| KBL | 80% total interval mean width | 56 | 43.8930 |
| NBA | Margin MAE | 14 | 15.9512 |
| NBA | Total MAE | 14 | 15.9854 |
| NBA | 80% margin interval coverage | 14 | 78.6% |
| NBA | 80% total interval coverage | 14 | 78.6% |
| NBA | 80% margin interval mean width | 14 | 37.3549 |
| NBA | 80% total interval mean width | 14 | 48.4967 |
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
| UKR | Margin MAE | 29 | 12.0865 |
| UKR | Total MAE | 29 | 11.1507 |
| UKR | 80% margin interval coverage | 29 | 79.3% |
| UKR | 80% total interval coverage | 29 | 89.7% |
| UKR | 80% margin interval mean width | 29 | 33.0140 |
| UKR | 80% total interval mean width | 29 | 40.9280 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 520 | 15 | 8 | 7 |
| ABA | 51 | 0 | 0 | 0 |
| ARG_LNB | 59 | 5 | 4 | 1 |
| E | 92 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 121 | 0 | 0 | 0 |
| KBL | 56 | 8 | 4 | 4 |
| NBA | 14 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 0 | 0 | 0 | 0 |
| UKR | 29 | 2 | 0 | 2 |

## Football

Ledger cutoff (UTC) **2026-12-12T22:41:40.022072+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 93, scored: 362.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 362 | 50.6% [45.4%, 55.7%] | 1.0279 [0.9888, 1.0691] | 0.6155 [0.5878, 0.6449] |
| Total | Always home | 362 | 41.4% [36.5%, 46.6%] | 20.2271 [18.5073, 21.9445] | 1.1713 [1.0717, 1.2707] |
| Total | Expanding league rate | 362 | 39.2% [34.3%, 44.3%] | 1.1248 [1.0920, 1.1583] | 0.6809 [0.6602, 0.7019] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 31 | 58.1% [40.8%, 73.6%] | 0.9830 [0.8145, 1.1611] | 0.5850 [0.4654, 0.7115] |
| DE1 | Always home | 31 | 48.4% [32.0%, 65.2%] | 17.8265 [12.2557, 23.3972] | 1.0323 [0.7097, 1.3548] |
| DE1 | Expanding league rate | 31 | 48.4% [32.0%, 65.2%] | 1.1205 [0.9739, 1.2785] | 0.6761 [0.5834, 0.7663] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 48 | 41.7% [28.8%, 55.7%] | 1.0742 [0.9793, 1.1650] | 0.6484 [0.5803, 0.7131] |
| EN1 | Always home | 48 | 41.7% [28.8%, 55.7%] | 20.1476 [15.1107, 24.4650] | 1.1667 [0.8750, 1.4167] |
| EN1 | Expanding league rate | 48 | 41.7% [28.8%, 55.7%] | 1.0970 [1.0293, 1.1582] | 0.6662 [0.6187, 0.7085] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 89 | 48.3% [38.2%, 58.5%] | 1.0757 [1.0050, 1.1429] | 0.6506 [0.6008, 0.6990] |
| EN2 | Always home | 89 | 43.8% [34.0%, 54.2%] | 19.4038 [15.9111, 22.8965] | 1.1236 [0.9213, 1.3258] |
| EN2 | Expanding league rate | 89 | 43.8% [34.0%, 54.2%] | 1.1123 [1.0530, 1.1723] | 0.6720 [0.6348, 0.7090] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 40 | 50.0% [35.2%, 64.8%] | 1.0129 [0.8863, 1.1453] | 0.6037 [0.5160, 0.6940] |
| ES1 | Always home | 40 | 32.5% [20.1%, 48.0%] | 23.3137 [18.1329, 28.4945] | 1.3500 [1.0500, 1.6500] |
| ES1 | Expanding league rate | 40 | 17.5% [8.7%, 31.9%] | 1.1743 [1.1095, 1.2375] | 0.7218 [0.6786, 0.7623] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 34 | 52.9% [36.7%, 68.5%] | 1.0259 [0.8999, 1.1626] | 0.6166 [0.5259, 0.7138] |
| FR1 | Always home | 34 | 35.3% [21.5%, 52.1%] | 22.3486 [17.2440, 27.4279] | 1.2941 [0.9985, 1.5882] |
| FR1 | Expanding league rate | 34 | 41.2% [26.4%, 57.8%] | 1.0821 [0.9345, 1.2482] | 0.6531 [0.5677, 0.7443] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 42 | 52.4% [37.7%, 66.6%] | 0.9793 [0.8574, 1.1133] | 0.5783 [0.4922, 0.6708] |
| IT1 | Always home | 42 | 47.6% [33.4%, 62.3%] | 18.0917 [13.1576, 23.0259] | 1.0476 [0.7619, 1.3333] |
| IT1 | Expanding league rate | 42 | 38.1% [25.0%, 53.2%] | 1.0821 [1.0218, 1.1426] | 0.6547 [0.6144, 0.6942] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 37 | 51.4% [35.9%, 66.6%] | 1.0514 [0.8974, 1.2119] | 0.6295 [0.5260, 0.7363] |
| NL1 | Always home | 37 | 35.1% [21.8%, 51.2%] | 22.4035 [16.8026, 27.0709] | 1.2973 [0.9730, 1.5676] |
| NL1 | Expanding league rate | 37 | 37.8% [24.1%, 53.9%] | 1.1233 [1.0233, 1.2275] | 0.6801 [0.6137, 0.7474] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 23 | 56.5% [36.8%, 74.4%] | 0.9483 [0.7878, 1.0927] | 0.5613 [0.4473, 0.6635] |
| PT1 | Always home | 23 | 47.8% [29.2%, 67.0%] | 18.0202 [10.5118, 25.5287] | 1.0435 [0.6087, 1.4783] |
| PT1 | Expanding league rate | 23 | 47.8% [29.2%, 67.0%] | 1.1475 [1.0027, 1.3122] | 0.6966 [0.6022, 0.7962] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 18 | 55.6% [33.7%, 75.4%] | 0.9495 [0.7431, 1.1487] | 0.5591 [0.4094, 0.7059] |
| TR1 | Always home | 18 | 38.9% [20.3%, 61.4%] | 21.1070 [13.4317, 28.7823] | 1.2222 [0.7778, 1.6667] |
| TR1 | Expanding league rate | 18 | 33.3% [16.3%, 56.3%] | 1.3124 [1.1036, 1.5537] | 0.7759 [0.6721, 0.8955] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 52 | 38.3% | 40.4% |
| Total | 40%–50% | 165 | 44.7% | 46.7% |
| Total | 50%–60% | 91 | 54.4% | 53.8% |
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
| DE1 | 50%–60% | 12 | 53.1% | 58.3% |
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
| EN2 | 30%–40% | 21 | 38.0% | 42.9% |
| EN2 | 40%–50% | 42 | 44.7% | 47.6% |
| EN2 | 50%–60% | 19 | 54.5% | 63.2% |
| EN2 | 60%–70% | 6 | 62.8% | 33.3% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 6 | 38.3% | 33.3% |
| ES1 | 40%–50% | 16 | 44.8% | 43.8% |
| ES1 | 50%–60% | 12 | 54.9% | 50.0% |
| ES1 | 60%–70% | 3 | 63.7% | 100.0% |
| ES1 | 70%–80% | 3 | 73.1% | 66.7% |
| ES1 | 80%–90% | 0 | — | — |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 3 | 37.9% | 66.7% |
| FR1 | 40%–50% | 18 | 45.4% | 50.0% |
| FR1 | 50%–60% | 8 | 54.5% | 50.0% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 4 | 38.8% | 25.0% |
| IT1 | 40%–50% | 16 | 45.0% | 43.8% |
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
| PT1 | 40%–50% | 12 | 43.8% | 50.0% |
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
| Total | home | 240 | 66.3% | 150 | 41.4% | 43.9% |
| Total | draw | 0 | 0.0% | 97 | 26.8% | 23.6% |
| Total | away | 122 | 33.7% | 115 | 31.8% | 32.5% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 25 | 80.6% | 15 | 48.4% | 48.6% |
| DE1 | draw | 0 | 0.0% | 6 | 19.4% | 21.0% |
| DE1 | away | 6 | 19.4% | 10 | 32.3% | 30.4% |
| EN1 | home | 34 | 70.8% | 20 | 41.7% | 43.7% |
| EN1 | draw | 0 | 0.0% | 17 | 35.4% | 24.8% |
| EN1 | away | 14 | 29.2% | 11 | 22.9% | 31.5% |
| EN2 | home | 60 | 67.4% | 39 | 43.8% | 43.5% |
| EN2 | draw | 0 | 0.0% | 25 | 28.1% | 24.6% |
| EN2 | away | 29 | 32.6% | 25 | 28.1% | 31.9% |
| ES1 | home | 28 | 70.0% | 13 | 32.5% | 46.3% |
| ES1 | draw | 0 | 0.0% | 10 | 25.0% | 23.7% |
| ES1 | away | 12 | 30.0% | 17 | 42.5% | 30.0% |
| FR1 | home | 25 | 73.5% | 12 | 35.3% | 44.0% |
| FR1 | draw | 0 | 0.0% | 6 | 17.6% | 23.8% |
| FR1 | away | 9 | 26.5% | 16 | 47.1% | 32.2% |
| IT1 | home | 20 | 47.6% | 20 | 47.6% | 41.0% |
| IT1 | draw | 0 | 0.0% | 10 | 23.8% | 23.6% |
| IT1 | away | 22 | 52.4% | 12 | 28.6% | 35.3% |
| NL1 | home | 19 | 51.4% | 13 | 35.1% | 41.5% |
| NL1 | draw | 0 | 0.0% | 9 | 24.3% | 20.9% |
| NL1 | away | 18 | 48.6% | 15 | 40.5% | 37.6% |
| PT1 | home | 16 | 69.6% | 11 | 47.8% | 43.5% |
| PT1 | draw | 0 | 0.0% | 8 | 34.8% | 24.7% |
| PT1 | away | 7 | 30.4% | 4 | 17.4% | 31.8% |
| TR1 | home | 13 | 72.2% | 7 | 38.9% | 45.2% |
| TR1 | draw | 0 | 0.0% | 6 | 33.3% | 23.0% |
| TR1 | away | 5 | 27.8% | 5 | 27.8% | 31.8% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 122 | 0 | 28 |
| Total | draw | 64 | 0 | 33 |
| Total | away | 54 | 0 | 61 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 14 | 0 | 1 |
| DE1 | draw | 5 | 0 | 1 |
| DE1 | away | 6 | 0 | 4 |
| EN1 | home | 16 | 0 | 4 |
| EN1 | draw | 11 | 0 | 6 |
| EN1 | away | 7 | 0 | 4 |
| EN2 | home | 30 | 0 | 9 |
| EN2 | draw | 18 | 0 | 7 |
| EN2 | away | 12 | 0 | 13 |
| ES1 | home | 12 | 0 | 1 |
| ES1 | draw | 7 | 0 | 3 |
| ES1 | away | 9 | 0 | 8 |
| FR1 | home | 11 | 0 | 1 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 9 | 0 | 7 |
| IT1 | home | 13 | 0 | 7 |
| IT1 | draw | 4 | 0 | 6 |
| IT1 | away | 3 | 0 | 9 |
| NL1 | home | 9 | 0 | 4 |
| NL1 | draw | 5 | 0 | 4 |
| NL1 | away | 5 | 0 | 10 |
| PT1 | home | 10 | 0 | 1 |
| PT1 | draw | 5 | 0 | 3 |
| PT1 | away | 1 | 0 | 3 |
| TR1 | home | 7 | 0 | 0 |
| TR1 | draw | 4 | 0 | 2 |
| TR1 | away | 2 | 0 | 3 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 1 | 9.5% | 100.0% |
| Total | 10%–20% | 43 | 17.5% | 18.6% |
| Total | 20%–30% | 315 | 24.4% | 27.6% |
| Total | 30%–40% | 3 | 31.0% | 33.3% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 8 | 16.7% | 25.0% |
| DE1 | 20%–30% | 21 | 22.7% | 14.3% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 20%–30% | 48 | 24.8% | 35.4% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 85 | 24.9% | 27.1% |
| ES1 | 10%–20% | 5 | 17.2% | 0.0% |
| ES1 | 20%–30% | 33 | 24.3% | 27.3% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 32 | 24.1% | 18.8% |
| IT1 | 10%–20% | 4 | 17.9% | 25.0% |
| IT1 | 20%–30% | 38 | 24.2% | 23.7% |
| NL1 | 10%–20% | 11 | 17.0% | 18.2% |
| NL1 | 20%–30% | 26 | 22.5% | 26.9% |
| PT1 | 10%–20% | 4 | 17.4% | 0.0% |
| PT1 | 20%–30% | 19 | 26.2% | 42.1% |
| TR1 | 10%–20% | 5 | 18.4% | 20.0% |
| TR1 | 20%–30% | 13 | 24.8% | 38.5% |
