# Target pick list

## Why

Published picks should hit about 70–80%. The accuracy over all games cannot get there: football 1X2 favourites win about half the time. The list therefore chooses which game and which market to publish. It changes no model, no probability and no frozen forecast.

## Published rule in short

A pick is listed only when a rule below allows it **and** the model gives it at least 75%.

| Minimum per pick | Earlier seasons | 2025-26 | Live ledger (retrospective) |
|---|---|---|---|
| None (first version, never in force) | 75.5% (44,321) | 76.4% (4,289) | 75.3% (498) |
| 70% | 77.8% (36,771) | 78.2% (3,583) | 78.5% (433) |
| **75% (published)** | **81.2%** (23,476) | **81.0%** [79.3%, 82.6%] (2,241) | **80.8%** [76.0%, 84.8%] (307) |
| 80% | 87.4% (10,184) | 88.4% (932) | 89.2% (111) |

- The minimum was added after the first results were seen, because low-threshold rules let through 50–70% picks. The 2025-26 table by probability suggested it, so the earlier seasons are the better check. The value 75% was picked from this table; only games from registration on are clean evidence.
- All columns use the rules that passed, so they share the selection described under "Results".
- At 75%, basketball hits 83.7% (516) and football 80.2% (1,725) in 2025-26. Almost every football pick is double chance. Always taking "12" on those football games hits 75.4%.
- The model is unchanged and all-game accuracy does not move. The list is shorter, and some days may have no picks.

Numbers: [floor.json](kanit/target_picks/floor.json).

## Added leagues

Added on 22 December 2026, before the list took effect. This departs from the protocol below, which said the rule would not be revised. The first version judged thresholds before the 75% minimum existed, so it rejected leagues for their 50–70% picks, which are never listed.

**Criterion**, applied to every basketball league with a current model and no rule. Picks of at least 75% must have:

- at least 100 results over all completed seasons and the live ledger together, with a 95% lower bound of at least 70%;
- at least 20 results and a 70% hit rate in 2025-26;
- a 70% hit rate in the live ledger once it has 20 results.

| League | Together | 2025-26 | Live, to 22 December | Added |
|---|---|---|---|---|
| E | 82.5% (1,358) | 79.0% (81) | 82.4% (34) | yes |
| ECW | 81.7% (104) | 78.5% (79) | 92.0% (25) | yes |
| FEC | 80.0% (120) | 77.0% (87) | 87.9% (33) | yes |
| ARG_LNB | 80.0% (110) | 76.9% (39) | 78.6% (14) | yes |
| KBL | 71.5% (151) | 42.9% (7) | 2 of 2 | no |
| PBA_GOV | 1 of 1 | 1 of 1 | — | no |

- The criterion was written after most 2025-26 numbers and the live scorecard had been seen, and it uses live results. It is weaker evidence than the original rules. Only games from registration on are a clean test, and the scorecard shows each league separately.
- ECW, FEC and ARG_LNB pass narrowly on count. ECW and FEC have one completed season.
- The record shown with the list now includes these leagues: 80.6% (2,527) in 2025-26, against 81.0% (2,241) before. The tables below describe the original rules.

Numbers: [extension.json](kanit/target_picks/extension.json).

## Japan

Added on 22 December 2026, before the list took effect. JP_B1 and JP_B2 had passed the original rules but had no 2026-27 model. Their model then passed [one test on the reorganised leagues](japan-transfer.md), so both get a winner rule at the 75% minimum. No threshold was tuned.

| League | Earlier seasons | 2025-26 | 2026-27 to 20 December |
|---|---|---|---|
| JP_B1 (B.PREMIER) | 84.1% (534) | 80.3% (254) | 87.5% (88) |
| JP_B2 (B.ONE) | 86.1% (267) | 88.2% (119) | 83.2% (143) |

- The list shows the 2025-26 numbers, as for the other rules. Those games were in the old B1 and B2. The table under "Rules" below still shows the status at the first registration.
- 224 of the 2026-27 games had been scored in October, so the test is not untouched. Only games from registration on are clean evidence.
- **The evaluated picks had no data gate; listed picks must pass it.**
- The record shown with the list now includes these leagues: 80.9% (2,900) in 2025-26 and 81.4% (25,577) in earlier seasons.

Numbers: [japan.json](kanit/target_picks/japan.json).

## Later registration: ES1 double chance

