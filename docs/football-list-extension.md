# Pick list: one test of every unlisted pair

## Protocol

Fixed on 22 December 2026, before any number under it was computed. Nothing here is revised after the results. It adds no rule and changes no listed rule, model or frozen forecast.

**Pairs: 26, tested together.** Every (league, market) pair without a rule in [policy.json](kanit/target_picks/policy.json), for leagues served live: basketball codes in `daily.LEAGUES` and football leagues with frozen forecasts in `data/football_ledger`.

- Basketball winner: KBL, PBA_GOV.
- EN1: 1X2, over/under 2.5, both teams to score.
- EN2: 1X2, over/under 2.5, both teams to score.
- ES1: double chance, both teams to score.
- IT1, DE1, FR1: over/under 2.5, both teams to score.
- NL1: both teams to score.
- PT1, TR1: 1X2, over/under 2.5, both teams to score.
- BR1: 1X2, over/under 2.5, both teams to score.

**This is a further look at seasons already seen.** The same seasons chose and confirmed the listed rules, and most of these pairs were already rejected on them. No correction for testing 26 pairs is applied. A pass is weak evidence; only games from a later registration on would be a clean test.

**Predictions.** The unchanged production walk-forward of [target-picks.md](target-picks.md), run one league at a time, through `basketball_rows` and `football_rows` of `scripts/evaluate_target_picks.py`, with today's archive (July 2020 games dated in 2020). The same exclusions apply.

**Seasons.** As in that study. Completed seasons are every walk-forward season up to the confirmation season, which is 2025-26, or 2025 for BR1. Earlier ones are the selection seasons. No 2026-27 result is read, except the live ledger below.

**Pick.** The model's favourite side of the market with a probability of at least 75%. No threshold is searched.

**A pair passes only if all hold:**

1. All completed seasons together: at least 100 picks, with a 95% Wilson lower bound of at least 70%.
2. The confirmation season: at least 20 picks, with a hit rate of at least 70%.
3. On the same picked games, all completed seasons together, the model's picks win more often than every fixed choice of the market: home, away (winner); home, draw, away (1X2); 1X, X2, 12 (double chance); over, under; yes, no. For each, the 95% interval of the paired difference (model hit minus fixed hit) must be above zero. The interval is the 2.5th and 97.5th percentiles of 10,000 resamples of match dates with replacement (seed 20261222); all picks of a date stay together.

A season without a prediction contributes no picks. The live ledger (retrospective, data gate applied for basketball) is reported apart and decides nothing.

**Listed pairs.** The same run is compared with the stored counts of the listed football rules, to show whether the date correction changed them. No listed rule changes whatever the comparison shows.

**If a pair passes** it is not added. That needs a separate decision and a new registration.

## Results

One run on 22 December 2026. Code: `scripts/evaluate_football_list_extension.py`. Numbers: [result.json](kanit/football_list_extension/result.json). The season table below was added to the script afterwards; the rerun from the same predictions gave the same results.

**One of 26 pairs passed: ES1 double chance. This study does not add it.** It was added afterwards by a separate decision, for games from 1 January 2027 on: see [target-picks.md](target-picks.md).

"Count bar" is condition 1, "Season bar" condition 2 and "Fixed choices" condition 3. The closest fixed choice is the one with the lowest interval bound. "pp" is percentage points.

