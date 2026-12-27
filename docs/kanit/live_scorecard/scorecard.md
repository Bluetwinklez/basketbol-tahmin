# Live forecast scorecard

Data cutoff (UTC) **2026-12-27T11:39:00.358369+00:00**.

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

Ledger cutoff (UTC) **2026-12-27T11:37:59.366896+00:00**.
Class order is home, away.
Ledger availability: pending: 188, scored: 897.
Archived odds join for scored games: incomplete price: 12, matched: 64, no bulletin event: 213, no price: 559, start time differs: 3, unresolved team: 46.
Joined quote age before tipoff: median 2.8 h, maximum 58.6 h.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| ABA | 69 | 69 | 2 | 16 / 16 / 1 | incomplete price: 2, no price: 65 |
| ARG_LNB | 83 | 82 | 5 | 20 / 20 / 3 | incomplete price: 1, no bulletin event: 1, no price: 76 |
| E | 122 | 122 | 11 | 30 / 30 / 10 | no price: 111 |
| ECW | 98 | 95 | 0 | 0 / 0 / 0 | no bulletin event: 3, no price: 94, start time differs: 1 |
| FEC | 169 | 61 | 5 | 48 / 36 / 5 | incomplete price: 5, no bulletin event: 108, no price: 49, start time differs: 2 |
| JP_B1 | 26 | 26 | 0 | 26 / 26 / 0 | unresolved team: 26 |
| JP_B2 | 22 | 22 | 2 | 22 / 22 / 2 | unresolved team: 20 |
| KBL | 83 | 78 | 11 | 24 / 23 / 11 | no bulletin event: 5, no price: 67 |
| NBA | 124 | 111 | 25 | 102 / 89 / 25 | incomplete price: 3, no bulletin event: 13, no price: 83 |
| TR_BSL | 64 | 12 | 3 | 16 / 7 / 3 | incomplete price: 1, no bulletin event: 52, no price: 8 |
| UKR | 37 | 6 | 0 | 7 / 1 / 0 | no bulletin event: 31, no price: 6 |
- JP_B1 unresolved bulletin names: Aisin Seahorses Mikawa, Akita Northern Happinets, Altiri Chiba, Alvark Tokyo, Brave Thunders Kawasaki, Chiba Jets, Diamond Dolphins, Gunma Crane, Hiroshima Dr, Ibaraki Rob, Kyoto Hannarizu, Levanga Hokkaido, Nishinomiya, R.G.K.Okinaw, Saga Ballooners, San-En Neophoenix, Sendai 89ers, Sh. Susanoo, Shinsh Brave, Toyama Grous, Utsunomiya Brex, Yokohama B Corsairs.
- JP_B2 unresolved bulletin names: Aomori Watts, Bambitious, Ehime O.V., Fukushima, Gifu Swoops, Iwate Big Bulls, Kagawa F.A., Kagoshima Rebnise, Kanazawa Sa, Koshigaya Alphas, Kumamoto Vor, N. Albirex, Saitama Broncos, Tachikawa Dice, Tokushima Gambarous, Tokyo Excellence, Tryhoop Okayama, Veltex Shizuoka.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 897 | 66.6% [63.4%, 69.6%] | 0.5983 [0.5731, 0.6256] | 0.2072 [0.1966, 0.2188] |
| Total | Always home | 897 | 56.3% [53.0%, 59.5%] | 15.0939 [14.0542, 16.2490] | 0.4370 [0.4069, 0.4705] |
| Total | Expanding league rate | 897 | 54.1% [50.8%, 57.3%] | 0.6958 [0.6850, 0.7073] | 0.2510 [0.2458, 0.2564] |
| Total | Market | 64 | 59.4% [47.1%, 70.5%] | 0.6586 [0.5880, 0.7355] | 0.2333 [0.1997, 0.2696] |
| Total | Model on market games | 64 | 50.0% [38.1%, 61.9%] | 0.7398 [0.6541, 0.8252] | 0.2700 [0.2306, 0.3088] |
| Total | Fixed 10/90 model-market blend (set in advance) | 64 | 57.8% [45.6%, 69.1%] | 0.6632 [0.5934, 0.7376] | 0.2354 [0.2028, 0.2703] |
| ABA | Model | 69 | 65.2% [53.4%, 75.4%] | 0.5644 [0.4672, 0.6729] | 0.1969 [0.1541, 0.2439] |
| ABA | Always home | 69 | 59.4% [47.6%, 70.2%] | 14.0157 [10.0112, 18.0202] | 0.4058 [0.2899, 0.5217] |
| ABA | Expanding league rate | 69 | 59.4% [47.6%, 70.2%] | 0.6833 [0.6366, 0.7316] | 0.2450 [0.2222, 0.2687] |
| ABA | Market | 2 | 50.0% [9.5%, 90.5%] | 0.8610 [0.3937, 1.3283] | 0.3231 [0.1059, 0.5403] |
| ABA | Model on market games | 2 | 50.0% [9.5%, 90.5%] | 1.0196 [0.4325, 1.6067] | 0.3812 [0.1233, 0.6391] |
| ABA | Fixed 10/90 model-market blend (set in advance) | 2 | 50.0% [9.5%, 90.5%] | 0.8763 [0.3975, 1.3551] | 0.3291 [0.1076, 0.5507] |
| ARG_LNB | Model | 83 | 63.9% [53.1%, 73.4%] | 0.6280 [0.5551, 0.6999] | 0.2200 [0.1864, 0.2528] |
| ARG_LNB | Always home | 83 | 56.6% [45.9%, 66.8%] | 14.9807 [11.2355, 18.7258] | 0.4337 [0.3253, 0.5422] |
| ARG_LNB | Expanding league rate | 83 | 57.8% [47.1%, 67.9%] | 0.6928 [0.6600, 0.7268] | 0.2497 [0.2336, 0.2665] |
| ARG_LNB | Market | 5 | 60.0% [23.1%, 88.2%] | 0.6807 [0.3959, 1.0530] | 0.2412 [0.1093, 0.4103] |
| ARG_LNB | Model on market games | 5 | 80.0% [37.6%, 96.4%] | 0.6700 [0.4019, 1.0687] | 0.2347 [0.1119, 0.4157] |
| ARG_LNB | Fixed 10/90 model-market blend (set in advance) | 5 | 60.0% [23.1%, 88.2%] | 0.6791 [0.3984, 1.0586] | 0.2403 [0.1105, 0.4128] |
| E | Model | 122 | 59.8% [51.0%, 68.1%] | 0.6446 [0.5750, 0.7187] | 0.2278 [0.1972, 0.2607] |
| E | Always home | 122 | 54.9% [46.1%, 63.5%] | 15.5708 [12.4566, 18.4018] | 0.4508 [0.3607, 0.5328] |
| E | Expanding league rate | 122 | 54.9% [46.1%, 63.5%] | 0.6936 [0.6780, 0.7087] | 0.2502 [0.2424, 0.2577] |
| E | Market | 11 | 63.6% [35.4%, 84.8%] | 0.5863 [0.4608, 0.7278] | 0.1997 [0.1394, 0.2673] |
| E | Model on market games | 11 | 63.6% [35.4%, 84.8%] | 0.6368 [0.4397, 0.8676] | 0.2227 [0.1333, 0.3273] |
| E | Fixed 10/90 model-market blend (set in advance) | 11 | 63.6% [35.4%, 84.8%] | 0.5896 [0.4594, 0.7350] | 0.2015 [0.1392, 0.2717] |
| ECW | Model | 98 | 85.7% [77.4%, 91.3%] | 0.4333 [0.3494, 0.5212] | 0.1392 [0.1049, 0.1744] |
| ECW | Always home | 98 | 54.1% [44.2%, 63.6%] | 15.8596 [12.6877, 19.0316] | 0.4592 [0.3673, 0.5510] |
| ECW | Expanding league rate | 98 | 33.7% [25.1%, 43.5%] | 0.7506 [0.7200, 0.7799] | 0.2782 [0.2631, 0.2925] |
| ECW | Market (no market data) | 0 | — | — | — |
| FEC | Model | 169 | 71.0% [63.8%, 77.3%] | 0.5892 [0.5220, 0.6653] | 0.1986 [0.1718, 0.2282] |
| FEC | Always home | 169 | 60.9% [53.4%, 68.0%] | 13.4885 [11.0361, 15.9410] | 0.3905 [0.3195, 0.4615] |
| FEC | Expanding league rate | 169 | 60.4% [52.8%, 67.4%] | 0.6900 [0.6522, 0.7284] | 0.2470 [0.2296, 0.2647] |
| FEC | Market | 5 | 40.0% [11.8%, 76.9%] | 0.7664 [0.4316, 1.0910] | 0.2871 [0.1301, 0.4394] |
| FEC | Model on market games | 5 | 20.0% [3.6%, 62.4%] | 0.8935 [0.5814, 1.2593] | 0.3391 [0.1966, 0.4989] |
| FEC | Fixed 10/90 model-market blend (set in advance) | 5 | 40.0% [11.8%, 76.9%] | 0.7748 [0.4476, 1.0976] | 0.2908 [0.1364, 0.4438] |
| JP_B1 | Model | 26 | 76.9% [57.9%, 89.0%] | 0.4531 [0.3274, 0.5884] | 0.1462 [0.0898, 0.2071] |
| JP_B1 | Always home | 26 | 53.8% [35.5%, 71.2%] | 15.9410 [9.2989, 22.5830] | 0.4615 [0.2692, 0.6538] |
| JP_B1 | Expanding league rate | 26 | 53.8% [35.5%, 71.2%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| JP_B1 | Market (no market data) | 0 | — | — | — |
| JP_B2 | Model | 22 | 68.2% [47.3%, 83.6%] | 0.6565 [0.5001, 0.8173] | 0.2308 [0.1596, 0.3034] |
| JP_B2 | Always home | 22 | 40.9% [23.3%, 61.3%] | 20.4093 [12.5596, 28.2590] | 0.5909 [0.3636, 0.8182] |
| JP_B2 | Expanding league rate | 22 | 40.9% [23.3%, 61.3%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| JP_B2 | Market | 2 | 100.0% [34.2%, 100.0%] | 0.2569 [0.2566, 0.2572] | 0.0513 [0.0512, 0.0514] |
| JP_B2 | Model on market games | 2 | 100.0% [34.2%, 100.0%] | 0.2808 [0.2718, 0.2897] | 0.0600 [0.0566, 0.0633] |
| JP_B2 | Fixed 10/90 model-market blend (set in advance) | 2 | 100.0% [34.2%, 100.0%] | 0.2592 [0.2581, 0.2603] | 0.0521 [0.0517, 0.0525] |
| KBL | Model | 83 | 55.4% [44.7%, 65.6%] | 0.6950 [0.6405, 0.7529] | 0.2505 [0.2244, 0.2776] |
| KBL | Always home | 83 | 54.2% [43.6%, 64.5%] | 15.8129 [12.4839, 19.5581] | 0.4578 [0.3614, 0.5663] |
| KBL | Expanding league rate | 83 | 55.4% [44.7%, 65.6%] | 0.6952 [0.6654, 0.7245] | 0.2510 [0.2363, 0.2654] |
| KBL | Market | 11 | 45.5% [21.3%, 72.0%] | 0.7237 [0.5874, 0.8673] | 0.2647 [0.1988, 0.3345] |
| KBL | Model on market games | 11 | 63.6% [35.4%, 84.8%] | 0.7135 [0.5487, 0.8910] | 0.2591 [0.1810, 0.3421] |
| KBL | Fixed 10/90 model-market blend (set in advance) | 11 | 45.5% [21.3%, 72.0%] | 0.7197 [0.5878, 0.8601] | 0.2628 [0.1989, 0.3304] |
| NBA | Model | 124 | 54.8% [46.1%, 63.3%] | 0.6955 [0.6478, 0.7444] | 0.2503 [0.2280, 0.2730] |
| NBA | Always home | 124 | 46.8% [38.2%, 55.5%] | 18.3835 [15.3196, 21.4475] | 0.5323 [0.4435, 0.6210] |
| NBA | Expanding league rate | 124 | 47.6% [39.0%, 56.3%] | 0.6952 [0.6875, 0.7028] | 0.2510 [0.2472, 0.2548] |
| NBA | Market | 25 | 60.0% [40.7%, 76.6%] | 0.6832 [0.5756, 0.8014] | 0.2441 [0.1932, 0.2997] |
| NBA | Model on market games | 25 | 32.0% [17.2%, 51.6%] | 0.8299 [0.7246, 0.9449] | 0.3132 [0.2636, 0.3642] |
| NBA | Fixed 10/90 model-market blend (set in advance) | 25 | 56.0% [37.1%, 73.3%] | 0.6920 [0.5904, 0.8053] | 0.2481 [0.1993, 0.3015] |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 64 | 75.0% [63.2%, 84.0%] | 0.5564 [0.4934, 0.6267] | 0.1860 [0.1569, 0.2181] |
| TR_BSL | Always home | 64 | 64.1% [51.8%, 74.7%] | 12.4124 [8.6347, 16.1901] | 0.3594 [0.2500, 0.4688] |
| TR_BSL | Expanding league rate | 64 | 64.1% [51.8%, 74.7%] | 0.6943 [0.6644, 0.7276] | 0.2504 [0.2365, 0.2658] |
| TR_BSL | Market | 3 | 100.0% [43.9%, 100.0%] | 0.3962 [0.2455, 0.5196] | 0.1103 [0.0474, 0.1642] |
| TR_BSL | Model on market games | 3 | 66.7% [20.8%, 93.9%] | 0.4432 [0.2714, 0.7191] | 0.1341 [0.0565, 0.2630] |
| TR_BSL | Fixed 10/90 model-market blend (set in advance) | 3 | 100.0% [43.9%, 100.0%] | 0.3999 [0.2480, 0.5375] | 0.1121 [0.0482, 0.1729] |
| UKR | Model | 37 | 67.6% [51.5%, 80.4%] | 0.5193 [0.4236, 0.6158] | 0.1730 [0.1296, 0.2168] |
| UKR | Always home | 37 | 73.0% [57.0%, 84.6%] | 9.3348 [4.6674, 14.0022] | 0.2703 [0.1351, 0.4054] |
| UKR | Expanding league rate | 37 | 67.6% [51.5%, 80.4%] | 0.6231 [0.5609, 0.6846] | 0.2160 [0.1858, 0.2459] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 303 | 55.0% | 55.4% |
| Total | 60%–70% | 257 | 64.7% | 60.7% |
| Total | 70%–80% | 194 | 75.0% | 74.7% |
| Total | 80%–90% | 102 | 84.9% | 87.3% |
| Total | 90%–100% | 41 | 94.4% | 95.1% |
| ABA | 50%–60% | 12 | 55.4% | 50.0% |
| ABA | 60%–70% | 19 | 64.4% | 42.1% |
| ABA | 70%–80% | 18 | 75.4% | 61.1% |
| ABA | 80%–90% | 16 | 87.1% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 27 | 54.9% | 55.6% |
| ARG_LNB | 60%–70% | 30 | 64.6% | 56.7% |
| ARG_LNB | 70%–80% | 22 | 75.4% | 77.3% |
| ARG_LNB | 80%–90% | 4 | 84.0% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 33 | 54.9% | 48.5% |
| E | 60%–70% | 35 | 65.3% | 45.7% |
| E | 70%–80% | 36 | 75.0% | 72.2% |
| E | 80%–90% | 16 | 84.0% | 81.2% |
| E | 90%–100% | 2 | 94.5% | 100.0% |
| ECW | 50%–60% | 21 | 54.7% | 81.0% |
| ECW | 60%–70% | 18 | 64.9% | 83.3% |
| ECW | 70%–80% | 14 | 76.1% | 78.6% |
| ECW | 80%–90% | 24 | 85.0% | 83.3% |
| ECW | 90%–100% | 21 | 95.1% | 100.0% |
| FEC | 50%–60% | 47 | 55.0% | 59.6% |
| FEC | 60%–70% | 52 | 64.9% | 69.2% |
| FEC | 70%–80% | 34 | 75.1% | 73.5% |
| FEC | 80%–90% | 25 | 84.7% | 88.0% |
| FEC | 90%–100% | 11 | 94.4% | 81.8% |
| JP_B1 | 50%–60% | 6 | 53.5% | 50.0% |
| JP_B1 | 60%–70% | 2 | 65.8% | 50.0% |
| JP_B1 | 70%–80% | 12 | 74.5% | 83.3% |
| JP_B1 | 80%–90% | 4 | 88.4% | 100.0% |
| JP_B1 | 90%–100% | 2 | 92.1% | 100.0% |
| JP_B2 | 50%–60% | 8 | 54.2% | 75.0% |
| JP_B2 | 60%–70% | 6 | 66.8% | 50.0% |
| JP_B2 | 70%–80% | 6 | 75.1% | 83.3% |
| JP_B2 | 80%–90% | 2 | 81.0% | 50.0% |
| JP_B2 | 90%–100% | 0 | — | — |
| KBL | 50%–60% | 48 | 55.5% | 52.1% |
| KBL | 60%–70% | 23 | 64.2% | 65.2% |
| KBL | 70%–80% | 11 | 72.4% | 45.5% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 63 | 55.0% | 49.2% |
| NBA | 60%–70% | 45 | 64.4% | 60.0% |
| NBA | 70%–80% | 14 | 74.6% | 64.3% |
| NBA | 80%–90% | 2 | 81.2% | 50.0% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 27 | 54.7% | 66.7% |
| TR_BSL | 60%–70% | 15 | 64.1% | 66.7% |
| TR_BSL | 70%–80% | 19 | 75.1% | 94.7% |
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
| Total | Margin MAE | 897 | 10.6875 |
| Total | Total MAE | 897 | 13.8780 |
| Total | 80% margin interval coverage | 897 | 81.8% |
| Total | 80% total interval coverage | 897 | 79.2% |
| Total | 80% margin interval mean width | 897 | 35.6441 |
| Total | 80% total interval mean width | 897 | 43.5269 |
| ABA | Margin MAE | 69 | 8.6582 |
| ABA | Total MAE | 69 | 12.8692 |
| ABA | 80% margin interval coverage | 69 | 78.3% |
| ABA | 80% total interval coverage | 69 | 81.2% |
| ABA | 80% margin interval mean width | 69 | 29.0184 |
| ABA | 80% total interval mean width | 69 | 45.4332 |
| ARG_LNB | Margin MAE | 83 | 9.5662 |
| ARG_LNB | Total MAE | 83 | 15.3733 |
| ARG_LNB | 80% margin interval coverage | 83 | 84.3% |
| ARG_LNB | 80% total interval coverage | 83 | 69.9% |
| ARG_LNB | 80% margin interval mean width | 83 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 83 | 39.7370 |
| E | Margin MAE | 122 | 10.0306 |
| E | Total MAE | 122 | 16.4014 |
| E | 80% margin interval coverage | 122 | 79.5% |
| E | 80% total interval coverage | 122 | 73.8% |
| E | 80% margin interval mean width | 122 | 29.7505 |
| E | 80% total interval mean width | 122 | 45.9507 |
| ECW | Margin MAE | 98 | 13.1501 |
| ECW | Total MAE | 98 | 12.8026 |
| ECW | 80% margin interval coverage | 98 | 81.6% |
| ECW | 80% total interval coverage | 98 | 84.7% |
| ECW | 80% margin interval mean width | 98 | 45.1193 |
| ECW | 80% total interval mean width | 98 | 44.1885 |
| FEC | Margin MAE | 169 | 11.6523 |
| FEC | Total MAE | 169 | 13.8442 |
| FEC | 80% margin interval coverage | 169 | 87.6% |
| FEC | 80% total interval coverage | 169 | 75.1% |
| FEC | 80% margin interval mean width | 169 | 42.3996 |
| FEC | 80% total interval mean width | 169 | 39.3057 |
| JP_B1 | Margin MAE | 26 | 8.9077 |
| JP_B1 | Total MAE | 26 | 12.5090 |
| JP_B1 | 80% margin interval coverage | 26 | 80.8% |
| JP_B1 | 80% total interval coverage | 26 | 84.6% |
| JP_B1 | 80% margin interval mean width | 26 | 33.6088 |
| JP_B1 | 80% total interval mean width | 26 | 42.4595 |
| JP_B2 | Margin MAE | 22 | 11.9045 |
| JP_B2 | Total MAE | 22 | 13.9779 |
| JP_B2 | 80% margin interval coverage | 22 | 81.8% |
| JP_B2 | 80% total interval coverage | 22 | 86.4% |
| JP_B2 | 80% margin interval mean width | 22 | 34.5438 |
| JP_B2 | 80% total interval mean width | 22 | 46.6000 |
| KBL | Margin MAE | 83 | 8.6349 |
| KBL | Total MAE | 83 | 13.6471 |
| KBL | 80% margin interval coverage | 83 | 83.1% |
| KBL | 80% total interval coverage | 83 | 80.7% |
| KBL | 80% margin interval mean width | 83 | 31.8694 |
| KBL | 80% total interval mean width | 83 | 43.9252 |
| NBA | Margin MAE | 124 | 12.3177 |
| NBA | Total MAE | 124 | 13.2620 |
| NBA | 80% margin interval coverage | 124 | 78.2% |
| NBA | 80% total interval coverage | 124 | 85.5% |
| NBA | 80% margin interval mean width | 124 | 37.3549 |
| NBA | 80% total interval mean width | 124 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 64 | 8.4962 |
| TR_BSL | Total MAE | 64 | 12.5061 |
| TR_BSL | 80% margin interval coverage | 64 | 78.1% |
| TR_BSL | 80% total interval coverage | 64 | 81.2% |
| TR_BSL | 80% margin interval mean width | 64 | 30.6943 |
| TR_BSL | 80% total interval mean width | 64 | 42.5911 |
| UKR | Margin MAE | 37 | 11.6831 |
| UKR | Total MAE | 37 | 12.9460 |
| UKR | 80% margin interval coverage | 37 | 81.1% |
| UKR | 80% total interval coverage | 37 | 81.1% |
| UKR | 80% margin interval mean width | 37 | 33.0847 |
| UKR | 80% total interval mean width | 37 | 41.0022 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 897 | 29 | 15 | 14 |
| ABA | 69 | 0 | 0 | 0 |
| ARG_LNB | 83 | 5 | 4 | 1 |
| E | 122 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 169 | 0 | 0 | 0 |
| JP_B1 | 26 | 0 | 0 | 0 |
| JP_B2 | 22 | 0 | 0 | 0 |
| KBL | 83 | 15 | 8 | 7 |
| NBA | 124 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 64 | 7 | 3 | 4 |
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

Scored games 897. Removed by league exclusion 138.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 319 | 897 | 138 | 35.6% | 100.0% | 78.7% [73.9%, 82.8%] | 0.4922 [0.4401, 0.5500] | 0.1593 [0.1380, 0.1830] |
| ABA (excluded) | 0 | 69 | 45 | — | — | — | — | — |
| ARG_LNB | 38 | 83 | 0 | 45.8% | 11.9% | 68.4% [52.5%, 80.9%] | 0.5842 [0.4468, 0.7307] | 0.2009 [0.1383, 0.2685] |
| E (excluded) | 0 | 122 | 73 | — | — | — | — | — |
| ECW | 67 | 98 | 0 | 68.4% | 21.0% | 88.1% [78.2%, 93.8%] | 0.3467 [0.2386, 0.4816] | 0.1046 [0.0607, 0.1587] |
| FEC | 96 | 169 | 0 | 56.8% | 30.1% | 78.1% [68.9%, 85.2%] | 0.5324 [0.4235, 0.6593] | 0.1706 [0.1270, 0.2191] |
| JP_B1 | 20 | 26 | 0 | 76.9% | 6.3% | 85.0% [64.0%, 94.8%] | 0.3798 [0.2354, 0.5607] | 0.1144 [0.0487, 0.1934] |
| JP_B2 | 13 | 22 | 0 | 59.1% | 4.1% | 69.2% [42.4%, 87.3%] | 0.6237 [0.3823, 0.9009] | 0.2142 [0.1052, 0.3368] |
| KBL (excluded) | 0 | 83 | 20 | — | — | — | — | — |
| NBA | 36 | 124 | 0 | 29.0% | 11.3% | 61.1% [44.9%, 75.2%] | 0.6970 [0.5449, 0.8433] | 0.2490 [0.1797, 0.3163] |
| TR_BSL | 28 | 64 | 0 | 43.8% | 8.8% | 85.7% [68.5%, 94.3%] | 0.4331 [0.3175, 0.5688] | 0.1298 [0.0776, 0.1904] |
| UKR | 21 | 37 | 0 | 56.8% | 6.6% | 90.5% [71.1%, 97.3%] | 0.3591 [0.2560, 0.4858] | 0.1006 [0.0553, 0.1589] |

## Football

Ledger cutoff (UTC) **2026-12-27T11:39:00.358369+00:00**.
Class order is home, draw, away.
Excluded 154 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 17, FR1 16, IT1 27, NL1 15, PT1 13, TR1 16).
Source errors in the football daily report: 10.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, no verified kickoff: 154, pending: 70, scored: 529.
Archived odds join for scored games: matched: 21, no capture before start: 508.
Joined quote age before tipoff: median 3.3 h, maximum 5.8 h.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| DE1 | 48 | 0 | 0 | 12 / 0 / 0 | no capture before start: 48 |
| EN1 | 74 | 7 | 7 | 22 / 7 / 7 | no capture before start: 67 |
| EN2 | 124 | 12 | 12 | 25 / 12 / 12 | no capture before start: 112 |
| ES1 | 57 | 0 | 0 | 13 / 0 / 0 | no capture before start: 57 |
| FR1 | 42 | 0 | 0 | 3 / 0 / 0 | no capture before start: 42 |
| IT1 | 61 | 0 | 0 | 16 / 0 / 0 | no capture before start: 61 |
| NL1 | 52 | 0 | 0 | 12 / 0 / 0 | no capture before start: 52 |
| PT1 | 41 | 2 | 2 | 15 / 2 / 2 | no capture before start: 39 |
| TR1 | 30 | 0 | 0 | 9 / 0 / 0 | no capture before start: 30 |

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 529 | 50.7% [46.4%, 54.9%] | 1.0167 [0.9837, 1.0498] | 0.6089 [0.5855, 0.6325] |
| Total | Always home | 529 | 42.3% [38.2%, 46.6%] | 19.9137 [18.4773, 21.3501] | 1.1531 [1.0699, 1.2363] |
| Total | Expanding league rate | 529 | 39.5% [35.4%, 43.7%] | 1.1134 [1.0876, 1.1401] | 0.6748 [0.6588, 0.6911] |
| Total | Market | 21 | 38.1% [20.8%, 59.1%] | 1.1205 [0.9584, 1.2750] | 0.6904 [0.5724, 0.8033] |
| Total | Model on market games | 21 | 42.9% [24.5%, 63.5%] | 1.1018 [0.9671, 1.2360] | 0.6719 [0.5750, 0.7660] |
| Total | Fixed 10/90 model-market blend (set in advance) | 21 | 38.1% [20.8%, 59.1%] | 1.1167 [0.9606, 1.2670] | 0.6870 [0.5712, 0.7975] |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 48 | 58.3% [44.3%, 71.2%] | 0.9773 [0.8445, 1.1190] | 0.5818 [0.4881, 0.6827] |
| DE1 | Always home | 48 | 52.1% [38.3%, 65.5%] | 16.5498 [12.2325, 21.5867] | 0.9583 [0.7083, 1.2500] |
| DE1 | Expanding league rate | 48 | 52.1% [38.3%, 65.5%] | 1.0719 [0.9649, 1.1957] | 0.6440 [0.5754, 0.7175] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 74 | 48.6% [37.6%, 59.8%] | 1.0390 [0.9600, 1.1182] | 0.6242 [0.5677, 0.6814] |
| EN1 | Always home | 74 | 43.2% [32.6%, 54.6%] | 19.6031 [15.8692, 23.3370] | 1.1351 [0.9189, 1.3514] |
| EN1 | Expanding league rate | 74 | 43.2% [32.6%, 54.6%] | 1.0972 [1.0468, 1.1486] | 0.6663 [0.6315, 0.7012] |
| EN1 | Market | 7 | 57.1% [25.0%, 84.2%] | 1.0958 [0.8138, 1.3902] | 0.6691 [0.4655, 0.8860] |
| EN1 | Model on market games | 7 | 57.1% [25.0%, 84.2%] | 1.0897 [0.8991, 1.2916] | 0.6616 [0.5290, 0.8058] |
| EN1 | Fixed 10/90 model-market blend (set in advance) | 7 | 57.1% [25.0%, 84.2%] | 1.0916 [0.8219, 1.3764] | 0.6651 [0.4713, 0.8685] |
| EN2 | Model | 124 | 46.0% [37.4%, 54.7%] | 1.0817 [1.0258, 1.1392] | 0.6559 [0.6161, 0.6978] |
| EN2 | Always home | 124 | 42.7% [34.4%, 51.5%] | 19.7762 [16.9908, 22.8402] | 1.1452 [0.9839, 1.3226] |
| EN2 | Expanding league rate | 124 | 42.7% [34.4%, 51.5%] | 1.1067 [1.0591, 1.1527] | 0.6694 [0.6387, 0.6984] |
| EN2 | Market | 12 | 16.7% [4.7%, 44.8%] | 1.2678 [1.1461, 1.3806] | 0.7978 [0.7060, 0.8832] |
| EN2 | Model on market games | 12 | 25.0% [8.9%, 53.2%] | 1.2109 [1.0790, 1.3356] | 0.7509 [0.6587, 0.8395] |
| EN2 | Fixed 10/90 model-market blend (set in advance) | 12 | 16.7% [4.7%, 44.8%] | 1.2614 [1.1386, 1.3718] | 0.7928 [0.7006, 0.8771] |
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
| PT1 | Model | 41 | 53.7% [38.7%, 67.9%] | 0.9423 [0.8233, 1.0596] | 0.5569 [0.4710, 0.6412] |
| PT1 | Always home | 41 | 43.9% [29.9%, 59.0%] | 19.3754 [14.3210, 24.4299] | 1.1220 [0.8293, 1.4146] |
| PT1 | Expanding league rate | 41 | 43.9% [29.9%, 59.0%] | 1.1299 [1.0163, 1.2600] | 0.6851 [0.6080, 0.7675] |
| PT1 | Market | 2 | 100.0% [34.2%, 100.0%] | 0.3228 [0.2254, 0.4202] | 0.1199 [0.0622, 0.1776] |
| PT1 | Model on market games | 2 | 100.0% [34.2%, 100.0%] | 0.4892 [0.2868, 0.6915] | 0.2341 [0.0944, 0.3738] |
| PT1 | Fixed 10/90 model-market blend (set in advance) | 2 | 100.0% [34.2%, 100.0%] | 0.3367 [0.2309, 0.4425] | 0.1288 [0.0649, 0.1927] |
| TR1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9100 [0.7642, 1.0627] | 0.5336 [0.4281, 0.6447] |
| TR1 | Always home | 30 | 43.3% [27.4%, 60.8%] | 19.5720 [13.8155, 25.3284] | 1.1333 [0.8000, 1.4667] |
| TR1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.2185 [1.0869, 1.3678] | 0.7257 [0.6566, 0.8009] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 81 | 38.4% | 40.7% |
| Total | 40%–50% | 233 | 44.7% | 46.4% |
| Total | 50%–60% | 132 | 54.3% | 53.0% |
| Total | 60%–70% | 57 | 63.7% | 68.4% |
| Total | 70%–80% | 22 | 74.0% | 68.2% |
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
| EN1 | 30%–40% | 10 | 38.2% | 30.0% |
| EN1 | 40%–50% | 41 | 45.0% | 48.8% |
| EN1 | 50%–60% | 17 | 55.1% | 58.8% |
| EN1 | 60%–70% | 6 | 62.8% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 27 | 38.1% | 51.9% |
| EN2 | 40%–50% | 57 | 44.8% | 42.1% |
| EN2 | 50%–60% | 31 | 54.1% | 48.4% |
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
| PT1 | 40%–50% | 19 | 44.6% | 36.8% |
| PT1 | 50%–60% | 7 | 52.4% | 42.9% |
| PT1 | 60%–70% | 5 | 63.7% | 100.0% |
| PT1 | 70%–80% | 4 | 75.9% | 100.0% |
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
| Total | home | 356 | 67.3% | 224 | 42.3% | 44.0% |
| Total | draw | 0 | 0.0% | 140 | 26.5% | 23.6% |
| Total | away | 173 | 32.7% | 165 | 31.2% | 32.4% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 38 | 79.2% | 25 | 52.1% | 48.7% |
| DE1 | draw | 0 | 0.0% | 9 | 18.8% | 21.1% |
| DE1 | away | 10 | 20.8% | 14 | 29.2% | 30.2% |
| EN1 | home | 52 | 70.3% | 32 | 43.2% | 44.4% |
| EN1 | draw | 0 | 0.0% | 24 | 32.4% | 24.7% |
| EN1 | away | 22 | 29.7% | 18 | 24.3% | 30.9% |
| EN2 | home | 86 | 69.4% | 53 | 42.7% | 43.5% |
| EN2 | draw | 0 | 0.0% | 38 | 30.6% | 24.7% |
| EN2 | away | 38 | 30.6% | 33 | 26.6% | 31.8% |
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
| PT1 | home | 27 | 65.9% | 18 | 43.9% | 42.6% |
| PT1 | draw | 0 | 0.0% | 13 | 31.7% | 24.4% |
| PT1 | away | 14 | 34.1% | 10 | 24.4% | 33.0% |
| TR1 | home | 20 | 66.7% | 13 | 43.3% | 43.6% |
| TR1 | draw | 0 | 0.0% | 8 | 26.7% | 22.9% |
| TR1 | away | 10 | 33.3% | 9 | 30.0% | 33.5% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 181 | 0 | 43 |
| Total | draw | 97 | 0 | 43 |
| Total | away | 78 | 0 | 87 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 22 | 0 | 3 |
| DE1 | draw | 8 | 0 | 1 |
| DE1 | away | 8 | 0 | 6 |
| EN1 | home | 27 | 0 | 5 |
| EN1 | draw | 16 | 0 | 8 |
| EN1 | away | 9 | 0 | 9 |
| EN2 | home | 41 | 0 | 12 |
| EN2 | draw | 28 | 0 | 10 |
| EN2 | away | 17 | 0 | 16 |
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
| PT1 | home | 15 | 0 | 3 |
| PT1 | draw | 9 | 0 | 4 |
| PT1 | away | 3 | 0 | 7 |
| TR1 | home | 12 | 0 | 1 |
| TR1 | draw | 5 | 0 | 3 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 2 | 9.4% | 50.0% |
| Total | 10%–20% | 64 | 17.3% | 18.8% |
| Total | 20%–30% | 459 | 24.4% | 27.5% |
| Total | 30%–40% | 4 | 30.9% | 25.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 13 | 17.0% | 15.4% |
| DE1 | 20%–30% | 33 | 22.7% | 18.2% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 3 | 19.2% | 33.3% |
| EN1 | 20%–30% | 71 | 24.9% | 32.4% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 120 | 24.9% | 30.0% |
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
| PT1 | 10%–20% | 7 | 16.6% | 0.0% |
| PT1 | 20%–30% | 34 | 26.0% | 38.2% |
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

Scored games 529. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 83 | 529 | 0 | 15.7% | 100.0% | 68.7% [58.1%, 77.6%] | 0.8248 [0.6840, 0.9596] | 0.4725 [0.3723, 0.5688] |
| DE1 | 14 | 48 | 0 | 29.2% | 16.9% | 64.3% [38.8%, 83.7%] | 0.8965 [0.5525, 1.2870] | 0.5235 [0.2807, 0.8053] |
| EN1 | 6 | 74 | 0 | 8.1% | 7.2% | 50.0% [18.8%, 81.2%] | 1.0071 [0.6051, 1.4139] | 0.6130 [0.3174, 0.9076] |
| EN2 | 9 | 124 | 0 | 7.3% | 10.8% | 44.4% [18.9%, 73.3%] | 1.1308 [0.7433, 1.5187] | 0.7056 [0.4145, 0.9937] |
| ES1 | 11 | 57 | 0 | 19.3% | 13.3% | 72.7% [43.4%, 90.3%] | 0.7424 [0.3844, 1.1847] | 0.4116 [0.1601, 0.7099] |
| FR1 | 5 | 42 | 0 | 11.9% | 6.0% | 60.0% [23.1%, 88.2%] | 1.0020 [0.4544, 1.5853] | 0.5840 [0.2019, 0.9829] |
| IT1 | 10 | 61 | 0 | 16.4% | 12.0% | 70.0% [39.7%, 89.2%] | 0.8374 [0.5071, 1.2850] | 0.4731 [0.2422, 0.7898] |
| NL1 | 10 | 52 | 0 | 19.2% | 12.0% | 70.0% [39.7%, 89.2%] | 0.8469 [0.3863, 1.3608] | 0.4804 [0.1586, 0.8337] |
| PT1 | 9 | 41 | 0 | 22.0% | 10.8% | 100.0% [70.1%, 100.0%] | 0.3732 [0.3103, 0.4301] | 0.1500 [0.1109, 0.1858] |
| TR1 | 9 | 30 | 0 | 30.0% | 10.8% | 77.8% [45.3%, 93.7%] | 0.7011 [0.3981, 1.0989] | 0.3921 [0.1650, 0.6945] |

### Football double chance

An easier target (two of three outcomes). Do not compare it with 1X2 accuracy.

| League | n | Double chance hit rate (95% CI) | Always home or draw |
|---|---:|---:|---:|
| Total | 529 | 76.9% [73.2%, 80.3%] | 68.8% |
| DE1 | 48 | 81.2% [68.1%, 89.8%] | 70.8% |
| EN1 | 74 | 73.0% [61.9%, 81.8%] | 75.7% |
| EN2 | 124 | 75.8% [67.6%, 82.5%] | 73.4% |
| ES1 | 57 | 75.4% [62.9%, 84.8%] | 61.4% |
| FR1 | 42 | 85.7% [72.2%, 93.3%] | 54.8% |
| IT1 | 61 | 72.1% [59.8%, 81.8%] | 67.2% |
| NL1 | 52 | 75.0% [61.8%, 84.8%] | 61.5% |
| PT1 | 41 | 80.5% [66.0%, 89.8%] | 75.6% |
| TR1 | 30 | 83.3% [66.4%, 92.7%] | 70.0% |

## Target picks

Games that started at or after 2026-12-24T00:00:00+00:00, scored with the rules fixed before then. Earlier results are never added. Model probabilities and past records only. This is not betting advice and past hit rates do not guarantee future results.

Stop rule: at every 200 settled listed picks, a rule with at least 30 of them and a 95% upper bound below 75% is suspended until a new registration. No rule is suspended.

Registered later, for games from 2027-01-01T00:00:00+00:00: ES1 Double chance. Used only where no earlier rule is met, and counted apart with its own stop rule.

Stop rule: at every 200 settled listed picks, a rule with at least 30 of them and a 95% upper bound below 75% is suspended until a new registration. No rule is suspended.

Its rows show the start date. The total and the probability bands below leave its picks out.

Second list, for games from 2027-01-08T00:00:00+00:00: E Winner, IT1 Double chance, NBA Winner, with a model probability of at least 70% and below 75%. Used only where no earlier rule is met, and counted apart with its own stop rule.

Stop rule: at every 200 settled listed picks, a rule with at least 30 of them and a 95% upper bound below 70% is suspended until a new registration. No rule is suspended.

Its rows show the start date. The total and the probability bands below leave its picks out.

"Always 12" is the hit rate of picking no draw on the same games as a double chance rule. It is descriptive only. Gap is mean probability minus hit rate in percentage points; it is descriptive only and no rule uses it.

| League | Market | Threshold | n | Hit rate (95% CI) | Mean probability | Gap | Always 12, same games | Rule's hit rate, last completed season |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Total | All | | 29 | 82.8% [65.5%, 92.4%] | 80.8% | -1.9 pp | | |
| ABA | Winner | 75% | 3 | 66.7% [20.8%, 93.9%] | 85.8% | +19.2 pp |  | 84.8% [77.0%, 90.3%] |
| UKR | Winner | 75% | 0 | — | — | — |  | 84.2% [69.6%, 92.6%] |
| TR_BSL | Winner | 75% | 3 | 100.0% [43.9%, 100.0%] | 76.8% | -23.2 pp |  | 84.8% [77.0%, 90.3%] |
| NBA | Winner | 75% | 0 | — | — | — |  | 82.7% [77.5%, 86.8%] |
| EN1 | Double chance | 75% | 2 | 50.0% [9.5%, 90.5%] | 77.1% | +27.1 pp | 50.0% | 78.2% [72.7%, 82.9%] |
| EN2 | Double chance | 75% | 6 | 83.3% [43.6%, 97.0%] | 77.6% | -5.7 pp | 33.3% | 78.5% [71.9%, 83.8%] |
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
| JP_B1 | Winner | 75% | 10 | 100.0% [72.2%, 100.0%] | 84.5% | -15.5 pp |  | 80.3% [75.0%, 84.7%] |
| JP_B2 | Winner | 75% | 5 | 60.0% [23.1%, 88.2%] | 78.2% | +18.2 pp |  | 88.2% [81.2%, 92.9%] |
| ES1 | Double chance (from 01 Jan 2027) | 75% | 0 | — | — | — | — | 79.5% [73.2%, 84.6%] |
| E | Winner (from 08 Jan 2027) | 70% | 0 | — | — | — |  | 72.2% [59.1%, 82.4%] |
| IT1 | Double chance (from 08 Jan 2027) | 70% | 0 | — | — | — | — | 71.1% [63.8%, 77.4%] |
| NBA | Winner (from 08 Jan 2027) | 70% | 0 | — | — | — |  | 78.3% [71.3%, 83.9%] |

### Settled picks by model probability

These bands are descriptive only, fixed before the first settlement, and no rule uses them.

| Sport | Band | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---|---:|---:|---:|---:|---:|
| Basketball | 75%–80% | 11 | 9 | 81.8% [52.3%, 94.9%] | 77.0% | -4.9 pp |
| Basketball | 80%–90% | 8 | 7 | 87.5% [52.9%, 97.8%] | 86.6% | -0.9 pp |
| Basketball | 90%–100% | 2 | 2 | 100.0% [34.2%, 100.0%] | 92.1% | -7.9 pp |
| Football | 75%–80% | 8 | 6 | 75.0% [40.9%, 92.9%] | 77.5% | +2.5 pp |
| Football | 80%–90% | 0 | — | — | — | — |
| Football | 90%–100% | 0 | — | — | — | — |

### Double chance picks by type

First registration only. Descriptive only; no rule uses this split.

| Pick | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---:|---:|---:|---:|---:|
| 12 | 5 | 3 | 60.0% [23.1%, 88.2%] | 77.4% | +17.4 pp |
| 1X or X2 | 3 | 3 | 100.0% [43.9%, 100.0%] | 77.6% | -22.4 pp |

### Core list

The main list's picks with a model probability of at least 80%, for games from 2026-12-27T00:00:00+00:00. They are also in the main list and its count; this tier has its own count. ★ marks at least 85%.

Retrospective: 87.1% [85.2%, 88.8%] of 1363 such picks hit in the last completed season and 87.2% [86.6%, 87.8%] of 11541 in earlier seasons; for ★ 91.5% [89.1%, 93.4%] of 634 and 91.0% [90.3%, 91.8%] of 5575. The tier was chosen after these results were seen. Only games from its start on are clean evidence.

Withdrawal rule: at every 200 settled core picks, a 95% upper bound below 80% withdraws the tier until a new registration.

| Picks | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---:|---:|---:|---:|---:|
| All core picks | 4 | 3 | 75.0% [30.1%, 95.4%] | 87.5% | +12.5 pp |
| ★ at least 85% | 3 | 3 | 100.0% [43.9%, 100.0%] | 89.6% | -10.4 pp |
| ABA | 0 | — | — | — | — |
| UKR | 0 | — | — | — | — |
| TR_BSL | 0 | — | — | — | — |
| NBA | 0 | — | — | — | — |
| EN1 | 0 | — | — | — | — |
| EN2 | 0 | — | — | — | — |
| ES1 | 0 | — | — | — | — |
| IT1 | 0 | — | — | — | — |
| DE1 | 0 | — | — | — | — |
| FR1 | 0 | — | — | — | — |
| NL1 | 0 | — | — | — | — |
| PT1 | 0 | — | — | — | — |
| TR1 | 0 | — | — | — | — |
| BR1 | 0 | — | — | — | — |
| E | 0 | — | — | — | — |
| ECW | 0 | — | — | — | — |
| FEC | 0 | — | — | — | — |
| ARG_LNB | 0 | — | — | — | — |
| JP_B1 | 3 | 3 | 100.0% [43.9%, 100.0%] | 89.6% | -10.4 pp |
| JP_B2 | 1 | 0 | 0.0% [0.0%, 79.3%] | 81.0% | +81.0 pp |