Added on 22 December 2026 as a second registration group, for games from 1 January 2027 00:00 UTC on. No earlier game is listed or counted under it. ES1 double chance was the one pair of 26 that passed a bar fixed before its result ([football-list-extension.md](football-list-extension.md)). Its minimum probability is 75%.

- **In 2025-26 always picking "12" did better.** On the same 190 picks the model hit 151 (79.5%) and "12" hit 82.6%. The model is ahead only over all completed seasons together (+5.0 points). The scorecard therefore keeps "Always 12, same games" next to this rule.
- **This is a further look at seasons already seen,** among 26 pairs, with no correction for that. The original rules below had rejected this pair. Only games from its registration on are clean evidence.
- **Existing rules keep priority.** The rule applies only to ES1 games where no existing rule is met, so existing picks, counts and looks do not change. If an existing rule is suspended, it no longer counts as met for new forecasts.
- **The 151 of 190 shown as its record is the study's own number.** It includes the games that ES1 1X2 would take first, so it is not exactly the record of the games this rule will list. ES1 1X2 had 8 such picks in 2025-26, all hits; without them it is 143 of 182 (78.6%).
- **It is counted apart:** its own row with its start date, its own settled picks and its own looks. The total, the probability bands and the "last completed season" sentence of the list do not include it.
- **Its stop rule has the same constants and its own count.** With at most about 190 picks a season, the first look at 200 takes about a season or longer. Until then nothing stops this rule. There is no early warning, because that would need a new rule; the scorecard row shows the running numbers.

In [policy.json](kanit/target_picks/policy.json) each entry of `groups` has its own registration time, minimum, stop rule, rules and evidence hash. The code also refuses a group whose rules differ from the passed pairs in its evidence. The entry was written by `scripts/evaluate_football_list_extension.py register`.

## Later registration: second list, 70% to 75%

Added on 23 December 2026 as a third registration group, for games from 8 January 2027 00:00 UTC on: E winner, NBA winner and IT1 double chance, with a model probability of at least 70% and below 75%. It has its own section, count and stop rule, and is used only where no earlier rule is met. Protocol, results and limits: [second-list.md](second-list.md).

## Core list, 80% and above

Added on 25 December 2026. The core list is a view of the main list: the pick the main list shows for a game, kept when its model probability is at least 80%. ★ marks at least 85%. Rules, one-pick-per-game order and data gate are those of the main list. The Turkish page shows it first. It has its own registration time, `core.registered_at_utc` in [policy.json](kanit/target_picks/policy.json); no earlier game is shown or counted in it.

| Model probability | Earlier seasons | 2025-26 | Picks per week, 2025-26 |
|---|---|---|---:|
| At least 75% (main list) | 81.4% [80.9%, 81.8%] (25,577) | 80.9% [79.5%, 82.3%] (2,900) | 47.5 |
| **At least 80% (core)** | **87.2%** [86.6%, 87.8%] (11,541) | **87.1%** [85.2%, 88.8%] (1,363) | 22.3 |
| At least 85% (★) | 91.0% [90.3%, 91.8%] (5,575) | 91.5% [89.1%, 93.4%] (634) | 10.4 |

- **These rates are retrospective.** Neither value was tuned: 80% was already a band edge of this list, and 85% one of the fixed steps of `scripts/confidence_report.py` (it is not a band edge here). But making a tier of them was decided after these results were seen. Only games from the registration on are clean evidence. The rates are not a promise.
- **Volume falls** from about 47 to about 22 picks a week, and to about 10 for ★. That is the average over the 61 calendar weeks of 2025-26 with any game; some weeks have none.
- **ECW and FEC ran lower than stated at this level.** In 2025-26 ECW hit 80.6% of 62 against a mean model probability of 88.0%, FEC 81.8% of 66 against 88.1%. They stay in, because dropping them would use their outcomes. ARG_LNB (75.0% of 20) is too small to judge. The scorecard has a row per league.
- Basketball hit 85.1% (753) and football 89.5% (610) in 2025-26. The football picks are almost all double chance, an easier target than 1X2.
- JP_B1 often lists the same pairing on two days in a row, so picks are not fully independent and the intervals are somewhat too narrow.
- As for the main list, the evaluated games had no data gate.

