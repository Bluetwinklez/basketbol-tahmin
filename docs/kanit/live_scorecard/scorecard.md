# Live forecast scorecard

Data cutoff (UTC) **2026-12-31T14:56:43.504089+00:00**.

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

Ledger cutoff (UTC) **2026-12-31T14:55:33.409912+00:00**.
Class order is home, away.
Ledger availability: pending: 180, scored: 969.
Archived odds join for scored games: incomplete price: 19, matched: 122, no bulletin event: 213, no price: 559, start time differs: 3, unresolved team: 53.
Joined quote age before tipoff: median 3.2 h, maximum 58.6 h.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| ABA | 76 | 76 | 7 | 20 / 20 / 6 | incomplete price: 4, no price: 65 |
| ARG_LNB | 92 | 91 | 13 | 22 / 22 / 11 | incomplete price: 2, no bulletin event: 1, no price: 76 |
| E | 132 | 132 | 20 | 30 / 30 / 19 | incomplete price: 1, no price: 111 |
| ECW | 98 | 95 | 0 | 0 / 0 / 0 | no bulletin event: 3, no price: 94, start time differs: 1 |
| FEC | 169 | 61 | 5 | 24 / 12 / 5 | incomplete price: 5, no bulletin event: 108, no price: 49, start time differs: 2 |
| JP_B1 | 33 | 33 | 0 | 33 / 33 / 0 | unresolved team: 33 |
| JP_B2 | 22 | 22 | 2 | 22 / 22 / 2 | unresolved team: 20 |
| KBL | 88 | 83 | 16 | 25 / 25 / 16 | no bulletin event: 5, no price: 67 |
| NBA | 155 | 142 | 53 | 101 / 88 / 53 | incomplete price: 6, no bulletin event: 13, no price: 83 |
| TR_BSL | 67 | 15 | 6 | 16 / 7 / 6 | incomplete price: 1, no bulletin event: 52, no price: 8 |
| UKR | 37 | 6 | 0 | 6 / 0 / 0 | no bulletin event: 31, no price: 6 |
- JP_B1 unresolved bulletin names: Aisin Seahorses Mikawa, Akita Northern Happinets, Altiri Chiba, Alvark Tokyo, Brave Thunders Kawasaki, Chiba Jets, Diamond Dolphins, Gunma Crane, Hiroshima Dr, Ibaraki Rob, Kyoto Hannarizu, Levanga Hokkaido, Nishinomiya, R.G.K.Okinaw, Saga Ballooners, San-En Neophoenix, Sendai 89ers, Sh. Susanoo, Shinsh Brave, Toyama Grous, Utsunomiya Brex, Yokohama B Corsairs.
- JP_B2 unresolved bulletin names: Aomori Watts, Bambitious, Ehime O.V., Fukushima, Gifu Swoops, Iwate Big Bulls, Kagawa F.A., Kagoshima Rebnise, Kanazawa Sa, Koshigaya Alphas, Kumamoto Vor, N. Albirex, Saitama Broncos, Tachikawa Dice, Tokushima Gambarous, Tokyo Excellence, Tryhoop Okayama, Veltex Shizuoka.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 969 | 67.1% [64.1%, 70.0%] | 0.5954 [0.5712, 0.6213] | 0.2058 [0.1952, 0.2168] |
| Total | Always home | 969 | 56.7% [53.5%, 59.7%] | 14.9704 [13.8654, 16.0397] | 0.4334 [0.4014, 0.4644] |
| Total | Expanding league rate | 969 | 54.0% [50.8%, 57.1%] | 0.6955 [0.6852, 0.7056] | 0.2509 [0.2461, 0.2557] |
| Total | Market | 122 | 64.8% [55.9%, 72.7%] | 0.6205 [0.5675, 0.6727] | 0.2155 [0.1908, 0.2401] |
| Total | Model on market games | 122 | 59.0% [50.1%, 67.3%] | 0.6686 [0.6161, 0.7299] | 0.2375 [0.2131, 0.2656] |
| Total | Fixed 10/90 model-market blend (set in advance) | 122 | 63.1% [54.3%, 71.2%] | 0.6227 [0.5706, 0.6741] | 0.2165 [0.1919, 0.2406] |
| ABA | Model | 76 | 65.8% [54.6%, 75.5%] | 0.5653 [0.4771, 0.6629] | 0.1969 [0.1580, 0.2400] |
| ABA | Always home | 76 | 59.2% [48.0%, 69.6%] | 14.0882 [10.4525, 18.1783] | 0.4079 [0.3026, 0.5263] |
| ABA | Expanding league rate | 76 | 59.2% [48.0%, 69.6%] | 0.6837 [0.6389, 0.7306] | 0.2452 [0.2232, 0.2682] |
| ABA | Market | 7 | 71.4% [35.9%, 91.8%] | 0.6642 [0.4585, 0.9296] | 0.2344 [0.1378, 0.3589] |
| ABA | Model on market games | 7 | 57.1% [25.0%, 84.2%] | 0.7749 [0.4724, 1.1088] | 0.2843 [0.1480, 0.4352] |
| ABA | Fixed 10/90 model-market blend (set in advance) | 7 | 57.1% [25.0%, 84.2%] | 0.6735 [0.4592, 0.9417] | 0.2387 [0.1379, 0.3631] |
| ARG_LNB | Model | 92 | 65.2% [55.1%, 74.2%] | 0.6230 [0.5607, 0.6876] | 0.2177 [0.1888, 0.2474] |
| ARG_LNB | Always home | 92 | 56.5% [46.3%, 66.2%] | 15.0169 [11.6381, 18.3957] | 0.4348 [0.3370, 0.5326] |
| ARG_LNB | Expanding league rate | 92 | 57.6% [47.4%, 67.2%] | 0.6925 [0.6635, 0.7230] | 0.2496 [0.2353, 0.2647] |
| ARG_LNB | Market | 13 | 61.5% [35.5%, 82.3%] | 0.6229 [0.4623, 0.8069] | 0.2159 [0.1409, 0.3007] |
| ARG_LNB | Model on market games | 13 | 76.9% [49.7%, 91.8%] | 0.6382 [0.4741, 0.8312] | 0.2229 [0.1470, 0.3117] |
| ARG_LNB | Fixed 10/90 model-market blend (set in advance) | 13 | 61.5% [35.5%, 82.3%] | 0.6240 [0.4640, 0.8084] | 0.2164 [0.1422, 0.3018] |
| E | Model | 132 | 60.6% [52.1%, 68.5%] | 0.6432 [0.5735, 0.7133] | 0.2274 [0.1963, 0.2586] |
| E | Always home | 132 | 53.8% [45.3%, 62.1%] | 15.9611 [13.0829, 18.8393] | 0.4621 [0.3788, 0.5455] |
| E | Expanding league rate | 132 | 53.8% [45.3%, 62.1%] | 0.6954 [0.6802, 0.7101] | 0.2511 [0.2435, 0.2584] |
| E | Market | 20 | 60.0% [38.7%, 78.1%] | 0.6400 [0.5308, 0.7588] | 0.2249 [0.1728, 0.2810] |
| E | Model on market games | 20 | 65.0% [43.3%, 81.9%] | 0.6589 [0.5164, 0.8204] | 0.2334 [0.1681, 0.3078] |
| E | Fixed 10/90 model-market blend (set in advance) | 20 | 60.0% [38.7%, 78.1%] | 0.6406 [0.5292, 0.7604] | 0.2252 [0.1723, 0.2824] |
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
| JP_B1 | Model | 33 | 78.8% [62.2%, 89.3%] | 0.4733 [0.3603, 0.6058] | 0.1545 [0.1046, 0.2130] |
| JP_B1 | Always home | 33 | 54.5% [38.0%, 70.2%] | 15.6994 [9.4197, 20.9326] | 0.4545 [0.2727, 0.6061] |
| JP_B1 | Expanding league rate | 33 | 54.5% [38.0%, 70.2%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| JP_B1 | Market (no market data) | 0 | — | — | — |
| JP_B2 | Model | 22 | 68.2% [47.3%, 83.6%] | 0.6565 [0.5001, 0.8173] | 0.2308 [0.1596, 0.3034] |
| JP_B2 | Always home | 22 | 40.9% [23.3%, 61.3%] | 20.4093 [12.5596, 28.2590] | 0.5909 [0.3636, 0.8182] |
| JP_B2 | Expanding league rate | 22 | 40.9% [23.3%, 61.3%] | 0.6931 [0.6931, 0.6931] | 0.2500 [0.2500, 0.2500] |
| JP_B2 | Market | 2 | 100.0% [34.2%, 100.0%] | 0.2569 [0.2566, 0.2572] | 0.0513 [0.0512, 0.0514] |
| JP_B2 | Model on market games | 2 | 100.0% [34.2%, 100.0%] | 0.2808 [0.2718, 0.2897] | 0.0600 [0.0566, 0.0633] |
| JP_B2 | Fixed 10/90 model-market blend (set in advance) | 2 | 100.0% [34.2%, 100.0%] | 0.2592 [0.2581, 0.2603] | 0.0521 [0.0517, 0.0525] |
| KBL | Model | 88 | 55.7% [45.3%, 65.6%] | 0.6902 [0.6360, 0.7426] | 0.2482 [0.2224, 0.2732] |
| KBL | Always home | 88 | 54.5% [44.2%, 64.5%] | 15.6994 [12.1671, 19.2416] | 0.4545 [0.3523, 0.5571] |
| KBL | Expanding league rate | 88 | 55.7% [45.3%, 65.6%] | 0.6944 [0.6665, 0.7232] | 0.2506 [0.2368, 0.2648] |
| KBL | Market | 16 | 56.2% [33.2%, 76.9%] | 0.6837 [0.5807, 0.7943] | 0.2454 [0.1957, 0.2986] |
| KBL | Model on market games | 16 | 62.5% [38.6%, 81.5%] | 0.6812 [0.5469, 0.8168] | 0.2440 [0.1801, 0.3087] |
| KBL | Fixed 10/90 model-market blend (set in advance) | 16 | 56.2% [33.2%, 76.9%] | 0.6812 [0.5800, 0.7903] | 0.2442 [0.1955, 0.2969] |
| NBA | Model | 155 | 59.4% [51.5%, 66.8%] | 0.6589 [0.6154, 0.7057] | 0.2332 [0.2131, 0.2550] |
| NBA | Always home | 155 | 51.6% [43.8%, 59.3%] | 16.7123 [13.8155, 19.3863] | 0.4839 [0.4000, 0.5613] |
| NBA | Expanding league rate | 155 | 48.4% [40.7%, 56.2%] | 0.6944 [0.6878, 0.7010] | 0.2506 [0.2473, 0.2539] |
| NBA | Market | 53 | 69.8% [56.5%, 80.5%] | 0.5962 [0.5182, 0.6805] | 0.2038 [0.1675, 0.2436] |
| NBA | Model on market games | 53 | 54.7% [41.5%, 67.3%] | 0.6683 [0.5895, 0.7505] | 0.2377 [0.2009, 0.2757] |
| NBA | Fixed 10/90 model-market blend (set in advance) | 53 | 67.9% [54.5%, 78.9%] | 0.5994 [0.5258, 0.6808] | 0.2052 [0.1709, 0.2429] |
| PBA_GOV | Model | 0 | — | — | — |
| PBA_GOV | Always home | 0 | — | — | — |
| PBA_GOV | Expanding league rate | 0 | — | — | — |
| PBA_GOV | Market (no market data) | 0 | — | — | — |
| TR_BSL | Model | 67 | 73.1% [61.5%, 82.3%] | 0.5612 [0.5008, 0.6288] | 0.1882 [0.1606, 0.2195] |
| TR_BSL | Always home | 67 | 64.2% [52.2%, 74.6%] | 12.3721 [8.7636, 16.4961] | 0.3582 [0.2537, 0.4776] |
| TR_BSL | Expanding league rate | 67 | 64.2% [52.2%, 74.6%] | 0.6920 [0.6558, 0.7326] | 0.2493 [0.2323, 0.2681] |
| TR_BSL | Market | 6 | 66.7% [30.0%, 90.3%] | 0.5457 [0.4042, 0.6828] | 0.1807 [0.1163, 0.2450] |
| TR_BSL | Model on market games | 6 | 50.0% [18.8%, 81.2%] | 0.5539 [0.3941, 0.6918] | 0.1850 [0.1121, 0.2494] |
| TR_BSL | Fixed 10/90 model-market blend (set in advance) | 6 | 66.7% [30.0%, 90.3%] | 0.5460 [0.4063, 0.6831] | 0.1808 [0.1164, 0.2451] |
| UKR | Model | 37 | 67.6% [51.5%, 80.4%] | 0.5193 [0.4236, 0.6158] | 0.1730 [0.1296, 0.2168] |
| UKR | Always home | 37 | 73.0% [57.0%, 84.6%] | 9.3348 [4.6674, 14.0022] | 0.2703 [0.1351, 0.4054] |
| UKR | Expanding league rate | 37 | 67.6% [51.5%, 80.4%] | 0.6231 [0.5609, 0.6846] | 0.2160 [0.1858, 0.2459] |
| UKR | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 50%–60% | 329 | 55.0% | 55.9% |
| Total | 60%–70% | 283 | 64.7% | 61.8% |
| Total | 70%–80% | 208 | 74.9% | 75.5% |
| Total | 80%–90% | 107 | 84.8% | 87.9% |
| Total | 90%–100% | 42 | 94.3% | 95.2% |
| ABA | 50%–60% | 13 | 55.1% | 53.8% |
| ABA | 60%–70% | 23 | 64.4% | 43.5% |
| ABA | 70%–80% | 18 | 75.4% | 61.1% |
| ABA | 80%–90% | 18 | 86.5% | 100.0% |
| ABA | 90%–100% | 4 | 93.3% | 100.0% |
| ARG_LNB | 50%–60% | 29 | 54.7% | 58.6% |
| ARG_LNB | 60%–70% | 34 | 64.5% | 55.9% |
| ARG_LNB | 70%–80% | 25 | 75.4% | 80.0% |
| ARG_LNB | 80%–90% | 4 | 84.0% | 100.0% |
| ARG_LNB | 90%–100% | 0 | — | — |
| E | 50%–60% | 37 | 55.2% | 51.4% |
| E | 60%–70% | 38 | 65.3% | 47.4% |
| E | 70%–80% | 37 | 74.9% | 70.3% |
| E | 80%–90% | 17 | 83.7% | 82.4% |
| E | 90%–100% | 3 | 93.5% | 100.0% |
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
| JP_B1 | 50%–60% | 9 | 53.6% | 66.7% |
| JP_B1 | 60%–70% | 2 | 65.8% | 50.0% |
| JP_B1 | 70%–80% | 15 | 74.4% | 80.0% |
| JP_B1 | 80%–90% | 5 | 88.0% | 100.0% |
| JP_B1 | 90%–100% | 2 | 92.1% | 100.0% |
| JP_B2 | 50%–60% | 8 | 54.2% | 75.0% |
| JP_B2 | 60%–70% | 6 | 66.8% | 50.0% |
| JP_B2 | 70%–80% | 6 | 75.1% | 83.3% |
| JP_B2 | 80%–90% | 2 | 81.0% | 50.0% |
| JP_B2 | 90%–100% | 0 | — | — |
| KBL | 50%–60% | 50 | 55.4% | 52.0% |
| KBL | 60%–70% | 25 | 64.0% | 64.0% |
| KBL | 70%–80% | 12 | 72.5% | 50.0% |
| KBL | 80%–90% | 1 | 80.8% | 100.0% |
| KBL | 90%–100% | 0 | — | — |
| NBA | 50%–60% | 74 | 54.9% | 48.6% |
| NBA | 60%–70% | 58 | 64.6% | 67.2% |
| NBA | 70%–80% | 20 | 74.4% | 75.0% |
| NBA | 80%–90% | 3 | 82.2% | 66.7% |
| NBA | 90%–100% | 0 | — | — |
| PBA_GOV | 50%–60% | 0 | — | — |
| PBA_GOV | 60%–70% | 0 | — | — |
| PBA_GOV | 70%–80% | 0 | — | — |
| PBA_GOV | 80%–90% | 0 | — | — |
| PBA_GOV | 90%–100% | 0 | — | — |
| TR_BSL | 50%–60% | 30 | 54.5% | 63.3% |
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
| Total | Margin MAE | 969 | 10.6046 |
| Total | Total MAE | 969 | 13.8856 |
| Total | 80% margin interval coverage | 969 | 82.0% |
| Total | 80% total interval coverage | 969 | 79.5% |
| Total | 80% margin interval mean width | 969 | 35.5065 |
| Total | 80% total interval mean width | 969 | 43.6813 |
| ABA | Margin MAE | 76 | 8.6882 |
| ABA | Total MAE | 76 | 13.5496 |
| ABA | 80% margin interval coverage | 76 | 80.3% |
| ABA | 80% total interval coverage | 76 | 80.3% |
| ABA | 80% margin interval mean width | 76 | 29.0226 |
| ABA | 80% total interval mean width | 76 | 45.4334 |
| ARG_LNB | Margin MAE | 92 | 9.1761 |
| ARG_LNB | Total MAE | 92 | 15.7346 |
| ARG_LNB | 80% margin interval coverage | 92 | 85.9% |
| ARG_LNB | 80% total interval coverage | 92 | 68.5% |
| ARG_LNB | 80% margin interval mean width | 92 | 31.9782 |
| ARG_LNB | 80% total interval mean width | 92 | 39.7370 |
| E | Margin MAE | 132 | 10.1237 |
| E | Total MAE | 132 | 16.1949 |
| E | 80% margin interval coverage | 132 | 78.8% |
| E | 80% total interval coverage | 132 | 74.2% |
| E | 80% margin interval mean width | 132 | 29.7505 |
| E | 80% total interval mean width | 132 | 45.9507 |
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
| JP_B1 | Margin MAE | 33 | 9.2462 |
| JP_B1 | Total MAE | 33 | 11.4971 |
| JP_B1 | 80% margin interval coverage | 33 | 75.8% |
| JP_B1 | 80% total interval coverage | 33 | 87.9% |
| JP_B1 | 80% margin interval mean width | 33 | 33.6088 |
| JP_B1 | 80% total interval mean width | 33 | 42.4595 |
| JP_B2 | Margin MAE | 22 | 11.9045 |
| JP_B2 | Total MAE | 22 | 13.9779 |
| JP_B2 | 80% margin interval coverage | 22 | 81.8% |
| JP_B2 | 80% total interval coverage | 22 | 86.4% |
| JP_B2 | 80% margin interval mean width | 22 | 34.5438 |
| JP_B2 | 80% total interval mean width | 22 | 46.6000 |
| KBL | Margin MAE | 88 | 8.9191 |
| KBL | Total MAE | 88 | 13.5337 |
| KBL | 80% margin interval coverage | 88 | 81.8% |
| KBL | 80% total interval coverage | 88 | 81.8% |
| KBL | 80% margin interval mean width | 88 | 31.8656 |
| KBL | 80% total interval mean width | 88 | 43.9290 |
| NBA | Margin MAE | 155 | 11.8170 |
| NBA | Total MAE | 155 | 13.3054 |
| NBA | 80% margin interval coverage | 155 | 80.6% |
| NBA | 80% total interval coverage | 155 | 86.5% |
| NBA | 80% margin interval mean width | 155 | 37.3549 |
| NBA | 80% total interval mean width | 155 | 48.4967 |
| PBA_GOV | Margin MAE | 0 | — |
| PBA_GOV | Total MAE | 0 | — |
| PBA_GOV | 80% margin interval coverage | 0 | — |
| PBA_GOV | 80% total interval coverage | 0 | — |
| PBA_GOV | 80% margin interval mean width | 0 | — |
| PBA_GOV | 80% total interval mean width | 0 | — |
| TR_BSL | Margin MAE | 67 | 8.3773 |
| TR_BSL | Total MAE | 67 | 12.3355 |
| TR_BSL | 80% margin interval coverage | 67 | 79.1% |
| TR_BSL | 80% total interval coverage | 67 | 80.6% |
| TR_BSL | 80% margin interval mean width | 67 | 30.6927 |
| TR_BSL | 80% total interval mean width | 67 | 42.5913 |
| UKR | Margin MAE | 37 | 11.6831 |
| UKR | Total MAE | 37 | 12.9460 |
| UKR | 80% margin interval coverage | 37 | 81.1% |
| UKR | 80% total interval coverage | 37 | 81.1% |
| UKR | 80% margin interval mean width | 37 | 33.0847 |
| UKR | 80% total interval mean width | 37 | 41.0022 |

### Basketball winner and margin disagreement

| League | Compared | Disagreements | Probability pick correct | Margin pick correct |
|---|---:|---:|---:|---:|
| Total | 969 | 31 | 15 | 16 |
| ABA | 76 | 0 | 0 | 0 |
| ARG_LNB | 92 | 5 | 4 | 1 |
| E | 132 | 0 | 0 | 0 |
| ECW | 98 | 0 | 0 | 0 |
| FEC | 169 | 0 | 0 | 0 |
| JP_B1 | 33 | 0 | 0 | 0 |
| JP_B2 | 22 | 0 | 0 | 0 |
| KBL | 88 | 16 | 8 | 8 |
| NBA | 155 | 0 | 0 | 0 |
| PBA_GOV | 0 | 0 | 0 | 0 |
| TR_BSL | 67 | 8 | 3 | 5 |
| UKR | 37 | 2 | 0 | 2 |

### Selected forecasts

Favourite probability at least 65%, registered 2026-12-23T00:00:00+00:00. Excluded leagues: ABA, E, KBL.
- ABA excluded. Favourites were overstated or below the always-home baseline when the policy was registered.
- E excluded. Favourites were overstated or below the always-home baseline when the policy was registered.
- KBL excluded. Favourites were overstated or below the always-home baseline when the policy was registered.

#### Frozen at or after registration (the only prospective evidence)

Scored games 33. Removed by league exclusion 3.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 14 | 33 | 3 | 42.4% | 100.0% | 78.6% [52.4%, 92.4%] | 0.4958 [0.3239, 0.6915] | 0.1597 [0.0806, 0.2496] |
| ARG_LNB | 2 | 3 | 0 | 66.7% | 14.3% | 50.0% [9.5%, 90.5%] | 0.7292 [0.3364, 1.1220] | 0.2682 [0.0816, 0.4548] |
| E (excluded) | 0 | 5 | 2 | — | — | — | — | — |
| JP_B1 | 4 | 7 | 0 | 57.1% | 28.6% | 75.0% [30.1%, 95.4%] | 0.4937 [0.1819, 1.0117] | 0.1635 [0.0297, 0.3984] |
| KBL (excluded) | 0 | 3 | 1 | — | — | — | — | — |
| NBA | 8 | 15 | 0 | 53.3% | 57.1% | 87.5% [52.9%, 97.8%] | 0.4384 [0.3146, 0.6422] | 0.1308 [0.0741, 0.2263] |

#### Retrospective, thresholds chosen after these results were seen

Scored games 936. Removed by league exclusion 143.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 327 | 936 | 143 | 34.9% | 100.0% | 79.2% [74.5%, 83.3%] | 0.4875 [0.4358, 0.5420] | 0.1570 [0.1358, 0.1792] |
| ABA (excluded) | 0 | 76 | 48 | — | — | — | — | — |
| ARG_LNB | 40 | 89 | 0 | 44.9% | 12.2% | 70.0% [54.6%, 81.9%] | 0.5673 [0.4306, 0.7114] | 0.1932 [0.1308, 0.2592] |
| E (excluded) | 0 | 127 | 75 | — | — | — | — | — |
| ECW | 67 | 98 | 0 | 68.4% | 20.5% | 88.1% [78.2%, 93.8%] | 0.3467 [0.2386, 0.4816] | 0.1046 [0.0607, 0.1587] |
| FEC | 96 | 169 | 0 | 56.8% | 29.4% | 78.1% [68.9%, 85.2%] | 0.5324 [0.4235, 0.6593] | 0.1706 [0.1270, 0.2191] |
| JP_B1 | 20 | 26 | 0 | 76.9% | 6.1% | 85.0% [64.0%, 94.8%] | 0.3798 [0.2354, 0.5607] | 0.1144 [0.0487, 0.1934] |
| JP_B2 | 13 | 22 | 0 | 59.1% | 4.0% | 69.2% [42.4%, 87.3%] | 0.6237 [0.3823, 0.9009] | 0.2142 [0.1052, 0.3368] |
| KBL (excluded) | 0 | 85 | 20 | — | — | — | — | — |
| NBA | 42 | 140 | 0 | 30.0% | 12.8% | 66.7% [51.6%, 79.0%] | 0.6427 [0.5102, 0.7750] | 0.2242 [0.1643, 0.2842] |
| TR_BSL | 28 | 67 | 0 | 41.8% | 8.6% | 85.7% [68.5%, 94.3%] | 0.4331 [0.3175, 0.5688] | 0.1298 [0.0776, 0.1904] |
| UKR | 21 | 37 | 0 | 56.8% | 6.4% | 90.5% [71.1%, 97.3%] | 0.3591 [0.2560, 0.4858] | 0.1006 [0.0553, 0.1589] |

## Football

Ledger cutoff (UTC) **2026-12-31T14:56:43.504089+00:00**.
Class order is home, draw, away.
Excluded 154 publisher finals without a verified kickoff timestamp.
Kickoff exclusions by league (DE1 15, EN1 16, EN2 19, ES1 17, FR1 16, IT1 27, NL1 15, PT1 13, TR1 16).
Source errors in the football daily report: 8.
- Excluded FR1 `FR1_f23f9ab69c3d540ea9e3dbe6`: provider teams, source or kickoff disagree with frozen fixture.
- Excluded EN1 `EN1_e0b9b93d53ab08bc0a483f15`: provider teams, source or kickoff disagree with frozen fixture.
Ledger availability: final conflict: 2, no verified kickoff: 154, pending: 79, scored: 558.
Archived odds join for scored games: matched: 49, no capture before start: 508, unresolved team: 1.
Joined quote age before tipoff: median 4.5 h, maximum 7.4 h.

### Bulletin coverage of scored games

| League | Scored | In bulletin | Matched | Recent: scored / in bulletin / matched | Reasons not matched |
|---|---:|---:|---:|---:|---|
| DE1 | 48 | 0 | 0 | 9 / 0 / 0 | no capture before start: 48 |
| EN1 | 87 | 20 | 20 | 29 / 20 / 20 | no capture before start: 67 |
| EN2 | 136 | 24 | 24 | 36 / 24 / 24 | no capture before start: 112 |
| ES1 | 57 | 0 | 0 | 8 / 0 / 0 | no capture before start: 57 |
| FR1 | 42 | 0 | 0 | 0 / 0 / 0 | no capture before start: 42 |
| IT1 | 61 | 0 | 0 | 10 / 0 / 0 | no capture before start: 61 |
| NL1 | 52 | 0 | 0 | 7 / 0 / 0 | no capture before start: 52 |
| PT1 | 45 | 6 | 5 | 13 / 6 / 5 | no capture before start: 39, unresolved team: 1 |
| TR1 | 30 | 0 | 0 | 4 / 0 / 0 | no capture before start: 30 |
- PT1 unresolved bulletin names: N. Madeira.

| League | Forecast | n | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---|---:|---:|---:|---:|
| Total | Model | 558 | 50.7% [46.6%, 54.8%] | 1.0160 [0.9816, 1.0481] | 0.6083 [0.5839, 0.6310] |
| Total | Always home | 558 | 41.6% [37.6%, 45.7%] | 20.1786 [18.7549, 21.6022] | 1.1685 [1.0860, 1.2509] |
| Total | Expanding league rate | 558 | 38.9% [34.9%, 43.0%] | 1.1167 [1.0922, 1.1414] | 0.6770 [0.6614, 0.6926] |
| Total | Market | 49 | 46.9% [33.7%, 60.6%] | 1.0395 [0.9189, 1.1491] | 0.6282 [0.5417, 0.7074] |
| Total | Model on market games | 49 | 46.9% [33.7%, 60.6%] | 1.0584 [0.9581, 1.1500] | 0.6388 [0.5673, 0.7040] |
| Total | Fixed 10/90 model-market blend (set in advance) | 49 | 46.9% [33.7%, 60.6%] | 1.0398 [0.9226, 1.1470] | 0.6280 [0.5444, 0.7051] |
| BR1 | Model | 0 | — | — | — |
| BR1 | Always home | 0 | — | — | — |
| BR1 | Expanding league rate | 0 | — | — | — |
| BR1 | Market (no market data) | 0 | — | — | — |
| DE1 | Model | 48 | 58.3% [44.3%, 71.2%] | 0.9773 [0.8445, 1.1190] | 0.5818 [0.4881, 0.6827] |
| DE1 | Always home | 48 | 52.1% [38.3%, 65.5%] | 16.5498 [12.2325, 21.5867] | 0.9583 [0.7083, 1.2500] |
| DE1 | Expanding league rate | 48 | 52.1% [38.3%, 65.5%] | 1.0719 [0.9649, 1.1957] | 0.6440 [0.5754, 0.7175] |
| DE1 | Market (no market data) | 0 | — | — | — |
| EN1 | Model | 87 | 49.4% [39.2%, 59.7%] | 1.0336 [0.9653, 1.1069] | 0.6206 [0.5711, 0.6722] |
| EN1 | Always home | 87 | 39.1% [29.5%, 49.6%] | 21.0409 [17.4679, 24.2168] | 1.2184 [1.0115, 1.4023] |
| EN1 | Expanding league rate | 87 | 39.1% [29.5%, 49.6%] | 1.1201 [1.0700, 1.1692] | 0.6811 [0.6471, 0.7139] |
| EN1 | Market | 20 | 60.0% [38.7%, 78.1%] | 0.9661 [0.7971, 1.1537] | 0.5772 [0.4528, 0.7156] |
| EN1 | Model on market games | 20 | 55.0% [34.2%, 74.2%] | 1.0331 [0.9050, 1.1651] | 0.6216 [0.5302, 0.7164] |
| EN1 | Fixed 10/90 model-market blend (set in advance) | 20 | 60.0% [38.7%, 78.1%] | 0.9702 [0.8062, 1.1499] | 0.5794 [0.4590, 0.7137] |
| EN2 | Model | 136 | 45.6% [37.5%, 54.0%] | 1.0831 [1.0271, 1.1378] | 0.6565 [0.6162, 0.6961] |
| EN2 | Always home | 136 | 41.9% [34.0%, 50.3%] | 20.0630 [17.2694, 22.8565] | 1.1618 [1.0000, 1.3235] |
| EN2 | Expanding league rate | 136 | 41.9% [34.0%, 50.3%] | 1.1087 [1.0650, 1.1536] | 0.6710 [0.6426, 0.7001] |
| EN2 | Market | 24 | 29.2% [14.9%, 49.2%] | 1.1875 [1.0478, 1.3369] | 0.7328 [0.6337, 0.8346] |
| EN2 | Model on market games | 24 | 33.3% [18.0%, 53.3%] | 1.1543 [1.0262, 1.2828] | 0.7072 [0.6154, 0.7981] |
| EN2 | Fixed 10/90 model-market blend (set in advance) | 24 | 29.2% [14.9%, 49.2%] | 1.1834 [1.0485, 1.3296] | 0.7299 [0.6326, 0.8294] |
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
| PT1 | Model | 45 | 55.6% [41.2%, 69.1%] | 0.9222 [0.8096, 1.0332] | 0.5421 [0.4607, 0.6211] |
| PT1 | Always home | 45 | 44.4% [30.9%, 58.8%] | 19.1882 [13.8155, 24.5609] | 1.1111 [0.8000, 1.4222] |
| PT1 | Expanding league rate | 45 | 44.4% [30.9%, 58.8%] | 1.1250 [1.0163, 1.2451] | 0.6819 [0.6070, 0.7597] |
| PT1 | Market | 5 | 80.0% [37.6%, 96.4%] | 0.6225 [0.3605, 0.9541] | 0.3301 [0.1444, 0.5665] |
| PT1 | Model on market games | 5 | 80.0% [37.6%, 96.4%] | 0.6993 [0.4486, 1.0042] | 0.3796 [0.2062, 0.5935] |
| PT1 | Fixed 10/90 model-market blend (set in advance) | 5 | 80.0% [37.6%, 96.4%] | 0.6288 [0.3679, 0.9562] | 0.3337 [0.1523, 0.5667] |
| TR1 | Model | 30 | 60.0% [42.3%, 75.4%] | 0.9100 [0.7642, 1.0627] | 0.5336 [0.4281, 0.6447] |
| TR1 | Always home | 30 | 43.3% [27.4%, 60.8%] | 19.5720 [13.8155, 25.3284] | 1.1333 [0.8000, 1.4667] |
| TR1 | Expanding league rate | 30 | 40.0% [24.6%, 57.7%] | 1.2185 [1.0869, 1.3678] | 0.7257 [0.6566, 0.8009] |
| TR1 | Market (no market data) | 0 | — | — | — |

### Model calibration

| League | Favourite probability | n | Forecast mean | Observed frequency |
|---|---|---:|---:|---:|
| Total | 30%–40% | 81 | 38.4% | 40.7% |
| Total | 40%–50% | 248 | 44.7% | 45.6% |
| Total | 50%–60% | 144 | 54.3% | 54.2% |
| Total | 60%–70% | 58 | 63.7% | 69.0% |
| Total | 70%–80% | 23 | 73.8% | 69.6% |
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
| EN1 | 40%–50% | 49 | 45.0% | 46.9% |
| EN1 | 50%–60% | 22 | 54.7% | 63.6% |
| EN1 | 60%–70% | 6 | 62.8% | 50.0% |
| EN1 | 70%–80% | 0 | — | — |
| EN1 | 80%–90% | 0 | — | — |
| EN1 | 90%–100% | 0 | — | — |
| EN2 | 30%–40% | 27 | 38.1% | 51.9% |
| EN2 | 40%–50% | 63 | 44.8% | 41.3% |
| EN2 | 50%–60% | 36 | 54.1% | 47.2% |
| EN2 | 60%–70% | 9 | 62.2% | 55.6% |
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
| PT1 | 40%–50% | 20 | 44.4% | 35.0% |
| PT1 | 50%–60% | 9 | 52.6% | 55.6% |
| PT1 | 60%–70% | 5 | 63.7% | 100.0% |
| PT1 | 70%–80% | 5 | 74.9% | 100.0% |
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
| Total | home | 373 | 66.8% | 232 | 41.6% | 43.8% |
| Total | draw | 0 | 0.0% | 148 | 26.5% | 23.6% |
| Total | away | 185 | 33.2% | 178 | 31.9% | 32.6% |
| BR1 | home | 0 | — | 0 | — | — |
| BR1 | draw | 0 | — | 0 | — | — |
| BR1 | away | 0 | — | 0 | — | — |
| DE1 | home | 38 | 79.2% | 25 | 52.1% | 48.7% |
| DE1 | draw | 0 | 0.0% | 9 | 18.8% | 21.1% |
| DE1 | away | 10 | 20.8% | 14 | 29.2% | 30.2% |
| EN1 | home | 57 | 65.5% | 34 | 39.1% | 42.8% |
| EN1 | draw | 0 | 0.0% | 28 | 32.2% | 24.6% |
| EN1 | away | 30 | 34.5% | 25 | 28.7% | 32.6% |
| EN2 | home | 95 | 69.9% | 57 | 41.9% | 43.8% |
| EN2 | draw | 0 | 0.0% | 41 | 30.1% | 24.6% |
| EN2 | away | 41 | 30.1% | 38 | 27.9% | 31.5% |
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
| PT1 | home | 30 | 66.7% | 20 | 44.4% | 42.8% |
| PT1 | draw | 0 | 0.0% | 14 | 31.1% | 24.3% |
| PT1 | away | 15 | 33.3% | 11 | 24.4% | 32.8% |
| TR1 | home | 20 | 66.7% | 13 | 43.3% | 43.6% |
| TR1 | draw | 0 | 0.0% | 8 | 26.7% | 22.9% |
| TR1 | away | 10 | 33.3% | 9 | 30.0% | 33.5% |

### Football confusion matrix

| League | Actual | Pick home | Pick draw | Pick away |
|---|---|---:|---:|---:|
| Total | home | 189 | 0 | 43 |
| Total | draw | 100 | 0 | 48 |
| Total | away | 84 | 0 | 94 |
| BR1 | home | 0 | 0 | 0 |
| BR1 | draw | 0 | 0 | 0 |
| BR1 | away | 0 | 0 | 0 |
| DE1 | home | 22 | 0 | 3 |
| DE1 | draw | 8 | 0 | 1 |
| DE1 | away | 8 | 0 | 6 |
| EN1 | home | 29 | 0 | 5 |
| EN1 | draw | 17 | 0 | 11 |
| EN1 | away | 11 | 0 | 14 |
| EN2 | home | 45 | 0 | 12 |
| EN2 | draw | 29 | 0 | 12 |
| EN2 | away | 21 | 0 | 17 |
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
| PT1 | home | 17 | 0 | 3 |
| PT1 | draw | 10 | 0 | 4 |
| PT1 | away | 3 | 0 | 8 |
| TR1 | home | 12 | 0 | 1 |
| TR1 | draw | 5 | 0 | 3 |
| TR1 | away | 3 | 0 | 6 |

### Draw probability calibration

| League | Draw probability | n | Forecast mean | Draw frequency |
|---|---|---:|---:|---:|
| Total | 0%–10% | 2 | 9.4% | 50.0% |
| Total | 10%–20% | 65 | 17.3% | 18.5% |
| Total | 20%–30% | 487 | 24.4% | 27.5% |
| Total | 30%–40% | 4 | 30.9% | 25.0% |
| DE1 | 0%–10% | 1 | 9.5% | 100.0% |
| DE1 | 10%–20% | 13 | 17.0% | 15.4% |
| DE1 | 20%–30% | 33 | 22.7% | 18.2% |
| DE1 | 30%–40% | 1 | 30.7% | 0.0% |
| EN1 | 10%–20% | 3 | 19.2% | 33.3% |
| EN1 | 20%–30% | 84 | 24.8% | 32.1% |
| EN2 | 10%–20% | 4 | 18.7% | 50.0% |
| EN2 | 20%–30% | 132 | 24.8% | 29.5% |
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
| PT1 | 10%–20% | 8 | 16.8% | 0.0% |
| PT1 | 20%–30% | 37 | 25.9% | 37.8% |
| TR1 | 10%–20% | 7 | 17.8% | 28.6% |
| TR1 | 20%–30% | 23 | 24.5% | 26.1% |

### Selected forecasts

Favourite probability at least 60%, registered 2026-12-23T00:00:00+00:00. Excluded leagues: none.

#### Frozen at or after registration (the only prospective evidence)

Scored games 7. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 0 | 7 | 0 | — | — | — | — | — |
| EN1 | 0 | 7 | 0 | — | — | — | — | — |

#### Retrospective, thresholds chosen after these results were seen

Scored games 551. Removed by league exclusion 0.

| League | n | Scored | Removed by exclusion | Coverage | Share of selected | Accuracy (95% CI) | Log loss (95% CI) | Brier (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Total | 85 | 551 | 0 | 15.4% | 100.0% | 69.4% [59.0%, 78.2%] | 0.8152 [0.6748, 0.9546] | 0.4656 [0.3657, 0.5645] |
| DE1 | 14 | 48 | 0 | 29.2% | 16.5% | 64.3% [38.8%, 83.7%] | 0.8965 [0.5525, 1.2870] | 0.5235 [0.2807, 0.8053] |
| EN1 | 6 | 80 | 0 | 7.5% | 7.1% | 50.0% [18.8%, 81.2%] | 1.0071 [0.6051, 1.4139] | 0.6130 [0.3174, 0.9076] |
| EN2 | 10 | 136 | 0 | 7.4% | 11.8% | 50.0% [23.7%, 76.3%] | 1.0664 [0.7113, 1.4350] | 0.6573 [0.3912, 0.9296] |
| ES1 | 11 | 57 | 0 | 19.3% | 12.9% | 72.7% [43.4%, 90.3%] | 0.7424 [0.3844, 1.1847] | 0.4116 [0.1601, 0.7099] |
| FR1 | 5 | 42 | 0 | 11.9% | 5.9% | 60.0% [23.1%, 88.2%] | 1.0020 [0.4544, 1.5853] | 0.5840 [0.2019, 0.9829] |
| IT1 | 10 | 61 | 0 | 16.4% | 11.8% | 70.0% [39.7%, 89.2%] | 0.8374 [0.5071, 1.2850] | 0.4731 [0.2422, 0.7898] |
| NL1 | 10 | 52 | 0 | 19.2% | 11.8% | 70.0% [39.7%, 89.2%] | 0.8469 [0.3863, 1.3608] | 0.4804 [0.1586, 0.8337] |
| PT1 | 10 | 45 | 0 | 22.2% | 11.8% | 100.0% [72.2%, 100.0%] | 0.3704 [0.3141, 0.4232] | 0.1481 [0.1132, 0.1817] |
| TR1 | 9 | 30 | 0 | 30.0% | 10.6% | 77.8% [45.3%, 93.7%] | 0.7011 [0.3981, 1.0989] | 0.3921 [0.1650, 0.6945] |

### Football double chance

An easier target (two of three outcomes). Do not compare it with 1X2 accuracy.

| League | n | Double chance hit rate (95% CI) | Always home or draw |
|---|---:|---:|---:|
| Total | 558 | 76.7% [73.0%, 80.0%] | 68.1% |
| DE1 | 48 | 81.2% [68.1%, 89.8%] | 70.8% |
| EN1 | 87 | 73.6% [63.4%, 81.7%] | 71.3% |
| EN2 | 136 | 75.0% [67.1%, 81.5%] | 72.1% |
| ES1 | 57 | 75.4% [62.9%, 84.8%] | 61.4% |
| FR1 | 42 | 85.7% [72.2%, 93.3%] | 54.8% |
| IT1 | 61 | 72.1% [59.8%, 81.8%] | 67.2% |
| NL1 | 52 | 75.0% [61.8%, 84.8%] | 61.5% |
| PT1 | 45 | 80.0% [66.2%, 89.1%] | 75.6% |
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
| Total | All | | 60 | 86.7% [75.8%, 93.1%] | 79.9% | -6.8 pp | | |
| ABA | Winner | 75% | 5 | 80.0% [37.6%, 96.4%] | 84.1% | +4.1 pp |  | 84.8% [77.0%, 90.3%] |
| UKR | Winner | 75% | 0 | — | — | — |  | 84.2% [69.6%, 92.6%] |
| TR_BSL | Winner | 75% | 3 | 100.0% [43.9%, 100.0%] | 76.8% | -23.2 pp |  | 84.8% [77.0%, 90.3%] |
| NBA | Winner | 75% | 2 | 100.0% [34.2%, 100.0%] | 77.5% | -22.5 pp |  | 82.7% [77.5%, 86.8%] |
| EN1 | Double chance | 75% | 12 | 83.3% [55.2%, 95.3%] | 77.1% | -6.2 pp | 75.0% | 78.2% [72.7%, 82.9%] |
| EN2 | Double chance | 75% | 14 | 78.6% [52.4%, 92.4%] | 78.0% | -0.6 pp | 57.1% | 78.5% [71.9%, 83.8%] |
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
| PT1 | Double chance | 75% | 3 | 100.0% [43.9%, 100.0%] | 81.0% | -19.0 pp | 100.0% | 88.2% [82.6%, 92.2%] |
| TR1 | Double chance | 75% | 0 | — | — | — | — | 69.8% [56.5%, 80.5%] |
| BR1 | Double chance | 75% | 0 | — | — | — | — | 85.1% [79.1%, 89.7%] |
| E | Winner | 75% | 2 | 100.0% [34.2%, 100.0%] | 86.0% | -14.0 pp |  | 79.0% [68.9%, 86.5%] |
| ECW | Winner | 75% | 0 | — | — | — |  | 78.5% [68.2%, 86.1%] |
| FEC | Winner | 75% | 0 | — | — | — |  | 77.0% [67.1%, 84.6%] |
| ARG_LNB | Winner | 75% | 2 | 100.0% [34.2%, 100.0%] | 78.1% | -21.9 pp |  | 76.9% [61.7%, 87.4%] |
| JP_B1 | Winner | 75% | 12 | 100.0% [75.8%, 100.0%] | 83.9% | -16.1 pp |  | 80.3% [75.0%, 84.7%] |
| JP_B2 | Winner | 75% | 5 | 60.0% [23.1%, 88.2%] | 78.2% | +18.2 pp |  | 88.2% [81.2%, 92.9%] |
| ES1 | Double chance (from 01 Jan 2027) | 75% | 0 | — | — | — | — | 79.5% [73.2%, 84.6%] |
| E | Winner (from 08 Jan 2027) | 70% | 0 | — | — | — |  | 72.2% [59.1%, 82.4%] |
| IT1 | Double chance (from 08 Jan 2027) | 70% | 0 | — | — | — | — | 71.1% [63.8%, 77.4%] |
| NBA | Winner (from 08 Jan 2027) | 70% | 0 | — | — | — |  | 78.3% [71.3%, 83.9%] |

### Settled picks by model probability

These bands are descriptive only, fixed before the first settlement, and no rule uses them.

| Sport | Band | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---|---:|---:|---:|---:|---:|
| Basketball | 75%–80% | 16 | 14 | 87.5% [64.0%, 96.5%] | 77.1% | -10.4 pp |
| Basketball | 80%–90% | 12 | 11 | 91.7% [64.6%, 98.5%] | 85.3% | -6.4 pp |
| Basketball | 90%–100% | 3 | 3 | 100.0% [43.9%, 100.0%] | 91.9% | -8.1 pp |
| Football | 75%–80% | 24 | 20 | 83.3% [64.1%, 93.3%] | 77.0% | -6.4 pp |
| Football | 80%–90% | 5 | 4 | 80.0% [37.6%, 96.4%] | 82.7% | +2.7 pp |
| Football | 90%–100% | 0 | — | — | — | — |

### Double chance picks by type

First registration only. Descriptive only; no rule uses this split.

| Pick | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---:|---:|---:|---:|---:|
| 12 | 17 | 13 | 76.5% [52.7%, 90.4%] | 76.9% | +0.4 pp |
| 1X or X2 | 12 | 11 | 91.7% [64.6%, 98.5%] | 79.5% | -12.2 pp |

### Core list

The main list's picks with a model probability of at least 80%, for games from 2026-12-27T00:00:00+00:00. They are also in the main list and its count; this tier has its own count. ★ marks at least 85%.

Retrospective: 87.1% [85.2%, 88.8%] of 1363 such picks hit in the last completed season and 87.2% [86.6%, 87.8%] of 11541 in earlier seasons; for ★ 91.5% [89.1%, 93.4%] of 634 and 91.0% [90.3%, 91.8%] of 5575. The tier was chosen after these results were seen. Only games from its start on are clean evidence.

Withdrawal rule: at every 200 settled core picks, a 95% upper bound below 80% withdraws the tier until a new registration.

| Picks | n | Hits | Hit rate (95% CI) | Mean probability | Gap |
|---|---:|---:|---:|---:|---:|
| All core picks | 14 | 12 | 85.7% [60.1%, 96.0%] | 84.7% | -1.1 pp |
| ★ at least 85% | 6 | 6 | 100.0% [61.0%, 100.0%] | 89.3% | -10.7 pp |
| ABA | 2 | 2 | 100.0% [34.2%, 100.0%] | 81.6% | -18.4 pp |
| UKR | 0 | — | — | — | — |
| TR_BSL | 0 | — | — | — | — |
| NBA | 0 | — | — | — | — |
| EN1 | 1 | 1 | 100.0% [20.7%, 100.0%] | 80.7% | -19.3 pp |
| EN2 | 3 | 2 | 66.7% [20.8%, 93.9%] | 81.3% | +14.6 pp |
| ES1 | 0 | — | — | — | — |
| IT1 | 0 | — | — | — | — |
| DE1 | 0 | — | — | — | — |
| FR1 | 0 | — | — | — | — |
| NL1 | 0 | — | — | — | — |
| PT1 | 1 | 1 | 100.0% [20.7%, 100.0%] | 88.9% | -11.1 pp |
| TR1 | 0 | — | — | — | — |
| BR1 | 0 | — | — | — | — |
| E | 2 | 2 | 100.0% [34.2%, 100.0%] | 86.0% | -14.0 pp |
| ECW | 0 | — | — | — | — |
| FEC | 0 | — | — | — | — |
| ARG_LNB | 0 | — | — | — | — |
| JP_B1 | 4 | 4 | 100.0% [51.0%, 100.0%] | 88.8% | -11.2 pp |
| JP_B2 | 1 | 0 | 0.0% [0.0%, 79.3%] | 81.0% | +81.0 pp |
