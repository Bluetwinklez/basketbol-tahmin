# Live forecast scorecard

Data cutoff (UTC) **2026-12-23T14:28:01.412421+00:00**.

## Definitions

- **Cohort**. One game per league and event ID, using the earliest checksum-verified frozen forecast. A timezone-aware start must be present and strictly later than the freeze. Basketball finals are joined by forecast checksum and fixture identity across saved settlement checks, including checks that reference earlier Argentina and prospective forecast records. Football uses publisher finals from the saved daily report joined to immutable forecasts by fixture identity and freeze time. Community publisher finals lack official verification. Football finals with date-only kickoff evidence, disputed finals and matches flagged for fixture review are excluded.
- **Cutoff**. Latest saved settlement check timestamp used, with each sport's cutoff reported separately. Basketball includes the per-record check timestamps, which can follow the report's start time.
- **Accuracy**. Fraction of games where the highest-probability class occurred. Ties break in class order.
- **Log loss**. Mean negative natural log of the realized class probability, floored at 1e-15.
- **Brier**. Mean squared error of the home-win probability for basketball, (p_home − y_home)². Football sums the squared probability errors over home, draw and away before averaging.
- **Confidence intervals**. 95% Wilson score intervals for accuracy. Log loss and Brier use the 2.5th and 97.5th percentiles of 2,000 bootstrap samples of games with replacement (NumPy default_rng seed 20261124, reset per cohort). Games are the resampling unit.
- **Always home**. Assigns probability 1 to home and 0 to every other class.
- **Expanding rate**. Per-league class counts from eligible ledger finals known strictly before each forecast was frozen. Add one prior count per class, giving a uniform forecast at cold start. Basketball uses the earliest saved final capture time. Football uses the earliest matching independent observation of each scored final. Scored football games without a matching observation time are excluded from the historical counts.
- **Market**. Complete decimal odds greater than 1 stored in the frozen prediction come first (decimal_odds by class, or oran_ev and oran_dep for basketball). Otherwise use the archived Iddaa bulletin: the latest snapshot captured strictly before tipoff, matched by league, both teams and a start time within 15 minutes. This is the last archived price, often hours old and later than the forecast freeze. It is not a closing price. Unmatched or ambiguous games have no market and are counted. Basketball snapshots from 23 October 2026 until the late December parser repair hold no prices. The bulletin lists some heavy favourites at 1.00 instead of a real price. Those games have no market, so the market rows under-represent lopsided games. Normalize reciprocals to sum to one. The market row and its companion rows cover the same odds-available games.
- **Bulletin coverage**. Per league, over scored games. In bulletin means an archived snapshot lists the fixture, or may list it under an unresolved team name, or lists the same two teams up to 36 hours away from the frozen start. Absent games are split into no capture before the start, league never listed before the start, and game not listed. Recent covers starts within 14 days of the latest counted start. Games with stored forecast odds are not counted here.
- **Fixed blend**. Fixed in advance: 10% model and 90% market, never tuned on these games. Basketball blends log-odds with odds.market_blend. Football applies the same weight as a normalized weighted geometric mean over home, draw and away. The weight was measured on NBA closing odds only.
- **Calibration**. Group by highest forecast probability in left-closed 10 percentage-point bins, with 100% included in the last bin. Observed frequency is the fraction whose top pick occurred. Bins begin at 50% for basketball and 30% for football to cover all 1X2 favourites.
- **Selected forecasts**. Games whose highest forecast probability is at least 65% (basketball) or 60% (football 1X2), a policy registered 2026-12-23T00:00:00+00:00. ABA, E (EuroLeague) and KBL basketball games are left out of this tier only. Games frozen at or after registration are the only prospective evidence. Earlier games are retrospective, with thresholds and exclusions chosen after those results were seen. The two are never pooled. Coverage is selected games over all scored games of the same cohort; league share is the league's part of the selected games.
- **Double chance**. Football only. The two most likely 1X2 classes (1X, X2 or 12, ties in that order) count as a hit when either occurs, with a 95% Wilson interval. The base rate always takes home or draw on the same games. This is an easier target than 1X2 and must not be compared with 1X2 accuracy.

## Basketball