**The main list comes first.** The tier is applied after the main list has chosen its pick. In one ES1 game of 2018-19 the main list takes 1X2 at 75.3% although over 2.5 goals had 82.7%, so the game is not a core pick. Applying the 80% floor before the choice would count it and give 11,542.

**Nothing else changes.** Core picks stay in the main list, its counts, its looks and its stop rule. The core count is a second count of the same picks and must not be added to the main total.

**Withdrawal.** At every 200 settled core picks a look is written once to `data/target_pick_looks/core_*.json`, with the same ordering and append-only rules as the looks below. If the 95% Wilson upper bound over all core picks so far is below 80% (at the first look: 148 hits or fewer of 200), the core heading is withdrawn until a new registration. The main list goes on. Forecasts recorded before the withdrawal stay in the core count, later ones do not. At 22 picks a week a look takes about nine weeks.

`scripts/simulate_target_stop_rule.py` gives the share of 20,000 runs withdrawn by each look (independent games, constant hit rate):

| True hit rate | Look 1 (200) | Look 2 (400) | Look 5 (1,000) |
|---|---:|---:|---:|
| 87% | 0.00% | 0.00% | 0.00% |
| 84% (seasons starting in 2020, the lowest with 300 picks or more) | 0.02% | 0.02% | 0.02% |
| 80% | 2.46% | 4.56% | 7.40% |
| 75% | 40.28% | 72.02% | 97.82% |
| 70% | 90.48% | 99.72% | 100.00% |

So a tier that truly hits 80% or more is withdrawn wrongly in at most 7.4% of runs over five looks. A tier that hits 80% instead of the measured 87% is usually not withdrawn: the rule only catches a clear failure.

Numbers: [tiers.json](kanit/target_picks/tiers.json), with the SHA-256 of every cached prediction file, written by `scripts/evaluate_core_tier.py evaluate`. The code refuses a core entry that differs from this file, or whose file was measured with other main list rules. `scripts/evaluate_core_tier.py register --registered <UTC time>` writes the entry and can move its start.

## Double chance picks by type

Added on 25 December 2026. The scorecard splits the settled double chance picks of the first registration into "12" (no draw) and 1X or X2. In past seasons the "12" picks were the weaker ones. The split is descriptive and no rule uses it.

## Stop rule

Added on 22 December 2026, before the list took effect. It is fixed and not tuned. The constants are `stop_rule` in [policy.json](kanit/target_picks/policy.json).

- Each registration group is counted alone. The text below holds for each of them.
- Settled listed picks from registration on are ordered by start, then event ID.
- A look happens only when their count reaches 200, 400, 600 and so on. It uses the first 200, 400, ... picks in that order, cumulatively.
- A rule (sport, league, market) with at least 30 of those picks and a 95% Wilson upper bound below 75% is suspended.
- A suspension is never lifted automatically. Only a new registration does that.
- A suspended rule adds no new pick: forecasts recorded at or after the look was recorded are not listed or counted under it. A lower-ranked rule of the same game may still be used. Forecasts recorded earlier stay listed and counted.

**Recorded looks.** A pure recomputation cannot keep an earlier look fixed, because a result can arrive late, or be disputed or corrected, and change which picks are the first 200. So each look is written once to its own file in `data/target_pick_looks/`. A recorded look is never recomputed or overwritten, and the publish gate only allows new files there. A late result still counts in the hit rates and in the next look. Suspensions are read from these files alone.

The daily workflow records due looks (`scripts/live_scorecard.py --record-looks`) before it collects data, from the results already saved. A look therefore appears one run after its picks settle, and every forecast that run freezes comes after it.

**False stops.** `scripts/simulate_target_stop_rule.py` (seed 20261222, 20,000 runs, 400 listed picks, two looks) draws picks with the league shares of the 2025-26 listed picks, one rule per league, and gives every rule the same true hit rate.

| Rule's share of picks | True 80%: suspended | True 65%: suspended |
|---|---:|---:|
| 8.8% (JP_B1, NBA) | 0.3 to 0.4% | 24.4 to 24.5% |
| 8.4% (NL1) | 0.3% | 22.1% |
| 7.4% (FR1) | 0.1% | 14.1% |
| 6.0% (BR1) | 0.1% | 3.3% |
| 4.1% or less (10 rules) | 0.1% or less | 0.1% or less |
| Any of the 20 rules | 2.0% | 81.1% (all rules at 65%) |