| League | Market | All completed (95% Wilson, picks) | Confirmation season | Live | Closest fixed choice: gain (95%) | Count bar | Season bar | Fixed choices | Passed |
|---|---|---|---:|---:|---|---|---|---|---|
| KBL | Winner | 71.1% [63.4%, 77.8%] (149) | 3/7 (42.9%) | 2/2 (100.0%) | home: +6.0 pp [+0.0, +12.2] | no | no | no | no |
| PBA_GOV | Winner | 100.0% [20.7%, 100.0%] (1) | 1/1 (100.0%) | — | away: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| EN1 | 1X2 | 86.1% [79.8%, 90.6%] (158) | 3/3 (100.0%) | — | home: +5.1 pp [+1.9, +8.9] | yes | no | yes | no |
| EN1 | Over/under 2.5 | 72.2% [49.1%, 87.5%] (18) | — | — | over: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| EN1 | Both teams score | — | — | — | — | no | no | no | no |
| EN2 | 1X2 | 50.0% [21.5%, 78.5%] (8) | 0/1 (0.0%) | — | draw: +12.5 pp [-50.0, +75.0] | no | no | no | no |
| EN2 | Over/under 2.5 | 65.6% [48.3%, 79.6%] (32) | — | — | over: +25.0 pp [-9.4, +58.1] | no | no | no | no |
| EN2 | Both teams score | 100.0% [34.2%, 100.0%] (2) | — | — | no: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| ES1 | Double chance | 83.1% [81.6%, 84.4%] (2898) | 151/190 (79.5%) | 23/29 (79.3%) | 12: +5.0 pp [+3.2, +6.9] | yes | yes | yes | **yes** |
| ES1 | Both teams score | — | — | — | — | no | no | no | no |
| IT1 | Over/under 2.5 | 71.4% [35.9%, 91.8%] (7) | — | 1/1 (100.0%) | under: +42.9 pp [-42.9, +100.0] | no | no | no | no |
| IT1 | Both teams score | — | — | — | — | no | no | no | no |
| DE1 | Over/under 2.5 | 79.2% [70.0%, 86.1%] (96) | 13/14 (92.9%) | 0/2 (0.0%) | over: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| DE1 | Both teams score | 100.0% [56.6%, 100.0%] (5) | — | — | yes: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| FR1 | Over/under 2.5 | 81.5% [63.3%, 91.8%] (27) | 1/1 (100.0%) | — | over: +22.2 pp [-3.6, +46.2] | no | no | no | no |
| FR1 | Both teams score | — | — | — | — | no | no | no | no |
| NL1 | Both teams score | 66.7% [30.0%, 90.3%] (6) | 0/1 (0.0%) | 2/2 (100.0%) | no: +33.3 pp [-33.3, +100.0] | no | no | no | no |
| PT1 | 1X2 | 93.4% [86.4%, 96.9%] (91) | 14/16 (87.5%) | 1/1 (100.0%) | home: +6.6 pp [+2.2, +12.1] | no | no | yes | no |
| PT1 | Over/under 2.5 | 73.7% [51.2%, 88.2%] (19) | 1/1 (100.0%) | — | over: +10.5 pp [-15.8, +36.8] | no | no | no | no |
| PT1 | Both teams score | — | — | — | — | no | no | no | no |
| TR1 | 1X2 | 81.5% [63.3%, 91.8%] (27) | 2/2 (100.0%) | 1/1 (100.0%) | home: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| TR1 | Over/under 2.5 | 100.0% [61.0%, 100.0%] (6) | — | — | over: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| TR1 | Both teams score | — | — | — | — | no | no | no | no |
| BR1 | 1X2 | 84.2% [62.4%, 94.5%] (19) | 3/3 (100.0%) | — | home: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| BR1 | Over/under 2.5 | 68.5% [55.3%, 79.3%] (54) | 1/1 (100.0%) | — | under: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| BR1 | Both teams score | 60.0% [31.3%, 83.2%] (10) | — | — | yes: +20.0 pp [-40.0, +80.0] | no | no | no | no |

### Read this before using the ES1 result

- **In 2025-26 it did worse than always picking "12".** On the same 190 picks the model hit 79.5% and "12" hit 82.6%: -3.2 points (95% interval -9.9 to +3.7). Over "1X" the gain was +6.3 points (95% interval -1.5 to +14.3). Condition 3 is met only on all completed seasons pooled, as fixed beforehand.
- The pooled gain over "12" is +5.0 points (95% interval +3.2 to +6.9), and 2708 of the 2898 picks come from the earlier seasons.
- The pair was already rejected once: at its own threshold it lost to home or draw on 2025-26 ([target-picks.md](target-picks.md)). The 75% minimum and this bar are later choices, made on seasons already seen, among 26 pairs.
- The live ledger has 23 of 29, too few to say anything.

ES1 double chance by season, picks of at least 75% (computed after the results):