Ledger cutoff (UTC) **2026-12-23T14:26:58.591714+00:00**.
Class order is home, away.
Ledger availability: pending: 227, scored: 782.
Archived odds join for scored games: incomplete price: 4, matched: 19, no bulletin event: 199, no price: 559, start time differs: 1.
Joined quote age before tipoff: median 2.4 h, maximum 58.6 h.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| ABA | 66 | 66 | 1 | 15 / 15 / 0 | no price: 65 |
| ARG_LNB | 83 | 82 | 5 | 28 / 28 / 3 | incomplete price: 1, no bulletin event: 1, no price: 76 |
| E | 117 | 117 | 6 | 35 / 35 / 5 | no price: 111 |
| ECW | 98 | 95 | 0 | 0 / 0 / 0 | no bulletin event: 3, no price: 94, start time differs: 1 |
| FEC | 153 | 55 | 3 | 53 / 35 / 3 | incomplete price: 3, no bulletin event: 98, no price: 49 |
| KBL | 73 | 68 | 1 | 22 / 17 / 1 | no bulletin event: 5, no price: 67 |
| NBA | 96 | 86 | 3 | 96 / 86 / 3 | no bulletin event: 10, no price: 83 |
| TR_BSL | 59 | 8 | 0 | 16 / 7 / 0 | no bulletin event: 51, no price: 8 |
| UKR | 37 | 6 | 0 | 10 / 3 / 0 | no bulletin event: 31, no price: 6 |

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 782 | 67.0% [63.6%, 70.2%] | 0.5912 [0.5644, 0.6169] | 0.2045 [0.1930, 0.2157] |
| Total | Always home | 782 | 57.5% [54.1%, 61.0%] | 14.6635 [13.4710, 15.9002] | 0.4246 [0.3900, 0.4604] |
| Total | Expanding league rate | 782 | 54.6% [51.1%, 58.1%] | 0.6967 [0.6850, 0.7082] | 0.2514 [0.2458, 0.2569] |
| Total | Market | 19 | 63.2% [41.0%, 80.9%] | 0.6206 [0.4982, 0.7700] | 0.2153 [0.1569, 0.2851] |
| Total | Model on market games | 19 | 57.9% [36.3%, 76.9%] | 0.7054 [0.5508, 0.8785] | 0.2536 [0.1823, 0.3332] |
| Total | Fixed 10/90 model-market blend (set in advance) | 19 | 57.9% [36.3%, 76.9%] | 0.6262 [0.5049, 0.7713] | 0.2180 [0.1606, 0.2864] |
| ABA | Model | 66 | 65.2% [53.1%, 75.5%] | 0.5621 [0.4637, 0.6683] | 0.1957 [0.1536, 0.2421] |
| ABA | Always home | 66 | 57.6% [45.6%, 68.8%] | 14.6528 [10.4663, 18.8393] | 0.4242 [0.3030, 0.5455] |
| ABA | Expanding league rate | 66 | 57.6% [45.6%, 68.8%] | 0.6913 [0.6427, 0.7428] | 0.2490 [0.2250, 0.2742] |
| ABA | Market | 1 | 100.0% [20.7%, 100.0%] | 0.3937 [0.3937, 0.3937] | 0.1059 [0.1059, 0.1059] |
| ABA | Model on market games | 1 | 100.0% [20.7%, 100.0%] | 0.4325 [0.4325, 0.4325] | 0.1233 [0.1233, 0.1233] |
| ABA | Fixed 10/90 model-market blend (set in advance) | 1 | 100.0% [20.7%, 100.0%] | 0.3975 [0.3975, 0.3975] | 0.1076 [0.1076, 0.1076] |
| ARG_LNB | Model | 83 | 63.9% [53.1%, 73.4%] | 0.6280 [0.5551, 0.6999] | 0.2200 [0.1864, 0.2528] |
| ARG_LNB | Always home | 83 | 56.6% [45.9%, 66.8%] | 14.9807 [11.2355, 18.7258] | 0.4337 [0.3253, 0.5422] |
| ARG_LNB | Expanding league rate | 83 | 57.8% [47.1%, 67.9%] | 0.6928 [0.6600, 0.7268] | 0.2497 [0.2336, 0.2665] |
| ARG_LNB | Market | 5 | 60.0% [23.1%, 88.2%] | 0.6807 [0.3959, 1.0530] | 0.2412 [0.1093, 0.4103] |
| ARG_LNB | Model on market games | 5 | 80.0% [37.6%, 96.4%] | 0.6700 [0.4019, 1.0687] | 0.2347 [0.1119, 0.4157] |
| ARG_LNB | Fixed 10/90 model-market blend (set in advance) | 5 | 60.0% [23.1%, 88.2%] | 0.6791 [0.3984, 1.0586] | 0.2403 [0.1105, 0.4128] |
| E | Model | 117 | 59.8% [50.8%, 68.3%] | 0.6459 [0.5697, 0.7264] | 0.2283 [0.1948, 0.2630] |
| E | Always home | 117 | 53.8% [44.8%, 62.6%] | 15.9410 [12.6937, 18.8930] | 0.4615 [0.3675, 0.5470] |
| E | Expanding league rate | 117 | 53.8% [44.8%, 62.6%] | 0.6960 [0.6810, 0.7125] | 0.2514 [0.2439, 0.2595] |
| E | Market | 6 | 66.7% [30.0%, 90.3%] | 0.5784 [0.3940, 0.7965] | 0.1953 [0.1065, 0.3005] |
| E | Model on market games | 6 | 66.7% [30.0%, 90.3%] | 0.6558 [0.3348, 1.0414] | 0.2286 [0.0842, 0.4010] |
| E | Fixed 10/90 model-market blend (set in advance) | 6 | 66.7% [30.0%, 90.3%] | 0.5834 [0.3878, 0.8046] | 0.1979 [0.1038, 0.3044] |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 153 | 71.9% [64.3%, 78.4%] | 0.5642 [0.5036, 0.6298] | 0.1903 [0.1645, 0.2168] |
| FEC | Always home | 153 | 61.4% [53.5%, 68.8%] | 13.3189 [10.6100, 15.8021] | 0.3856 [0.3072, 0.4575] |
| FEC | Expanding league rate | 153 | 60.8% [52.9%, 68.2%] | 0.6897 [0.6486, 0.7305] | 0.2467 [0.2275, 0.2653] |
| FEC | Market | 3 | 66.7% [20.8%, 93.9%] | 0.5225 [0.2869, 0.9770] | 0.1732 [0.0622, 0.3888] |
| FEC | Model on market games | 3 | 33.3% [6.1%, 79.2%] | 0.7001 [0.4157, 0.9881] | 0.2538 [0.1157, 0.3940] |
| FEC | Fixed 10/90 model-market blend (set in advance) | 3 | 66.7% [20.8%, 93.9%] | 0.5360 [0.2981, 0.9781] | 0.1785 [0.0664, 0.3894] |
| JP_B1 | Model | 0 | — | — | — |
| JP_B1 | Always home | 0 | — | — | — |
| JP_B1 | Expanding league rate | 0 | — | — | — |
| JP_B1 | Market (no market data) | 0 | — | — | — |
| JP_B2 | Model | 0 | — | — | — |
| JP_B2 | Always home | 0 | — | — | — |
| JP_B2 | Expanding league rate | 0 | — | — | — |
| JP_B2 | Market (no market data) | 0 | — | — | — |
| KBL | Model | 73 | 54.8% [43.4%, 65.7%] | 0.6902 [0.6332, 0.7514] | 0.2482 [0.2217, 0.2771] |
| KBL | Always home | 73 | 56.2% [44.8%, 67.0%] | 15.1403 [11.3552, 18.9254] | 0.4384 [0.3288, 0.5479] |
| KBL | Expanding league rate | 73 | 57.5% [46.1%, 68.2%] | 0.6905 [0.6604, 0.7197] | 0.2486 [0.2337, 0.2630] |
| KBL | Market | 1 | 0.0% [0.0%, 79.3%] | 1.0173 [1.0173, 1.0173] | 0.4076 [0.4076, 0.4076] |
| KBL | Model on market games | 1 | 100.0% [20.7%, 100.0%] | 0.5455 [0.5455, 0.5455] | 0.1768 [0.1768, 0.1768] |
| KBL | Fixed 10/90 model-market blend (set in advance) | 1 | 0.0% [0.0%, 79.3%] | 0.9614 [0.9614, 0.9614] | 0.3815 [0.3815, 0.3815] |
| NBA | Model | 96 | 57.3% [47.3%, 66.7%] | 0.6812 [0.6253, 0.7375] | 0.2438 [0.2177, 0.2705] |
| NBA | Always home | 96 | 51.0% [41.2%, 60.8%] | 16.9096 [13.6716, 20.5074] | 0.4896 [0.3958, 0.5938] |
| NBA | Expanding league rate | 96 | 49.0% [39.2%, 58.8%] | 0.6962 [0.6869, 0.7055] | 0.2515 [0.2469, 0.2561] |
| NBA | Market | 3 | 66.7% [20.8%, 93.9%] | 0.6465 [0.5463, 0.7274] | 0.2269 [0.1772, 0.2671] |
| NBA | Model on market games | 3 | 0.0% [0.0%, 56.1%] | 1.0133 [0.9024, 1.1797] | 0.4043 [0.3533, 0.4798] |
| NBA | Fixed 10/90 model-market blend (set in advance) | 3 | 33.3% [6.1%, 79.2%] | 0.6780 [0.5764, 0.7486] | 0.2425 [0.1919, 0.2777] |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 59 | 74.6% [62.2%, 83.9%] | 0.5721 [0.5064, 0.6466] | 0.1932 [0.1628, 0.2272] |
| TR_BSL | Always home | 59 | 64.4% [51.7%, 75.4%] | 12.2935 [8.1956, 16.9767] | 0.3559 [0.2373, 0.4915] |
| TR_BSL | Expanding league rate | 59 | 64.4% [51.7%, 75.4%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| TR_BSL | Market (no market data) | 0 | — | — | — |
| UKR | Model | 37 | 67.6% [51.5%, 80.4%] | 0.5193 [0.4236, 0.6158] | 0.1730 [0.1296, 0.2168] |
| UKR | Always home | 37 | 73.0% [57.0%, 84.6%] | 9.3348 [4.6674, 14.0022] | 0.2703 [0.1351, 0.4054] |
| UKR | Expanding league rate | 37 | 67.6% [51.5%, 80.4%] | 0.6231 [0.5609, 0.6846] | 0.2160 [0.1858, 0.2459] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 261 | 55.0% | 55.6% |
| Total | 60%–70% | 231 | 64.8% | 61.0% |
| Total | 70%–80% | 164 | 75.0% | 75.0% |
| Total | 80%–90% | 89 | 84.7% | 88.8% |
| Total | 90%–100% | 37 | 94.4% | 97.3% |
| ABA | 50%–60% | 12 | 55.4% | 50.0% |
| ABA | 60%–70% | 19 | 64.4% | 42.1% |
| ABA | 70%–80% | 17 | 75.2% | 64.7% |
| ABA | 80%–90% | 14 | 86.8% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 27 | 54.9% | 55.6% |
| ARG_LNB | 60%–70% | 30 | 64.6% | 56.7% |
| ARG_LNB | 70%–80% | 22 | 75.4% | 77.3% |
| ARG_LNB | 80%–90% | 4 | 84.0% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 29 | 55.0% | 48.3% |
| E | 60%–70% | 35 | 65.3% | 45.7% |
| E | 70%–80% | 36 | 75.0% | 72.2% |
| E | 80%–90% | 15 | 84.2% | 80.0% |
| E | 90%–100% | 2 | 94.5% | 100.0% |
| ECW | 50%–60% | 21 | 54.7% | 81.0% |
| ECW | 60%–70% | 18 | 64.9% | 83.3% |
| ECW | 70%–80% | 14 | 76.1% | 78.6% |
| ECW | 80%–90% | 24 | 85.0% | 83.3% |
| ECW | 90%–100% | 21 | 95.1% | 100.0% |
| FEC | 50%–60% | 43 | 54.8% | 60.5% |
| FEC | 60%–70% | 48 | 65.1% | 66.7% |
| FEC | 70%–80% | 31 | 75.2% | 77.4% |
| FEC | 80%–90% | 22 | 84.3% | 90.9% |
| FEC | 90%–100% | 9 | 93.9% | 88.9% |
| JP_B1 | 50%–60% | 0 | — | — |
| JP_B1 | 60%–70% | 0 | — | — |
| JP_B1 | 70%–80% | 0 | — | — |
| JP_B1 | 80%–90% | 0 | — | — |
| JP_B1 | 90%–100% | 0 | — | — |
| JP_B2 | 50%–60% | 0 | — | — |
| JP_B2 | 60%–70% | 0 | — | — |
| JP_B2 | 70%–80% | 0 | — | — |
| JP_B2 | 80%–90% | 0 | — | — |
| JP_B2 | 90%–100% | 0 | — | — |
| KBL | 50%–60% | 44 | 55.4% | 47.7% |
| KBL | 60%–70% | 19 | 64.3% | 73.7% |
| KBL | 70%–80% | 9 | 72.3% | 44.4% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 48 | 55.0% | 52.1% |
| NBA | 60%–70% | 35 | 64.3% | 60.0% |
| NBA | 70%–80% | 12 | 74.9% | 66.7% |
| NBA | 80%–90% | 1 | 81.7% | 100.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 26 | 54.9% | 69.2% |
| TR_BSL | 60%–70% | 15 | 64.1% | 66.7% |
| TR_BSL | 70%–80% | 15 | 75.0% | 93.3% |
| TR_BSL | 80%–90% | 3 | 81.7% | 66.7% |
| TR_BSL | 90%–100% | 0 | — | — |
| UKR | 50%–60% | 11 | 56.1% | 27.3% |
| UKR | 60%–70% | 12 | 65.2% | 66.7% |
| UKR | 70%–80% | 8 | 74.9% | 100.0% |
| UKR | 80%–90% | 5 | 84.5% | 100.0% |
| UKR | 90%–100% | 1 | 90.0% | 100.0% |

### Basketball score diagnostics

| League | Measure | n | Value |
|---|---|---:|---:|
| Total | Margin MAE | 782 | 10.5238 |
| Total | Total MAE | 782 | 13.7668 |
| Total | 80% margin interval coverage | 782 | 82.5% |
| Total | 80% total interval coverage | 782 | 79.2% |
| Total | 80% margin interval mean width | 782 | 35.6872 |
| Total | 80% total interval mean width | 782 | 43.3615 |
| ABA | Margin MAE | 66 | 8.5371 |
| ABA | Total MAE | 66 | 13.1016 |
| ABA | 80% margin interval coverage | 66 | 78.8% |
| ABA | 80% total interval coverage | 66 | 80.3% |
| ABA | 80% margin interval mean width | 66 | 29.0163 |
| ABA | 80% total interval mean width | 66 | 45.4331 |
| ARG_LNB | Margin MAE | 83 | 9.5662 |
| ARG_LNB | Total MAE | 83 | 15.3733 |
| ARG_LNB | 80% margin interval coverage | 83 | 84.3% |
| ARG_LNB | 80% total interval coverage | 83 | 69.9% |
| ARG_LNB | 80% margin interval mean width | 83 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 83 | 39.7370 |
| E | Margin MAE | 117 | 10.2032 |
| E | Total MAE | 117 | 16.2176 |
| E | 80% margin interval coverage | 117 | 78.6% |
| E | 80% total interval coverage | 117 | 75.2% |
| E | 80% margin interval mean width | 117 | 29.7505 |
| E | 80% total interval mean width | 117 | 45.9507 |
| ECW | Margin MAE | 98 | 13.1501 |
| ECW | Total MAE | 98 | 12.8026 |
| ECW | 80% margin interval coverage | 98 | 81.6% |
| ECW | 80% total interval coverage | 98 | 84.7% |
| ECW | 80% margin interval mean width | 98 | 45.1193 |
| ECW | 80% total interval mean width | 98 | 44.1885 |
| FEC | Margin MAE | 153 | 11.2839 |
| FEC | Total MAE | 153 | 12.7516 |
| FEC | 80% margin interval coverage | 153 | 88.2% |
| FEC | 80% total interval coverage | 153 | 77.8% |
| FEC | 80% margin interval mean width | 153 | 42.3996 |
| FEC | 80% total interval mean width | 153 | 39.3057 |
| JP_B1 | Margin MAE | 0 | — |
| JP_B1 | Total MAE | 0 | — |
| JP_B1 | 80% margin interval coverage | 0 | — |
| JP_B1 | 80% total interval coverage | 0 | — |
| JP_B1 | 80% margin interval mean width | 0 | — |
| JP_B1 | 80% total interval mean width | 0 | — |
| JP_B2 | Margin MAE | 0 | — |
| JP_B2 | Total MAE | 0 | — |
| JP_B2 | 80% margin interval coverage | 0 | — |
| JP_B2 | 80% total interval coverage | 0 | — |
| JP_B2 | 80% margin interval mean width | 0 | — |
| JP_B2 | 80% total interval mean width | 0 | — |
| KBL | Margin MAE | 73 | 8.6180 |
| KBL | Total MAE | 73 | 13.7821 |
| KBL | 80% margin interval coverage | 73 | 83.6% |
| KBL | 80% total interval coverage | 73 | 79.5% |
| KBL | 80% margin interval mean width | 73 | 31.8787 |
| KBL | 80% total interval mean width | 73 | 43.9160 |
| NBA | Margin MAE | 96 | 11.4593 |
| NBA | Total MAE | 96 | 13.3290 |
| NBA | 80% margin interval coverage | 96 | 82.3% |
| NBA | 80% total interval coverage | 96 | 86.5% |
| NBA | 80% margin interval mean width | 96 | 37.3549 |
| NBA | 80% total interval mean width | 96 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 59 | 8.5049 |
| TR_BSL | Total MAE | 59 | 12.8330 |
| TR_BSL | 80% margin interval coverage | 59 | 78.0% |
| TR_BSL | 80% total interval coverage | 59 | 79.7% |
| TR_BSL | 80% margin interval mean width | 59 | 30.6974 |
| TR_BSL | 80% total interval mean width | 59 | 42.5906 |
| UKR | Margin MAE | 37 | 11.6831 |
| UKR | Total MAE | 37 | 12.9460 |
| UKR | 80% margin interval coverage | 37 | 81.1% |
| UKR | 80% total interval coverage | 37 | 81.1% |
| UKR | 80% margin interval mean width | 37 | 33.0847 |
| UKR | 80% total interval mean width | 37 | 41.0022 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 782 | 26 | 13 | 13 |
| ABA | 66 | 0 | 0 | 0 |
| ARG_LNB | 83 | 5 | 4 | 1 |
| E | 117 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 153 | 0 | 0 | 0 |
| JP_B1 | 0 | 0 | 0 | 0 |
| JP_B2 | 0 | 0 | 0 | 0 |
| KBL | 73 | 13 | 6 | 7 |
| NBA | 96 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 59 | 6 | 3 | 3 |
| UKR | 37 | 2 | 0 | 2 |

### Selected forecasts

Favourite probability at least 65%, registered 2026-12-23T00:00:00+00:00. Excluded leagues: ABA, E, KBL.
- ABA excluded. Favourites were overstated or below the always-home baseline when the policy was registered.
- E excluded. Favourites were overstated or below the always-home baseline when the policy was registered.
- KBL excluded. Favourites were overstated or below the always-home baseline when the policy was registered.

#### Frozen at or after registration (the only prospective evidence)

Scored games 0. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 0 | 0 | 0 | — | — | — | — | — |

#### Retrospective, thresholds chosen after these results were seen

Scored games 782. Removed by league exclusion 131.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 265 | 782 | 131 | 33.9% | 100.0% | 80.4% [75.2%, 84.7%] | 0.4675 [0.4130, 0.5231] | 0.1498 [0.1271, 0.1731] |
| ABA (excluded) | 0 | 66 | 42 | — | — | — | — | — |
| ARG_LNB | 38 | 83 | 0 | 45.8% | 14.3% | 68.4% [52.5%, 80.9%] | 0.5842 [0.4468, 0.7307] | 0.2009 [0.1383, 0.2685] |
| E (excluded) | 0 | 117 | 72 | — | — | — | — | — |
| ECW | 67 | 98 | 0 | 68.4% | 25.3% | 88.1% [78.2%, 93.8%] | 0.3467 [0.2386, 0.4816] | 0.1046 [0.0607, 0.1587] |
| FEC | 88 | 153 | 0 | 57.5% | 33.2% | 80.7% [71.2%, 87.6%] | 0.4827 [0.3838, 0.5986] | 0.1530 [0.1119, 0.1988] |
| KBL (excluded) | 0 | 73 | 17 | — | — | — | — | — |
| NBA | 27 | 96 | 0 | 28.1% | 10.2% | 66.7% [47.8%, 81.4%] | 0.6457 [0.4840, 0.8226] | 0.2256 [0.1516, 0.3069] |
| TR_BSL | 24 | 59 | 0 | 40.7% | 9.1% | 83.3% [64.1%, 93.3%] | 0.4581 [0.3270, 0.6182] | 0.1413 [0.0823, 0.2121] |
| UKR | 21 | 37 | 0 | 56.8% | 7.9% | 90.5% [71.1%, 97.3%] | 0.3591 [0.2560, 0.4858] | 0.1006 [0.0553, 0.1589] |

## Football

Ledger cutoff (UTC) **2026-12-23T14:28:01.412421+00:00**.
Class order is home, draw, away.
Excluded 128 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 7, FR1 11, IT1 27, NL1 15, PT1 13, TR1 5).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, fixture review: 27, no verified kickoff: 128, pending: 61, scored: 507.
Archived odds join for scored games: no capture before start: 507.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| DE1 | 48 | 0 | 0 | 18 / 0 / 0 | no capture before start: 48 |
| EN1 | 67 | 0 | 0 | 19 / 0 / 0 | no capture before start: 67 |
| EN2 | 112 | 0 | 0 | 36 / 0 / 0 | no capture before start: 112 |
| ES1 | 57 | 0 | 0 | 18 / 0 / 0 | no capture before start: 57 |
| FR1 | 42 | 0 | 0 | 9 / 0 / 0 | no capture before start: 42 |
| IT1 | 61 | 0 | 0 | 20 / 0 / 0 | no capture before start: 61 |
| NL1 | 52 | 0 | 0 | 15 / 0 / 0 | no capture before start: 52 |
| PT1 | 38 | 0 | 0 | 16 / 0 / 0 | no capture before start: 38 |
| TR1 | 30 | 0 | 0 | 12 / 0 / 0 | no capture before start: 30 |

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 507 | 51.1% [46.7%, 55.4%] | 1.0127 [0.9791, 1.0484] | 0.6059 [0.5820, 0.6312] |
| Total | Always home | 507 | 42.6% [38.4%, 46.9%] | 19.8240 [18.3934, 21.3228] | 1.1479 [1.0651, 1.2347] |
| Total | Expanding league rate | 507 | 39.6% [35.5%, 44.0%] | 1.1132 [1.0874, 1.1386] | 0.6746 [0.6586, 0.6901] |
| Total | Market (no market data) | 0 | — | — | — |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 48 | 58.3% [44.3%, 71.2%] | 0.9773 [0.8445, 1.1190] | 0.5818 [0.4881, 0.6827] |
| DE1 | Always home | 48 | 52.1% [38.3%, 65.5%] | 16.5498 [12.2325, 21.5867] | 0.9583 [0.7083, 1.2500] |
| DE1 | Expanding league rate | 48 | 52.1% [38.3%, 65.5%] | 1.0719 [0.9649, 1.1957] | 0.6440 [0.5754, 0.7175] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 67 | 47.8% [36.3%, 59.5%] | 1.0337 [0.9514, 1.1167] | 0.6203 [0.5615, 0.6792] |
| EN1 | Always home | 67 | 44.8% [33.5%, 56.6%] | 19.0737 [14.9496, 23.1977] | 1.1045 [0.8657, 1.3433] |
| EN1 | Expanding league rate | 67 | 44.8% [33.5%, 56.6%] | 1.0911 [1.0394, 1.1445] | 0.6627 [0.6267, 0.6994] |
| EN1 | Market (no market data) | 0 | — | — | — |
| EN2 | Model | 112 | 48.2% [39.2%, 57.4%] | 1.0678 [1.0045, 1.1283] | 0.6457 [0.6003, 0.6891] |
| EN2 | Always home | 112 | 44.6% [35.8%, 53.9%] | 19.1197 [16.0359, 22.2035] | 1.1071 [0.9286, 1.2857] |
| EN2 | Expanding league rate | 112 | 44.6% [35.8%, 53.9%] | 1.1013 [1.0518, 1.1504] | 0.6651 [0.6334, 0.6962] |
| EN2 | Market (no market data) | 0 | — | — | — |
| ES1 | Model | 57 | 54.4% [41.6%, 66.6%] | 0.9714 [0.8621, 1.0855] | 0.5756 [0.4995, 0.6545] |
| ES1 | Always home | 57 | 35.1% [24.0%, 48.1%] | 22.4199 [18.1783, 26.6615] | 1.2982 [1.0526, 1.5439] |
| ES1 | Expanding league rate | 57 | 21.1% [12.5%, 33.3%] | 1.1706 [1.1169, 1.2224] | 0.7178 [0.6822, 0.7518] |
| ES1 | Market (no market data) | 0 | — | — | — |
| FR1 | Model | 42 | 50.0% [35.5%, 64.5%] | 1.0336 [0.9216, 1.1404] | 0.6232 [0.5427, 0.6989] |
| FR1 | Always home | 42 | 40.5% [27.0%, 55.5%] | 20.5588 [15.6247, 25.4929] | 1.1905 [0.9048, 1.4762] |
| FR1 | Expanding league rate | 42 | 40.5% [27.0%, 55.5%] | 1.0525 [0.9342, 1.2003] | 0.6402 [0.5685, 0.7217] |
| FR1 | Market (no market data) | 0 | — | — | — |
| IT1 | Model | 61 | 49.2% [37.1%, 61.4%] | 1.0152 [0.9123, 1.1267] | 0.6056 [0.5324, 0.6830] |
| IT1 | Always home | 61 | 42.6% [31.0%, 55.1%] | 19.8173 [15.2877, 24.3470] | 1.1475 [0.8852, 1.4098] |
| IT1 | Expanding league rate | 61 | 36.1% [25.2%, 48.6%] | 1.1014 [1.0446, 1.1582] | 0.6688 [0.6306, 0.7077] |
| IT1 | Market (no market data) | 0 | — | — | — |
| NL1 | Model | 52 | 48.1% [35.1%, 61.3%] | 1.0244 [0.9106, 1.1483] | 0.6129 [0.5340, 0.6991] |
| NL1 | Always home | 52 | 38.5% [26.5%, 52.0%] | 21.2546 [16.6052, 25.9041] | 1.2308 [0.9615, 1.5000] |
| NL1 | Expanding league rate | 52 | 34.6% [23.2%, 48.2%] | 1.1179 [1.0424, 1.1960] | 0.6779 [0.6278, 0.7297] |
| NL1 | Market (no market data) | 0 | — | — | — |
| PT1 | Model | 38 | 52.6% [37.3%, 67.5%] | 0.9579 [0.8389, 1.0780] | 0.5676 [0.4832, 0.6533] |
| PT1 | Always home | 38 | 39.5% [25.6%, 55.3%] | 20.9050 [15.4516, 26.3585] | 1.2105 [0.8947, 1.5263] |
| PT1 | Expanding league rate | 38 | 39.5% [25.6%, 55.3%] | 1.1491 [1.0496, 1.2556] | 0.6990 [0.6333, 0.7673] |
| PT1 | Market (no market data) | 0 | — | — | — |
| TR1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9100 [0.7642, 1.0627] | 0.5336 [0.4281, 0.6447] |
| TR1 | Always home | 30 | 43.3% [27.4%, 60.8%] | 19.5720 [13.8155, 25.3284] | 1.1333 [0.8000, 1.4667] |
| TR1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.2185 [1.0869, 1.3678] | 0.7257 [0.6566, 0.8009] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 78 | 38.4% | 38.5% |
| Total | 40%–50% | 221 | 44.8% | 47.1% |
| Total | 50%–60% | 126 | 54.4% | 54.8% |
| Total | 60%–70% | 57 | 63.7% | 68.4% |
| Total | 70%–80% | 21 | 73.9% | 66.7% |
| Total | 80%–90% | 4 | 83.0% | 75.0% |
| Total | 90%–100% | 0 | — | — |
| BR1 | 30%–40% | 0 | — | — |
| BR1 | 40%–50% | 0 | — | — |
| BR1 | 50%–60% | 0 | — | — |
| BR1 | 60%–70% | 0 | — | — |
| BR1 | 70%–80% | 0 | — | — |
| BR1 | 80%–90% | 0 | — | — |
| BR1 | 90%–100% | 0 | — | — |
| DE1 | 30%–40% | 3 | 39.4% | 33.3% |
| DE1 | 40%–50% | 16 | 44.4% | 68.8% |
| DE1 | 50%–60% | 15 | 53.6% | 46.7% |
| DE1 | 60%–70% | 11 | 65.2% | 63.6% |
| DE1 | 70%–80% | 1 | 77.8% | 100.0% |
| DE1 | 80%–90% | 2 | 83.3% | 50.0% |
| DE1 | 90%–100% | 0 | — | — |
| EN1 | 30%–40% | 9 | 38.2% | 22.2% |
| EN1 | 40%–50% | 36 | 45.2% | 47.2% |
| EN1 | 50%–60% | 16 | 55.1% | 62.5% |
| EN1 | 60%–70% | 6 | 62.8% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 25 | 38.1% | 48.0% |
| EN2 | 40%–50% | 51 | 44.8% | 45.1% |
| EN2 | 50%–60% | 27 | 54.3% | 55.6% |
| EN2 | 60%–70% | 8 | 62.2% | 50.0% |
| EN2 | 70%–80% | 1 | 70.1% | 0.0% |
| EN2 | 80%–90% | 0 | — | — |
| EN2 | 90%–100% | 0 | — | — |
| ES1 | 30%–40% | 10 | 38.4% | 30.0% |
| ES1 | 40%–50% | 20 | 44.8% | 50.0% |
| ES1 | 50%–60% | 16 | 54.9% | 62.5% |
| ES1 | 60%–70% | 5 | 63.4% | 60.0% |
| ES1 | 70%–80% | 5 | 73.7% | 80.0% |
| ES1 | 80%–90% | 1 | 84.1% | 100.0% |
| ES1 | 90%–100% | 0 | — | — |
| FR1 | 30%–40% | 4 | 37.1% | 50.0% |
| FR1 | 40%–50% | 22 | 44.8% | 50.0% |
| FR1 | 50%–60% | 11 | 54.7% | 45.5% |
| FR1 | 60%–70% | 5 | 63.9% | 60.0% |
| FR1 | 70%–80% | 0 | — | — |
| FR1 | 80%–90% | 0 | — | — |
| FR1 | 90%–100% | 0 | — | — |
| IT1 | 30%–40% | 11 | 38.5% | 27.3% |
| IT1 | 40%–50% | 22 | 44.8% | 45.5% |
| IT1 | 50%–60% | 18 | 54.4% | 55.6% |
| IT1 | 60%–70% | 8 | 64.3% | 75.0% |
| IT1 | 70%–80% | 2 | 73.7% | 50.0% |
| IT1 | 80%–90% | 0 | — | — |
| IT1 | 90%–100% | 0 | — | — |
| NL1 | 30%–40% | 6 | 39.3% | 50.0% |
| NL1 | 40%–50% | 24 | 44.6% | 37.5% |
| NL1 | 50%–60% | 12 | 54.4% | 50.0% |
| NL1 | 60%–70% | 3 | 62.5% | 100.0% |
| NL1 | 70%–80% | 6 | 73.5% | 50.0% |
| NL1 | 80%–90% | 1 | 81.0% | 100.0% |
| NL1 | 90%–100% | 0 | — | — |
| PT1 | 30%–40% | 6 | 38.5% | 50.0% |
| PT1 | 40%–50% | 18 | 44.5% | 38.9% |
| PT1 | 50%–60% | 6 | 52.8% | 33.3% |
| PT1 | 60%–70% | 5 | 63.7% | 100.0% |
| PT1 | 70%–80% | 3 | 76.2% | 100.0% |
| PT1 | 80%–90% | 0 | — | — |
| PT1 | 90%–100% | 0 | — | — |
| TR1 | 30%–40% | 4 | 39.1% | 25.0% |
| TR1 | 40%–50% | 12 | 44.1% | 50.0% |
| TR1 | 50%–60% | 5 | 54.6% | 80.0% |
| TR1 | 60%–70% | 6 | 63.6% | 83.3% |
| TR1 | 70%–80% | 3 | 72.9% | 66.7% |
| TR1 | 80%–90% | 0 | — | — |
| TR1 | 90%–100% | 0 | — | — |