The table includes the two Japanese rules added above. The rule is cautious: it rarely stops a good rule, and it is slow to stop a bad one. After 400 picks a rule that truly hits 65% is still listed in most runs, and a small league almost never reaches 30 picks. It is no proof that the remaining rules are good. The simulation assumes independent games and constant shares and hit rates.

## Probability bands

The pick list and the scorecard's "Target picks" section also break listed picks down into three left-closed probability bands: 75%–80%, 80%–90%, and 90%–100% (with 1.0 in the last band). The scorecard bands cover the first registration only. These bands are descriptive only and were fixed on 22 December 2026, before the first listed pick settled. They are never used to choose picks, suspend rules, or change any threshold.

## Protocol

Written and committed before any result below was computed. The rule is not revised afterwards.

**Leagues.** Basketball: every code in `daily.LEAGUES`. Football: every league with frozen forecasts in `data/football_ledger` (EN1, EN2, ES1, IT1, DE1, FR1, NL1, PT1, TR1, BR1).

**Predictions.** Out-of-sample predictions from the repository's own chronological backtests with the production model.

| League | Code | Model |
|---|---|---|
| E, NBA | `backtest.run` | The model `tahmin.en_iyi_model` picks from earlier seasons only |
| KBL, JP_B1, JP_B2, PBA_GOV | `asia_model.walk_forward` | `selected_policy` |
| ABA, UKR, TR_BSL, ARG_LNB | `regional_model.walk_forward` | `selected_policy` |
| ECW, FEC | `competition_model.walk_forward` | Fixed Ridge model |
| Football | `football.challenger.fit`, refitted at the start of every month | `DEFAULT_VARIANT` (`opponent`) |

EuroLeague and NBA games marked neutral are left out, because production does not forecast them. Football games whose forecast carries history issues are left out, because production refuses them.

**Markets.** Basketball winner. Football 1X2, double chance (the two most likely classes), over/under 2.5 and both teams to score. The pick is always the model's favourite side of that market.

**Season split.**

- SELECT: every walk-forward season before the last completed one.
- CONFIRM: the last completed season, used once. That is 2025-26, or 2025 for BR1, which plays by calendar year. The BR1 2026 archive is incomplete and is not used.
- LIVE: the ledger of frozen forecasts, reported last and separately. It never chooses anything. Results from 2026-27 are used nowhere else.

**Rule.** For each league and market, take the lowest threshold from 0.50 to 0.90 in steps of 0.01 whose SELECT picks number at least 100 and have a 95% Wilson lower bound of at least 0.70. No such threshold means the pair is not published.

**Double chance hurdle.** The threshold must also beat always taking home or draw on the same selected SELECT games: the lower 95% bound of the mean paired difference (hit minus home-or-draw hit, normal approximation) must be above zero. In CONFIRM the hit rate must be at least the home-or-draw rate on the same games.

**CONFIRM.** A pair passes with a CONFIRM hit rate of at least 70% on at least 20 picks. Fewer picks means unconfirmed. Pairs that fail or stay unconfirmed are not published.

**Headline.** All pairs with a SELECT threshold, pooled over CONFIRM, at most one market per game (the pair with the highest SELECT lower bound). Only leagues whose production model can forecast 2026-27 count; Japan is shown apart because at that time its model refused the reorganised 2026-27 leagues. Dropping the pairs that fail uses CONFIRM, so the number after dropping is no longer clean evidence. Both are reported.

**The list.** At most one market per game, the published pair with the highest CONFIRM lower bound. Basketball forecasts must also pass the existing data gate (`selection_eligible`), since stale history is not what the backtest measured. This gate does not look at outcomes. The historical games were not filtered by it.

## Results

Code: `scripts/evaluate_target_picks.py`. Numbers: [evidence.json](kanit/target_picks/evidence.json); thresholds were committed in [selection.json](kanit/target_picks/selection.json) before the confirmation step ran. Hit rates show the 95% Wilson interval and the number of picks.

| Pool | Hit rate |
|---|---|
| **Headline: CONFIRM, all rules chosen on earlier seasons** | 75.6% [74.4%, 76.8%] (4872) |
| Headline, basketball | 73.4% [71.2%, 75.4%] (1687) |
| Headline, football | 76.8% [75.3%, 78.2%] (3185) |
| Headline with Japan added | 75.1% [74.0%, 76.2%] (5839) |
| CONFIRM after dropping failed rules (not clean evidence) | 76.4% [75.1%, 77.7%] (4289) |
| LIVE, all selected rules (retrospective) | 73.2% [69.5%, 76.5%] (622) |
| LIVE, published rules (retrospective) | 75.3% [71.3%, 78.9%] (498) |
| LIVE, published rules, basketball | 69.1% [59.9%, 77.0%] (110) |
| LIVE, published rules, football | 77.1% [72.6%, 81.0%] (388) |