| Season | Picks | Model | Always 1X | Always X2 | Always 12 |
|---|---:|---:|---:|---:|---:|
| 2012-13 | 175 | 80.0% | 72.6% | 50.3% | 77.1% |
| 2013-14 | 243 | 79.4% | 72.8% | 48.6% | 78.6% |
| 2014-15 | 232 | 87.5% | 72.4% | 46.6% | 81.0% |
| 2015-16 | 211 | 84.4% | 75.4% | 44.5% | 80.1% |
| 2016-17 | 244 | 84.8% | 75.4% | 44.7% | 79.9% |
| 2017-18 | 239 | 83.3% | 72.0% | 50.2% | 77.8% |
| 2018-19 | 204 | 79.9% | 74.5% | 49.5% | 76.0% |
| 2019-20 | 217 | 84.8% | 81.1% | 43.8% | 75.1% |
| 2020-21 | 147 | 84.4% | 71.4% | 53.1% | 75.5% |
| 2021-22 | 195 | 85.1% | 76.9% | 48.7% | 74.4% |
| 2022-23 | 179 | 80.4% | 76.5% | 42.5% | 81.0% |
| 2023-24 | 213 | 85.0% | 78.9% | 47.4% | 73.7% |
| 2024-25 | 209 | 83.3% | 70.8% | 50.2% | 78.9% |
| 2025-26 | 190 | 79.5% | 73.2% | 44.2% | 82.6% |

### Other pairs

- EN1 1X2 passes the count bar and the fixed choices but has 3 picks in 2025-26.
- PT1 1X2 (91 picks, 16 in 2025-26) and DE1 over/under 2.5 (96 picks, 14 in 2025-26) miss both counts. DE1 picks only "over", so it cannot beat always over.
- KBL winner has 149 picks, but a lower bound of 63.4% and only 7 picks in 2025-26.
- The others have at most 54 picks of at least 75%, or none.

## Effect of the July 2020 date correction on listed rules

The listed football counts were recomputed with today's archive and compared with [evidence.json](kanit/target_picks/evidence.json) at each rule's threshold. No confirmation count changed. Selection counts changed only in the three leagues that had misdated games; the other listed rules are identical. No listed rule, threshold or record is changed, and thresholds were not selected again.

| Rule | Selection seasons, stored | Now |
|---|---:|---:|
| EN1 double chance | 4061/5186 (78.3%) | 4015/5123 (78.4%) |
| EN2 double chance | 4565/6185 (73.8%) | 4553/6174 (73.7%) |
| TR1 double chance | 1119/1475 (75.9%) | 1112/1472 (75.5%) |

At the 75% minimum with one pick per game ([floor.json](kanit/target_picks/floor.json)), the selection counts move from 2817/3463 to 2780/3422 (EN1), 2244/2938 to 2233/2928 (EN2) and 723/905 to 730/918 (TR1). The "earlier seasons" record shown with the list was computed before the correction.

## What adding ES1 double chance would need

This was written before the decision to add it, and has since been done. It needs its own decision and, as in [euro-leagues-daily.md](euro-leagues-daily.md), a second registration group:

- its own registration time, later than the merge, with no earlier game listed or counted;
- its own stop rule count: looks at 200, 400, ... settled picks of the new rule only, with the existing constants. The rule had 190 picks in 2025-26, so the first look would take about a season;
- no change to the existing registration, rules or recorded looks.

**Overlap.** ES1 already lists 1X2 and over/under 2.5, and the list takes one market per game. The new rule would outrank both by confirmation lower bound and take picks from them. To leave the existing counts unchanged, existing rules must keep priority, and the new rule may only apply to ES1 games where no existing rule is met.

Files to change:

- `src/bbtahmin/target_picks.py`: the policy holds one registration time and one stop rule. `load_policy`, `choose_pick` (priority), `build_list`, `_listed`, `due_looks`, `read_looks`, `score_list` and the two Markdown writers must work by group. Look file names already start with the registration time.
- `docs/kanit/target_picks/policy.json`: the second group, its rule and a hash of this evidence; a step in a script writes it.
- `scripts/live_scorecard.py` and `src/bbtahmin/live_scorecard.py`: record and show looks by group.
- `tests/test_target_picks.py`: registration boundary, separate counts, priority and unchanged existing looks.
- `docs/target-picks.md`: the new group and its limits.

The publish gate already allows new files in `data/target_pick_looks/`. No file in `PREDICTION_MODULES` needs to change.