### Model top picks and actual outcomes

| League | Class | Top pick n | Top pick rate | Actual n | Actual rate | Mean probability |
|---|---|---:|---:|---:|---:|---:|
| Total | home | 341 | 67.3% | 216 | 42.6% | 44.1% |
| Total | draw | 0 | 0.0% | 132 | 26.0% | 23.5% |
| Total | away | 166 | 32.7% | 159 | 31.4% | 32.4% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 38 | 79.2% | 25 | 52.1% | 48.7% |
| DE1 | draw | 0 | 0.0% | 9 | 18.8% | 21.1% |
| DE1 | away | 10 | 20.8% | 14 | 29.2% | 30.2% |
| EN1 | home | 48 | 71.6% | 30 | 44.8% | 45.3% |
| EN1 | draw | 0 | 0.0% | 22 | 32.8% | 24.6% |
| EN1 | away | 19 | 28.4% | 15 | 22.4% | 30.1% |
| EN2 | home | 77 | 68.8% | 50 | 44.6% | 43.7% |
| EN2 | draw | 0 | 0.0% | 32 | 28.6% | 24.6% |
| EN2 | away | 35 | 31.2% | 30 | 26.8% | 31.7% |
| ES1 | home | 41 | 71.9% | 20 | 35.1% | 46.2% |
| ES1 | draw | 0 | 0.0% | 15 | 26.3% | 23.4% |
| ES1 | away | 16 | 28.1% | 22 | 38.6% | 30.4% |
| FR1 | home | 29 | 69.0% | 17 | 40.5% | 43.2% |
| FR1 | draw | 0 | 0.0% | 6 | 14.3% | 23.8% |
| FR1 | away | 13 | 31.0% | 19 | 45.2% | 32.9% |
| IT1 | home | 33 | 54.1% | 26 | 42.6% | 41.5% |
| IT1 | draw | 0 | 0.0% | 15 | 24.6% | 24.0% |
| IT1 | away | 28 | 45.9% | 20 | 32.8% | 34.5% |
| NL1 | home | 30 | 57.7% | 20 | 38.5% | 42.8% |
| NL1 | draw | 0 | 0.0% | 12 | 23.1% | 20.8% |
| NL1 | away | 22 | 42.3% | 20 | 38.5% | 36.4% |
| PT1 | home | 25 | 65.8% | 15 | 39.5% | 41.9% |
| PT1 | draw | 0 | 0.0% | 13 | 34.2% | 24.6% |
| PT1 | away | 13 | 34.2% | 10 | 26.3% | 33.5% |
| TR1 | home | 20 | 66.7% | 13 | 43.3% | 43.6% |
| TR1 | draw | 0 | 0.0% | 8 | 26.7% | 22.9% |
| TR1 | away | 10 | 33.3% | 9 | 30.0% | 33.5% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 175 | 0 | 41 |
| Total | draw | 91 | 0 | 41 |
| Total | away | 75 | 0 | 84 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 22 | 0 | 3 |
| DE1 | draw | 8 | 0 | 1 |
| DE1 | away | 8 | 0 | 6 |
| EN1 | home | 25 | 0 | 5 |
| EN1 | draw | 15 | 0 | 7 |
| EN1 | away | 8 | 0 | 7 |
| EN2 | home | 39 | 0 | 11 |
| EN2 | draw | 23 | 0 | 9 |
| EN2 | away | 15 | 0 | 15 |
| ES1 | home | 19 | 0 | 1 |
| ES1 | draw | 12 | 0 | 3 |
| ES1 | away | 10 | 0 | 12 |
| FR1 | home | 13 | 0 | 4 |
| FR1 | draw | 5 | 0 | 1 |
| FR1 | away | 11 | 0 | 8 |
| IT1 | home | 17 | 0 | 9 |
| IT1 | draw | 9 | 0 | 6 |
| IT1 | away | 7 | 0 | 13 |
| NL1 | home | 15 | 0 | 5 |
| NL1 | draw | 5 | 0 | 7 |
| NL1 | away | 10 | 0 | 10 |
| PT1 | home | 13 | 0 | 2 |
| PT1 | draw | 9 | 0 | 4 |
| PT1 | away | 3 | 0 | 7 |
| TR1 | home | 12 | 0 | 1 |
| TR1 | draw | 5 | 0 | 3 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 2 | 9.4% | 50.0% |
| Total | 10%–20% | 63 | 17.3% | 19.0% |
| Total | 20%–30% | 438 | 24.4% | 26.9% |
| Total | 30%–40% | 4 | 30.9% | 25.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 13 | 17.0% | 15.4% |
| DE1 | 20%–30% | 33 | 22.7% | 18.2% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 3 | 19.2% | 33.3% |
| EN1 | 20%–30% | 64 | 24.8% | 32.8% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 108 | 24.8% | 27.8% |
| ES1 | 0%–10% | 1 | 9.3% | 0.0% |
| ES1 | 10%–20% | 8 | 16.9% | 12.5% |
| ES1 | 20%–30% | 46 | 24.5% | 28.3% |
| ES1 | 30%–40% | 2 | 31.1% | 50.0% |
| FR1 | 10%–20% | 2 | 19.1% | 0.0% |
| FR1 | 20%–30% | 39 | 23.9% | 15.4% |
| FR1 | 30%–40% | 1 | 30.7% | 0.0% |
| IT1 | 10%–20% | 6 | 17.6% | 33.3% |
| IT1 | 20%–30% | 55 | 24.7% | 23.6% |
| NL1 | 10%–20% | 14 | 16.6% | 14.3% |
| NL1 | 20%–30% | 38 | 22.3% | 26.3% |
| PT1 | 10%–20% | 6 | 16.9% | 0.0% |
| PT1 | 20%–30% | 32 | 26.1% | 40.6% |
| TR1 | 10%–20% | 7 | 17.8% | 28.6% |
| TR1 | 20%–30% | 23 | 24.5% | 26.1% |