LIVE games were already public when the rules were published, so they are a check and not prospective evidence. The scorecard counts prospective picks from registration.

### Read this before the headline

- **Football is almost only double chance.** Its threshold is 0.50 everywhere, so every game gets a pick, usually "12" (no draw). This is an easy target. Football 1X2 accuracy has not improved.
- **Always picking "12" does nearly as well.** Checked after the results: on the CONFIRM games it hits 74.2%, against 76.8% for the model, a gain of 2.6 points (95% interval 1.3 to 4.0). In ES1 it beats the model (75.8% against 73.8%).
- **A rule's hit rate is an average.** Picks close to a low threshold are much weaker. CONFIRM hit rate of the headline picks by model probability, also computed after the results:

| Model probability | Basketball | Football |
|---|---|---|
| 50%–60% | 58.2% [51.1%, 65.0%] (189) | — |
| 60%–70% | 67.3% [63.4%, 70.9%] (596) | 69.8% [56.5%, 80.5%] (53) |
| 70%–80% | 76.9% [73.2%, 80.3%] (546) | 73.4% [71.7%, 75.1%] (2447) |
| 80%–90% | 85.2% [80.6%, 88.9%] (284) | 88.4% [85.6%, 90.7%] (604) |
| 90%–100% | 90.3% [81.3%, 95.2%] (72) | 96.3% [89.7%, 98.7%] (81) |

- **CONFIRM is unseen by the thresholds, not by the models.** The football default and the extended basketball features were chosen in earlier work that looked at 2025-26, so the models may be slightly flattered.
- **Passing means a hit rate of at least 70%, not a lower bound of 70%.** Several rules pass on few picks and their intervals reach well below 70%.

### Rules

