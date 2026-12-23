# Second pick list, 70% to 75%

## Protocol

Fixed on 23 December 2026, before any number per pair was computed. The pooled hit rates of this band were known: 71.8% in earlier seasons, 73.6% in 2025-26 and 73.0% in the live ledger. Nothing here is revised after the results.

**Question.** Which listed pairs can also publish picks between 70% and 75%, on a separate list that is counted apart?

**Pairs.** Every (league, market) pair with a rule in [policy.json](kanit/target_picks/policy.json), the ES1 double chance group included. No other pair is tried.

**Picks.** The model's favourite side of the market with a probability of at least 70% and below 75%, in games where no listed rule is met. Predictions, seasons and exclusions are those of [football-list-extension.md](football-list-extension.md).

**A pair passes only if all hold:**

1. All completed seasons together: at least 100 picks, a hit rate of at least 70%, and a 95% Wilson lower bound of at least 65%.
2. The confirmation season: at least 20 picks and a hit rate of at least 65%. The bar is below 70% because a season has few picks of one pair.
3. On the same games, all completed seasons together, the model's picks win more often than every fixed choice of the market (home, away, draw; 1X, X2, 12; over, under), each with a 95% interval above zero. A double chance pick at 70% to 75% says little if always taking "12" does as well.

Several pairs are tested on seasons already seen, with no correction. The live ledger is reported and decides nothing.

**If pairs pass,** they may be registered as a later group with a start after the first weekly check of the main list. **If none pass,** there is no second list.