### Selected forecasts

Favourite probability at least 60%, registered 2026-12-23T00:00:00+00:00. Excluded leagues: none.

#### Frozen at or after registration (the only prospective evidence)

Scored games 0. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 0 | 0 | 0 | — | — | — | — | — |

#### Retrospective, thresholds chosen after these results were seen

Scored games 507. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 82 | 507 | 0 | 16.2% | 100.0% | 68.3% [57.6%, 77.4%] | 0.8314 [0.6940, 0.9777] | 0.4771 [0.3792, 0.5812] |
| DE1 | 14 | 48 | 0 | 29.2% | 17.1% | 64.3% [38.8%, 83.7%] | 0.8965 [0.5525, 1.2870] | 0.5235 [0.2807, 0.8053] |
| EN1 | 6 | 67 | 0 | 9.0% | 7.3% | 50.0% [18.8%, 81.2%] | 1.0071 [0.6051, 1.4139] | 0.6130 [0.3174, 0.9076] |
| EN2 | 9 | 112 | 0 | 8.0% | 11.0% | 44.4% [18.9%, 73.3%] | 1.1308 [0.7433, 1.5187] | 0.7056 [0.4145, 0.9937] |
| ES1 | 11 | 57 | 0 | 19.3% | 13.4% | 72.7% [43.4%, 90.3%] | 0.7424 [0.3844, 1.1847] | 0.4116 [0.1601, 0.7099] |
| FR1 | 5 | 42 | 0 | 11.9% | 6.1% | 60.0% [23.1%, 88.2%] | 1.0020 [0.4544, 1.5853] | 0.5840 [0.2019, 0.9829] |
| IT1 | 10 | 61 | 0 | 16.4% | 12.2% | 70.0% [39.7%, 89.2%] | 0.8374 [0.5071, 1.2850] | 0.4731 [0.2422, 0.7898] |
| NL1 | 10 | 52 | 0 | 19.2% | 12.2% | 70.0% [39.7%, 89.2%] | 0.8469 [0.3863, 1.3608] | 0.4804 [0.1586, 0.8337] |
| PT1 | 8 | 38 | 0 | 21.1% | 9.8% | 100.0% [67.6%, 100.0%] | 0.3840 [0.3164, 0.4438] | 0.1570 [0.1150, 0.1946] |
| TR1 | 9 | 30 | 0 | 30.0% | 11.0% | 77.8% [45.3%, 93.7%] | 0.7011 [0.3981, 1.0989] | 0.3921 [0.1650, 0.6945] |