| League | Market | Threshold | SELECT | CONFIRM | CONFIRM mean probability | Coverage | Picks per week | LIVE | Status |
|---|---|---:|---|---|---:|---:|---:|---|---|
| E | Winner | 0.56 | 71.8% [70.3%, 73.3%] (3413) | 67.1% [61.7%, 72.1%] (310) | 68.9% | 78% | 9.6 | 60.9% [50.7%, 70.2%] (92) | failed |
| JP_B1 | Winner | 0.57 | 72.9% [70.3%, 75.4%] (1166) | 71.6% [68.0%, 75.0%] (637) | 72.6% | 82% | 20.9 | — | passed, no 2026-27 model |
| JP_B2 | Winner | 0.57 | 74.1% [70.6%, 77.3%] (659) | 75.2% [70.2%, 79.5%] (330) | 72.2% | 79% | 11.2 | — | passed, no 2026-27 model |
| ABA | Winner | 0.50 | 73.4% [71.6%, 75.1%] (2375) | 73.8% [68.0%, 78.9%] (248) | 72.9% | 100% | 6.9 | 63.5% [51.1%, 74.3%] (63) | passed |
| UKR | Winner | 0.55 | 73.8% [70.8%, 76.6%] (855) | 72.2% [63.1%, 79.8%] (108) | 72.0% | 85% | 3.6 | 72.7% [55.8%, 84.9%] (33) | passed |
| TR_BSL | Winner | 0.50 | 72.2% [70.6%, 73.7%] (3272) | 74.3% [68.7%, 79.2%] (261) | 72.1% | 100% | 6.8 | 85.7% [60.1%, 96.0%] (14) | passed |
| NBA | Winner | 0.61 | 71.6% [70.5%, 72.7%] (6555) | 75.7% [72.5%, 78.6%] (760) | 72.1% | 58% | 22.4 | — | passed |
| EN1 | 1X2 | 0.59 | 73.8% [71.2%, 76.2%] (1193) | 65.9% [51.1%, 78.1%] (44) | 63.8% | 12% | 1.1 | 50.0% [21.5%, 78.5%] (8) | failed |
| EN1 | Double chance | 0.50 | 78.3% [77.2%, 79.4%] (5186) | 75.7% [71.0%, 79.8%] (362) | 76.8% | 100% | 9.0 | 75.9% [63.5%, 85.0%] (58) | passed |
| EN2 | Double chance | 0.50 | 73.8% [72.7%, 74.9%] (6185) | 76.0% [72.2%, 79.5%] (521) | 74.7% | 100% | 12.7 | 75.0% [64.8%, 83.0%] (84) | passed |
| ES1 | 1X2 | 0.58 | 73.6% [70.9%, 76.2%] (1074) | 77.8% [66.9%, 85.8%] (72) | 66.1% | 20% | 1.8 | 72.7% [43.4%, 90.3%] (11) | passed |
| ES1 | Double chance | 0.50 | 78.6% [77.3%, 79.7%] (4483) | 73.8% [69.0%, 78.1%] (359) | 76.8% | 100% | 8.9 | 73.9% [59.7%, 84.4%] (46) | failed |
| ES1 | Over/under 2.5 | 0.69 | 74.9% [70.1%, 79.2%] (347) | 76.2% [54.9%, 89.4%] (21) | 71.7% | 6% | 0.5 | 71.4% [35.9%, 91.8%] (7) | passed |
| IT1 | 1X2 | 0.60 | 73.8% [70.6%, 76.7%] (774) | 77.4% [64.5%, 86.5%] (53) | 65.2% | 15% | 1.3 | 66.7% [35.4%, 87.9%] (9) | passed |
| IT1 | Double chance | 0.50 | 78.2% [76.9%, 79.4%] (4103) | 76.9% [72.3%, 81.0%] (364) | 76.9% | 100% | 9.3 | 73.5% [59.7%, 83.8%] (49) | passed |
| DE1 | 1X2 | 0.63 | 73.8% [70.2%, 77.1%] (625) | 78.9% [63.7%, 88.9%] (38) | 72.0% | 13% | 1.0 | 62.5% [30.6%, 86.3%] (8) | passed |
| DE1 | Double chance | 0.50 | 77.7% [76.4%, 78.9%] (4150) | 77.1% [71.9%, 81.5%] (292) | 78.2% | 100% | 7.6 | 78.6% [64.1%, 88.3%] (42) | passed |
| FR1 | 1X2 | 0.63 | 75.0% [70.5%, 79.0%] (396) | 73.5% [56.9%, 85.4%] (34) | 68.4% | 12% | 0.9 | 50.0% [15.0%, 85.0%] (4) | passed |
| FR1 | Double chance | 0.50 | 77.3% [75.9%, 78.7%] (3551) | 78.3% [73.2%, 82.6%] (290) | 77.7% | 100% | 7.4 | 83.3% [68.1%, 92.1%] (36) | passed |
| NL1 | 1X2 | 0.60 | 74.4% [70.4%, 78.0%] (508) | 71.6% [59.9%, 81.0%] (67) | 67.7% | 23% | 1.7 | 70.0% [39.7%, 89.2%] (10) | passed |
| NL1 | Double chance | 0.50 | 78.5% [76.5%, 80.3%] (1746) | 76.7% [71.5%, 81.2%] (288) | 78.6% | 100% | 7.1 | 75.6% [60.7%, 86.2%] (41) | passed |
| NL1 | Over/under 2.5 | 0.73 | 77.8% [70.6%, 83.6%] (153) | 81.0% [60.0%, 92.3%] (21) | 77.8% | 7% | 0.5 | 78.6% [52.4%, 92.4%] (14) | passed |
| PT1 | 1X2 | 0.52 | 73.9% [70.5%, 77.0%] (696) | 69.7% [61.4%, 76.9%] (132) | 64.8% | 46% | 3.3 | 77.8% [45.3%, 93.7%] (9) | failed |
| PT1 | Double chance | 0.50 | 78.8% [76.9%, 80.6%] (1825) | 80.0% [75.0%, 84.2%] (285) | 79.1% | 100% | 7.1 | 79.4% [63.2%, 89.7%] (34) | passed |
| TR1 | Double chance | 0.50 | 75.9% [73.6%, 78.0%] (1475) | 70.7% [59.6%, 79.8%] (75) | 77.5% | 100% | 6.0 | 83.3% [66.4%, 92.7%] (30) | passed |
| BR1 | Double chance | 0.50 | 77.7% [75.8%, 79.6%] (1823) | 79.4% [74.8%, 83.3%] (349) | 76.7% | 100% | 9.6 | — | passed |

