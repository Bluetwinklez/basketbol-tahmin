# Handicap-implied win probability (registration)

Registered 1 January 2027, before any number was computed. Basketball only; football is out of
scope. It changes no forecast, pick list, winner-price market figure or blend, and no file listed in
`PREDICTION_MODULES` (`src/bbtahmin/prospective.py`).

## Purpose

The bulletin often shows no complete winner price for a heavy favourite (it lists 1.00), so those
games have no market comparison. The handicap market stays priced. This block turns the handicap
line into a home win probability so that those games can be compared with the model.

## Formula

- Home win probability = Φ(−home_line / σ). `home_line` is the points added to the home score,
  negative when the home team is the favourite. This sign convention was established before this
  registration on 2,000 fully priced games (both a winner price and a handicap line): in 2,000 of
  2,000 the line was below zero exactly when the home team was the winner-price favourite. That
  check is not stored in this repository.
- σ is the model's margin standard deviation for the game. Frozen forecasts store no σ, but every
  model writes `fark_80 = fark ± norm.ppf(0.9)·σ`, so σ = (upper − lower) / (2·norm.ppf(0.9)). This
  amendment was made before any result was computed. A game is left out, and counted, when
  `fark_80` is missing, its midpoint differs from `fark` by more than 0.1 points (rounding), or its
  width is not positive.
- Line: the latest main handicap line captured strictly before tip-off, matched as in
  `src/bbtahmin/market_join.py` (same league, both teams in order, start times within 15 minutes).
  The collector keeps only the full-game handicap market; the line is taken exactly as it stored
  it (the first entry when several exist), never chosen by outcome. Games without an eligible line
  are counted by reason.

## Gate of 200 games

Under 200 games the scorecard shows only the count and "waiting for 200 games": no accuracy, Brier
or log loss. From 200 games it shows accuracy, Brier and log loss for the handicap probability and
for the model on the same games.

## Adoption rule

The handicap probability is displayed next to the model only if its log loss is below the model's
on those games and the paired 95% interval of the log loss difference, from 10,000 resamples of
match dates (seed 20261222), excludes zero. Otherwise it stays a separate block.
