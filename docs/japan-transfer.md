# Japan model in the reorganised 2026-27 leagues

Fixed on 22 December 2026, before `scripts/evaluate_japan_transfer.py run` was run. `asia_model.predict` refuses JP_B1 and JP_B2 from 1 July 2026; this study asks whether the model still works there. It changes no model and no guard.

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