Coverage and picks per week are per rule, before the one-market-per-game limit. SELECT mean probabilities are in the evidence file.

### Double chance against home or draw

| League | SELECT | Home or draw | CONFIRM | Home or draw |
|---|---:|---:|---:|---:|
| EN1 | 78.3% | 68.7% | 75.7% | 69.1% |
| EN2 | 73.8% | 70.0% | 76.0% | 67.8% |
| ES1 | 78.6% | 71.4% | 73.8% | 74.4% |
| IT1 | 78.2% | 68.9% | 76.9% | 64.8% |
| DE1 | 77.7% | 69.6% | 77.1% | 67.8% |
| FR1 | 77.3% | 69.3% | 78.3% | 70.7% |
| NL1 | 78.5% | 68.7% | 76.7% | 70.5% |
| PT1 | 78.8% | 67.2% | 80.0% | 68.8% |
| TR1 | 75.9% | 71.0% | 70.7% | 65.3% |
| BR1 | 77.7% | 74.9% | 79.4% | 75.6% |

### Failures

- E Winner: CONFIRM 67.1% [61.7%, 72.1%] (310). Hit rate below 70%. Not published.
- EN1 1X2: CONFIRM 65.9% [51.1%, 78.1%] (44). Hit rate below 70%. Not published.
- ES1 Double chance: CONFIRM 73.8% [69.0%, 78.1%] (359). Below home or draw (74.4%) on the same games. Not published.
- PT1 1X2: CONFIRM 69.7% [61.4%, 76.9%] (132). Hit rate below 70%. Not published.
- ECW and FEC have no walk-forward season before 2025-26, so no threshold can be selected and they are not published, although ECW favourites do well in the live ledger.
- No threshold met the rule on SELECT:

| League | Market | Best SELECT result with at least 100 picks |
|---|---|---|
| KBL | Winner | 72.8% [67.5%, 77.5%] (301) at 0.70 |
| PBA_GOV | Winner | fewer than 100 picks |
| ECW | Winner | fewer than 100 picks |
| FEC | Winner | fewer than 100 picks |
| ARG_LNB | Winner | 77.1% [68.2%, 84.1%] (105) at 0.70 |
| EN1 | Over/under 2.5 | 73.6% [65.9%, 80.1%] (144) at 0.69 |
| EN1 | Both teams score | 60.6% [56.5%, 64.5%] (558) at 0.61 |
| EN2 | 1X2 | 66.9% [61.6%, 71.7%] (332) at 0.61 |
| EN2 | Over/under 2.5 | 62.9% [56.0%, 69.4%] (197) at 0.69 |
| EN2 | Both teams score | 58.2% [54.3%, 61.9%] (650) at 0.61 |
| ES1 | Both teams score | 68.4% [61.9%, 74.3%] (212) at 0.64 |
| IT1 | Over/under 2.5 | 60.1% [56.4%, 63.7%] (697) at 0.62 |
| IT1 | Both teams score | 61.2% [54.9%, 67.1%] (242) at 0.63 |
| DE1 | Over/under 2.5 | 72.5% [63.4%, 80.0%] (109) at 0.74 |
| DE1 | Both teams score | 65.3% [61.8%, 68.7%] (727) at 0.63 |
| FR1 | Over/under 2.5 | 63.7% [59.8%, 67.4%] (625) at 0.64 |
| FR1 | Both teams score | 56.5% [52.9%, 60.0%] (747) at 0.59 |
| NL1 | Both teams score | 62.3% [54.7%, 69.4%] (162) at 0.66 |
| PT1 | Over/under 2.5 | 65.8% [59.2%, 71.7%] (219) at 0.65 |
| PT1 | Both teams score | 55.6% [51.8%, 59.4%] (665) at 0.56 |
| TR1 | 1X2 | 74.7% [67.2%, 81.0%] (150) at 0.64 |
| TR1 | Over/under 2.5 | 70.1% [61.3%, 77.6%] (117) at 0.65 |
| TR1 | Both teams score | 53.7% [50.3%, 57.2%] (802) at 0.54 |
| BR1 | 1X2 | 71.1% [65.0%, 76.5%] (235) at 0.60 |
| BR1 | Over/under 2.5 | 68.4% [63.6%, 72.8%] (389) at 0.67 |
| BR1 | Both teams score | 55.0% [52.0%, 58.0%] (1045) at 0.56 |

