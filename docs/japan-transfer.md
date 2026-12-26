# Japan model in the reorganised 2026-27 leagues

Fixed on 22 December 2026, before `scripts/evaluate_japan_transfer.py run` was run. When this was fixed, `asia_model.predict` refused JP_B1 and JP_B2 from 1 July 2026; this study asks whether the model still works there. The study itself changed no model and no guard.

## Seen before this protocol

This is not an untouched test. On 23 October 2026 the first Asian walk-forward also scored the 2026-27 games then stored (116 B.PREMIER, 108 B.ONE), before the guard existed. Its accuracy and losses are in [asian-data-and-models.md](asian-data-and-models.md) and [summary.csv](kanit/asia_models/summary.csv). Those numbers were read while preparing this protocol. That run had no pass rule and no pick list, and used an earlier version of the features. Those games are part of the sample below.

## Data

The committed archives, last games on 20 December 2026. The script refuses other files:

| League | SHA-256 | 2026-27 games | Clubs |
|---|---|---:|---:|
| JP_B1 (B.PREMIER) | `76e546551e2a7e39dabf2169db449a9ae23962ca746afdf77c0896dd8a59e04d` | 317 | 26 |
| JP_B2 (B.ONE) | `efa2bc28fcc57d5244f5a70fd629d63624e6a1cefca8b541844da248d8fea8e2` | 341 | 25 |

**Identity.** All 2026-27 rows under JP_B1 carry `competition_code` JP_PREMIER (source division 1, event 2), all under JP_B2 carry JP_ONE (division 2, event 7). No club is in both. The script checks this before scoring.

- B.PREMIER: Shinshu (`JP_bw`) and Kobe (`JP_ns`) replace FE Nagoya (`JP_fe`) and Koshigaya (`JP_ka`).
- B.ONE: FE Nagoya and Koshigaya come from B1. Eleven clubs were not in either division in 2025-26 (`JP_ez`, `JP_fa`, `JP_gb`, `JP_gs`, `JP_hb`, `JP_ks`, `JP_na`, `JP_sb`, `JP_td`, `JP_to`, `JP_tu`); seven of these have no game in either archive. Shinshu and Kobe left.
- Clubs keep their logo code. Ownership continuity behind a code is not verified.
- Each league has its own ratings: a moved club does not take its history with it. A club new to a league starts from the default rating, or from its older games in that league.

## Method

- One walk-forward fold per league with the production `asia_model.fit_fold`: coefficients fitted on seasons before 2026-27, the model chosen on 2025-26, default history from 2021-22.
- Features use only games of earlier UTC days.
- Earlier walk-forward seasons (2023-24 to 2025-26) come from `asia_model.walk_forward` on the same archive. `check` reproduces the cached 2025-26 rows of the target-pick study to 1e-9.
- A pick is a game whose favourite has a probability of at least 75%. No data gate is applied, as in [target-picks.md](target-picks.md).
- Baseline: the home win rate of all games of the league's loaded history (from 2021-22) on earlier UTC days.

## Pass rule, per league

All three:

1. 2026-27 picks: at least 20, hit rate at least 70%.
2. Picks of all walk-forward seasons together, 2026-27 included: at least 100, 95% Wilson lower bound at least 70%.
3. Log loss over all 2026-27 games below the baseline: the upper end of the paired 95% interval (model minus baseline, bootstrap over UTC days, 10,000 replicates, seed 20261222) is below zero.

Condition 2 rests mostly on earlier seasons, so it says little about the new leagues by itself.

Reported without any rule: accuracy and Brier over all games, calibration of the home probability in 10-point bins, results with and without a club that was not in the league in 2025-26, and results by month.

The run happens once. A failed league keeps its guard.

## Result

Run once on 22 December 2026. Both leagues passed all three conditions. Numbers: [result.json](kanit/japan_transfer/result.json). Intervals are 95%.

**This is not an untouched test.** 224 of the 2026-27 games (116 B.PREMIER, 108 B.ONE) had already been scored in October, and the decision rests on that same 2026-27 season.

| Picks of at least 75% | B.PREMIER (JP_B1) | B.ONE (JP_B2) |
|---|---|---|
| 2026-27 | 87.5% [79.0%, 92.9%] (77/88) | 83.2% [76.2%, 88.5%] (119/143) |
| All walk-forward seasons, 2026-27 included | 83.3% [80.7%, 85.7%] (730/876) | 85.8% [82.6%, 88.5%] (454/529) |

