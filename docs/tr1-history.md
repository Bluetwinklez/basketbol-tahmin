# TR1: do the added 2025-26 scores improve 2026-27 forecasts?

## Protocol

Committed on 22 December 2026, before any log loss or hit of this comparison was computed. One run. It changes no archive, model, rule or frozen forecast.

**Arms.** Each scored TR1 game of 2026-27 is forecast twice by the unchanged production football model (`football.challenger.fit`, default variant), refitted at the start of every month:

- stored: the history as `football.data.load()` gives it today;
- added: the same plus the 207 scores of [scores.json](kanit/tr1_archive/scores.json) ([source and limits](tr1-archive.md)), joined in memory only.

As in [target-picks.md](target-picks.md), a forecast with history issues is left out, because production refuses it. The separate current-season history health gate of the daily run is not applied.

**Games, counted before any result** ([counts.json](kanit/tr1_history/counts.json); only history issues were read, not the targets' outcomes):

| Scored 2026-27 games, 14 August to 19 December | 138 |
|---|---:|
| Both arms can forecast (the comparison) | 88, on 44 match dates |
| Added arm only (reported apart) | 19 |
| Stored arm only | 0 |
| Neither | 31 |

**Leakage.** A forecast uses only history dated before the first day of its month, which is on or before the game's date. The script stops if the latest history row of a model is not before that day, or if any added score is not dated before the first forecast game. The added dates are OpenFootball calendar dates: a game moved late in 2025-26 may carry its old date, but that season ended before the first target game. Publication times are unknown, so this is retrospective.

**Bar.** Both must hold on the games of both arms:

1. The 95% interval of the mean paired 1X2 log loss difference (added minus stored), resampling match dates 10,000 times with seed 20261222, lies wholly below zero.
2. The hit rate of double chance picks with at least 75% probability is not lower with the added scores. Each arm picks its own games. No picks in an arm means not met.

Also reported: 1X2 hits, double chance picks and always "12" on the same games. No other threshold, subset or model is tried.

**Low power.** 88 games on 44 dates can show only a large, consistent change. The stored history already holds the current season's results from the second month on, and the added games lose weight with age. A missed bar does not show that the scores are useless. Double chance has fewer picks still, so one game moves a rate by several points. The 2026-27 outcomes have been seen in earlier work (live ledger), and the gap in the history was known.