### Football double chance

An easier target (two of three outcomes). Do not compare it with 1X2 accuracy.

| League | n | Double chance hit rate (95% CI) | Always home or draw |
|---|---:|---:|---:|
| Total | 507 | 76.9% [73.1%, 80.4%] | 68.6% |
| DE1 | 48 | 81.2% [68.1%, 89.8%] | 70.8% |
| EN1 | 67 | 74.6% [63.1%, 83.5%] | 77.6% |
| EN2 | 112 | 75.0% [66.2%, 82.1%] | 73.2% |
| ES1 | 57 | 75.4% [62.9%, 84.8%] | 61.4% |
| FR1 | 42 | 85.7% [72.2%, 93.3%] | 54.8% |
| IT1 | 61 | 72.1% [59.8%, 81.8%] | 67.2% |
| NL1 | 52 | 75.0% [61.8%, 84.8%] | 61.5% |
| PT1 | 38 | 78.9% [63.7%, 88.9%] | 73.7% |
| TR1 | 30 | 83.3% [66.4%, 92.7%] | 70.0% |

## Target picks

Games that started at or after 2026-12-24T00:00:00+00:00, scored with the rules fixed before then. Earlier results are never added. Model probabilities and past records only. This is not betting advice and past hit rates do not guarantee future results.