### Games and seasons

Walk-forward games per league. The last season is CONFIRM.

| League | SELECT seasons | SELECT games | CONFIRM season | CONFIRM games |
|---|---|---:|---|---:|
| E | 16 (2009-10 to 2024-25) | 4159 | 2025-26 | 399 |
| KBL | 6 (2019-20 to 2024-25) | 1560 | 2025-26 | 270 |
| JP_B1 | 2 (2023-24 to 2024-25) | 1439 | 2025-26 | 780 |
| JP_B2 | 2 (2023-24 to 2024-25) | 840 | 2025-26 | 420 |
| PBA_GOV | 1 (2024-25 to 2024-25) | 2 | 2025-26 | 72 |
| ABA | 13 (2012-13 to 2024-25) | 2375 | 2025-26 | 248 |
| ECW | 0 | 0 | 2025-26 | 214 |
| FEC | 0 | 0 | 2025-26 | 195 |
| UKR | 6 (2018-19 to 2024-25) | 989 | 2025-26 | 127 |
| TR_BSL | 13 (2012-13 to 2024-25) | 3272 | 2025-26 | 261 |
| ARG_LNB | 1 (2024-25 to 2024-25) | 429 | 2025-26 | 395 |
| NBA | 9 (2016-17 to 2024-25) | 11508 | 2025-26 | 1316 |
| EN1 | 15 (2010-11 to 2024-25) | 5186 | 2025-26 | 362 |
| EN2 | 13 (2010-11 to 2024-25) | 6185 | 2025-26 | 521 |
| ES1 | 13 (2012-13 to 2024-25) | 4483 | 2025-26 | 359 |
| IT1 | 12 (2013-14 to 2024-25) | 4103 | 2025-26 | 364 |
| DE1 | 15 (2010-11 to 2024-25) | 4150 | 2025-26 | 292 |
| FR1 | 11 (2014-15 to 2024-25) | 3551 | 2025-26 | 290 |
| NL1 | 7 (2018-19 to 2024-25) | 1746 | 2025-26 | 288 |
| PT1 | 7 (2018-19 to 2024-25) | 1825 | 2025-26 | 285 |
| TR1 | 5 (2018-19 to 2024-25) | 1475 | 2025-26 | 75 |
| BR1 | 6 (2018 to 2024) | 1823 | 2025 | 349 |

Some seasons are missing or incomplete in the archives. The TR1 archive for 2025-26 stops in November 2025.

## The published list

- [policy.json](kanit/target_picks/policy.json) holds the registration time, the rules with their records, and a hash of the evidence. The code refuses a policy that does not match its evidence.
- `scripts/target_picks.py` writes `target_picks.md` and `target_picks.json` to `docs/kanit/live_scorecard/`. The scheduled refresh runs it after the scorecard step.
- The same step writes `target_picks.tr.md`, a Turkish view of `target_picks.json` for phones. Probabilities there are rounded down to whole percents, and if a league or market has no Turkish text, the page points to the English list instead and the run shows a warning.
- `results` in `target_picks.json` holds every pick that started today or in the last seven Istanbul days, as hit, miss, pending or excluded, and the totals since registration. The Turkish view shows today first, then these days, then later games. The games and the counting are the scorecard's own, so a forecast that qualified but was withheld counts here too, as it does in the scorecard. The audit fails if a finished pick on the page differs from that counting. If the results cannot be computed, the page says so and the list is still published.
- If the football step fails, its ledger is restored to the last published state and the basketball list is still written. Once the football report is older than 36 hours, football picks are withheld.
- It reads frozen forecasts only: games that have not started, that start at or after registration, and whose forecast comes from the model the rule was measured with. Kickoff times are in Europe/Istanbul.
- A qualifying game that the latest schedule check no longer confirms is shown as withheld. With no qualifying game the list says so.
- The scorecard section "Target picks" applies the same rules to every scored game that started at or after registration, including any the list withheld. Earlier results are never added.
- The 65% and 60% tier in the scorecard is separate and unchanged. That tier excludes ABA; this protocol does not, because LIVE may not choose anything.

NBA forecasts frozen before the history repair of December 2026 do not pass the data gate, so NBA picks appear only with newer forecasts.

Changing any rule needs a new registration time, and new unseen games to confirm it.