| All 2026-27 games: accuracy / log loss / Brier (games) | B.PREMIER | B.ONE |
|---|---|---|
| Model | 70.0% / 0.5740 / 0.1952 (317) | 69.8% / 0.5833 / 0.1989 (341) |
| Expanding home-win rate | 53.3% / 0.6912 / 0.2490 (317) | 53.7% / 0.6909 / 0.2489 (341) |
| Log loss, model minus baseline | -0.1173 [-0.1512, -0.0802] | -0.1076 [-0.1518, -0.0608] |

| Games with a club new to the league | League | Accuracy / log loss / Brier (games) | Picks |
|---|---|---|---|
| With | B.PREMIER | 72.9% / 0.5248 / 0.1746 (48) | 100.0% [79.6%, 100.0%] (15/15) |
| Without | B.PREMIER | 69.5% / 0.5827 / 0.1988 (269) | 84.9% [75.0%, 91.4%] (62/73) |
| With | B.ONE | 70.6% / 0.5825 / 0.1987 (262) | 84.2% [76.4%, 89.8%] (96/114) |
| Without | B.ONE | 67.1% / 0.5858 / 0.1995 (79) | 79.3% [61.6%, 90.2%] (23/29) |

| Month | B.PREMIER: accuracy / log loss / Brier (games) | Picks | B.ONE: accuracy / log loss / Brier (games) | Picks |
|---|---|---|---|---|
| 2026-09 | 50.0% / 0.7343 / 0.2641 (26) | 4/7 | 58.3% / 0.7293 / 0.2641 (24) | 6/9 |
| 2026-10 | 68.5% / 0.5905 / 0.2016 (127) | 25/29 | 68.3% / 0.6050 / 0.2083 (120) | 35/42 |
| 2026-11 | 72.2% / 0.5227 / 0.1741 (79) | 23/23 | 74.3% / 0.5238 / 0.1737 (113) | 44/49 |
| 2026-12 | 76.5% / 0.5479 / 0.1840 (85) | 25/29 | 69.0% / 0.5907 / 0.2008 (84) | 34/43 |

| Home win probability | B.PREMIER: games, mean probability, home wins | B.ONE: games, mean probability, home wins |
|---|---|---|
| 0%–10% | — | 10, 7.2%, 10.0% |
| 10%–20% | 16, 16.9%, 0.0% | 34, 15.7%, 17.6% |
| 20%–30% | 29, 26.1%, 31.0% | 48, 25.0%, 31.2% |
| 30%–40% | 41, 34.8%, 29.3% | 33, 34.9%, 39.4% |
| 40%–50% | 55, 45.1%, 41.8% | 38, 44.6%, 50.0% |
| 50%–60% | 56, 54.2%, 53.6% | 36, 55.9%, 58.3% |
| 60%–70% | 44, 65.1%, 72.7% | 43, 65.3%, 72.1% |
| 70%–80% | 36, 75.4%, 75.0% | 44, 74.8%, 72.7% |
| 80%–90% | 35, 84.2%, 91.4% | 41, 84.8%, 78.0% |
| 90%–100% | 5, 90.9%, 80.0% | 14, 92.1%, 92.9% |

September is weak in both leagues (about 25 games each, log loss above 0.69). Most B.ONE games involve a new club, so its result without them rests on 79 games.

## Serving after the result

- `asia_model.predict` and `walk_forward` accept 2026-27 only when every archive row of that season is the tested competition: JP_PREMIER (division 1, event 2) for JP_B1, JP_ONE (division 2, event 7) for JP_B2. Other rows, and 2027-28 and later, are refused. A new season needs a new test.
- The daily run then freezes forecasts for confirmed upcoming fixtures like any other league.
- The data gate is unchanged. The rule that blocks a club without an earlier season (`prior_season_missing`) exists only for Argentina, so it does not apply here. A new club is blocked only while it has fewer than five games or its last result is stale. The test above included the new clubs.
- On 22 December, all 48 fixtures of the next seven days passed the gate (26 B.PREMIER, 22 B.ONE); 15 of them (10 and 5) reached 75%.
- **New paired experiment epoch.** `asia_model.py` is a prediction module ([experiment-identity.md](experiment-identity.md)), so merging this change starts a new epoch. Settled pairs of the earlier epoch are kept and not pooled with new ones.
- The [pick list](target-picks.md) has a winner rule for both leagues.