Stop rule: at every 200 settled listed picks, a rule with at least 30 of them and a 95% upper bound below 75% is suspended until a new registration. No rule is suspended.

Registered later, for games from 2027-01-01T00:00:00+00:00: ES1 Double chance. Used only where no earlier rule is met, and counted apart with its own stop rule.

Stop rule: at every 200 settled listed picks, a rule with at least 30 of them and a 95% upper bound below 75% is suspended until a new registration. No rule is suspended.

Its rows show the start date. The total and the probability bands below leave its picks out.

"Always 12" is the hit rate of picking no draw on the same games as a double chance rule. It is descriptive only. Gap is mean probability minus hit rate in percentage points; it is descriptive only and no rule uses it.

| League | Market | Threshold | n | Hit rate (95% CI) | Mean probability | Gap | Always 12, same games | Rule's hit rate, last completed season |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Total | All | | 0 | — | — | — | | |
| ABA | Winner | 75% | 0 | — | — | — |  | 84.8% [77.0%, 90.3%] |
| UKR | Winner | 75% | 0 | — | — | — |  | 84.2% [69.6%, 92.6%] |
| TR_BSL | Winner | 75% | 0 | — | — | — |  | 84.8% [77.0%, 90.3%] |
| NBA | Winner | 75% | 0 | — | — | — |  | 82.7% [77.5%, 86.8%] |
| EN1 | Double chance | 75% | 0 | — | — | — | — | 78.2% [72.7%, 82.9%] |
| EN2 | Double chance | 75% | 0 | — | — | — | — | 78.5% [71.9%, 83.8%] |
| ES1 | 1X2 | 75% | 0 | — | — | — |  | 100.0% [67.6%, 100.0%] |
| ES1 | Over/under 2.5 goals | 75% | 0 | — | — | — |  | — |
| IT1 | 1X2 | 75% | 0 | — | — | — |  | — |
| IT1 | Double chance | 75% | 0 | — | — | — | — | 81.7% [75.5%, 86.6%] |
| DE1 | 1X2 | 75% | 0 | — | — | — |  | — |
| DE1 | Double chance | 75% | 0 | — | — | — | — | 76.7% [70.9%, 81.6%] |
| FR1 | 1X2 | 75% | 0 | — | — | — |  | — |
| FR1 | Double chance | 75% | 0 | — | — | — | — | 81.5% [75.8%, 86.1%] |
| NL1 | 1X2 | 75% | 0 | — | — | — |  | — |
| NL1 | Double chance | 75% | 0 | — | — | — | — | 76.6% [70.9%, 81.5%] |
| NL1 | Over/under 2.5 goals | 75% | 0 | — | — | — |  | — |
| PT1 | Double chance | 75% | 0 | — | — | — | — | 88.2% [82.6%, 92.2%] |
| TR1 | Double chance | 75% | 0 | — | — | — | — | 69.8% [56.5%, 80.5%] |
| BR1 | Double chance | 75% | 0 | — | — | — | — | 85.1% [79.1%, 89.7%] |
| E | Winner | 75% | 0 | — | — | — |  | 79.0% [68.9%, 86.5%] |
| ECW | Winner | 75% | 0 | — | — | — |  | 78.5% [68.2%, 86.1%] |
| FEC | Winner | 75% | 0 | — | — | — |  | 77.0% [67.1%, 84.6%] |
| ARG_LNB | Winner | 75% | 0 | — | — | — |  | 76.9% [61.7%, 87.4%] |
| JP_B1 | Winner | 75% | 0 | — | — | — |  | 80.3% [75.0%, 84.7%] |
| JP_B2 | Winner | 75% | 0 | — | — | — |  | 88.2% [81.2%, 92.9%] |
| ES1 | Double chance (from 01 Jan 2027) | 75% | 0 | — | — | — | — | 79.5% [73.2%, 84.6%] |

### Settled picks by model probability

These bands are descriptive only, fixed before the first settlement, and no rule uses them.

| Sport | Band | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---|---:|---:|---:|---:|---:|
| Basketball | 75%–80% | 0 | — | — | — | — |
| Basketball | 80%–90% | 0 | — | — | — | — |
| Basketball | 90%–100% | 0 | — | — | — | — |
| Football | 75%–80% | 0 | — | — | — | — |
| Football | 80%–90% | 0 | — | — | — | — |
| Football | 90%–100% | 0 | — | — | — | — |
