# Model-market blend comparison (registration)

Registered 22 December 2026, before the first counted game. It reads one question: does a fixed
blend of the model and the bulletin price have lower log loss than the model alone? It changes no
published forecast, pick or default, and it is not betting advice.

## Fixed in advance

- Games: settled scorecard games starting at or after 2026-12-24T00:00:00Z, using the earliest
  frozen forecast of each game.
- Price: the latest archived Iddaa bulletin price captured strictly before the start, matched as in
  `src/bbtahmin/market_join.py` and de-margined by normalising reciprocal decimal odds. It is often
  captured after the forecast was recorded. That is allowed, so the price may know more than the
  model did. The number of such games is stated. It is not a closing price. Odds stored in a
  forecast are not used.
- Blend: 10% model and 90% market (`market_join.fixed_blend`). The weight is not tuned.
- Primary read: one per sport, at 500 settled priced games, ordered by start, league and event ID.
  Basketball and football are never pooled.
- Measure: log loss of the blend minus log loss of the model on the same games, with a 95% bootstrap
  interval that resamples UTC start dates (4,000 samples, seed 20261222).
- Pass: the whole interval is below zero. Anything else is not passed. A pass is not a decision to
  publish the blend.

Until the primary read, every number is descriptive. The read is written once to
`data/market_comparison/<sport>/primary_read.json` and never recomputed; later totals are
descriptive.

## Limits

- Games without a matched price are left out, so the result covers only listed games. The bulletin
  shows some heavy favourites at 1.00, and those games have no price.
- Team names, the matching rules or the leagues the bulletin lists may change which games are
  priced. The report counts the reasons per league.
- The weight was measured on NBA closing odds only.

## Running

`python -m scripts.run_market_comparison` writes `latest.json` and `latest.md` under
`data/market_comparison`. The sports-data workflow runs it after the other reports.
