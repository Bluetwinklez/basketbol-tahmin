# EuroCup, Champions League and EuroLeague Women: admission protocol

Fixed on 22 December 2026, before any number under it was computed. It covers EuroCup (U), the FIBA Champions League (BCL) and EuroLeague Women (ELW). It is a protocol only: it adds no league, collector or rule.

## Predictions

- Out-of-sample, chronological predictions of the unchanged production model family: `backtest.run` with the model `tahmin.en_iyi_model` picks from earlier seasons for U, and `competition_model.walk_forward` (fixed Ridge) for BCL and ELW.
- Winner market only. A pick is the model's favourite with at least 75% probability.
- Games known to be at a neutral venue are left out, as in [target-picks.md](target-picks.md). Where a source has no usable venue mark, final four games are left out.
- No threshold, weight, feature or model is chosen or changed after seeing results.

## Pass bar

A league passes only if both hold. They are the counts of the pick list extension.

1. All completed seasons together: at least 100 picks, with a 95% Wilson lower bound of at least 70%.
2. The newest completed season (2025-26) and 2026-27 together: at least 20 picks, with a hit rate of at least 70%.

A season the model cannot predict contributes no picks. It is not filled by lowering the model's history minimums. Live ledger results, where a league has them, are reported apart and do not help a league pass.

## Registration

- Rules for newly passed leagues get their own registration time, later than the merge that adds them. No game starting before it is listed or counted under them.
- They have their own stop rule count: looks at 200, 400, ... settled picks of the new rules only, with the constants of the existing stop rule. Picks of the new rules do not enter the count of the existing rules, so those keep their checkpoints.
- The existing registration, rules and recorded looks are not changed.
- The policy supports later registration groups, each with its own registration time, rules, evidence hash and stop rule count ([target-picks.md](target-picks.md)).

## Before a league can be listed

Passing the bar is not enough. Daily use also needs a source that may be collected, a daily collector with start times, a neutral venue gate, and the existing data gate. A change to a file in `PREDICTION_MODULES` starts a new experiment epoch and needs its own decision.

## Result: EuroCup (22 December 2026)

**Passes both counts. It is not in the daily list.** The conditions in the section above are not met.

One run of `backtest.run(['U'], ..., first_test=2009)` on the stored archive (last game 21 October 2026), with the model `en_iyi_model` chooses for each season from earlier seasons.

| Seasons | Picks of at least 75% | 95% Wilson interval | Bar |
|---|---:|---:|---|
| All completed, 2009-10 to 2025-26 | 626/785 (79.7%) | 76.8–82.4% | at least 100 picks, lower bound at least 70%: met |
| 2025-26 and 2026-27 | 50/64 (78.1%) | 66.6–86.5% | at least 20 picks, at least 70%: met |

2026-27 alone has 4/6. The mean stated probability of the completed-season picks is 82.1%, so they won slightly less often than stated.

Limits:

- The archive marks no game as neutral, so neutral finals cannot be identified. Leaving out the last eight games of every season gives 599/751 (79.8%) and 48/61.
- Results after 21 October 2026 were not read.
- The picks had no data gate.
- Picks of at least 80% had been counted from the stored calibration bins after this protocol was fixed and before this run.

EuroLeague Women cannot be tested: the model needs 100 games in the season before a test season, and 2024-25 has 92. The Champions League has no stored archive.
