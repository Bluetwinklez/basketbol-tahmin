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

## Results

One run on 23 December 2026, after the protocol was committed. Code: `scripts/evaluate_second_list.py`. Numbers: [result.json](kanit/second_list/result.json).

**3 of 27 pairs passed: E (EuroLeague) winner, NBA winner and IT1 double chance.** Together, one pick per game: 74.3% [69.7%, 78.4%] (381) in 2025-26 and 72.4% [70.9%, 73.9%] (3253) in earlier seasons.

"Count bar" is condition 1, "Season bar" condition 2 and "Fixed choices" condition 3. The closest fixed choice is the one with the lowest interval bound.

| League | Market | All completed (95% Wilson, picks) | Confirmation season | Live | Closest fixed choice: gain (95%) | Count bar | Season bar | Fixed choices | Passed |
|---|---|---|---:|---:|---|---|---|---|---|
| ABA | Winner | 70.5% [65.0%, 75.5%] (288) | 26/36 (72.2%) | 6/8 | home: +11.8 pp [+6.0, +17.6] | no | yes | yes | no |
| ARG_LNB | Winner | 70.8% [61.1%, 79.0%] (96) | 34/48 (70.8%) | 8/9 | home: +3.1 pp [-5.0, +11.2] | no | yes | no | no |
| BR1 | Double chance | 72.8% [69.8%, 75.7%] (895) | 120/162 (74.1%) | — | 1X: +3.1 pp [-1.3, +7.5] | yes | yes | no | no |
| DE1 | 1X2 | — | — | — | — | no | no | no | no |
| DE1 | Double chance | 72.8% [69.9%, 75.5%] (959) | 44/56 (78.6%) | 2/2 | 1X: +4.2 pp [-0.4, +8.8] | yes | yes | no | no |
| E | Winner | 72.6% [68.7%, 76.2%] (544) | 39/54 (72.2%) | 11/18 | home: +9.2 pp [+5.7, +12.6] | yes | yes | yes | **yes** |
| ECW | Winner | 82.8% [65.5%, 92.4%] (29) | 24/29 (82.8%) | 3/4 | home: +31.0 pp [+6.2, +52.9] | no | yes | yes | no |
| EN1 | Double chance | 72.4% [70.2%, 74.4%] (1780) | 80/114 (70.2%) | 13/22 | 12: -0.6 pp [-1.7, +0.6] | yes | yes | no | no |
| EN2 | Double chance | 71.6% [70.0%, 73.1%] (3415) | 247/332 (74.4%) | 23/33 | 12: -0.2 pp [-1.2, +0.8] | yes | yes | no | no |
| ES1 | 1X2 | — | — | — | — | no | no | no | no |
| ES1 | Over/under 2.5 | 71.7% [59.2%, 81.5%] (60) | 4/4 (100.0%) | 0/1 | under: +0.0 pp [+0.0, +0.0] | no | no | no | no |
| ES1 | Double chance | 70.5% [68.4%, 72.6%] (1814) | 105/155 (67.7%) | 11/16 | 12: +0.9 pp [-0.7, +2.6] | yes | yes | no | no |
| FEC | Winner | 70.8% [50.8%, 85.1%] (24) | 17/24 (70.8%) | 9/11 | home: +16.7 pp [-16.7, +50.0] | no | yes | no | no |
| FR1 | 1X2 | — | — | — | — | no | no | no | no |
| FR1 | Double chance | 71.1% [68.8%, 73.4%] (1511) | 51/73 (69.9%) | 7/8 | 12: -0.4 pp [-2.1, +1.3] | yes | yes | no | no |
| IT1 | 1X2 | — | — | — | — | no | no | no | no |
| IT1 | Double chance | 72.1% [69.9%, 74.3%] (1587) | 118/166 (71.1%) | 12/16 | 12: +1.4 pp [+0.2, +2.6] | yes | yes | yes | **yes** |
| JP_B1 | Winner | 70.3% [64.7%, 75.3%] (286) | 77/109 (70.6%) | — | away: +17.5 pp [+8.6, +26.2] | no | yes | yes | no |
| JP_B2 | Winner | 69.7% [61.7%, 76.7%] (142) | 39/56 (69.6%) | — | home: +13.4 pp [+4.3, +22.6] | no | yes | yes | no |
| NBA | Winner | 73.1% [70.8%, 75.3%] (1503) | 126/161 (78.3%) | — | home: +13.6 pp [+11.1, +16.3] | yes | yes | yes | **yes** |
| NL1 | 1X2 | — | — | — | — | no | no | no | no |
| NL1 | Double chance | 68.7% [63.7%, 73.3%] (355) | 34/44 (77.3%) | — | 1X: +2.5 pp [-5.7, +10.5] | no | yes | no | no |
| NL1 | Over/under 2.5 | — | — | — | — | no | no | no | no |
| PT1 | Double chance | 71.4% [68.4%, 74.3%] (906) | 68/101 (67.3%) | 13/18 | 12: +0.8 pp [-1.4, +3.0] | yes | yes | no | no |
| TR1 | Double chance | 69.3% [65.4%, 73.0%] (567) | 16/22 (72.7%) | 6/7 | 1X: +0.5 pp [-6.1, +7.0] | no | yes | no | no |
| TR_BSL | Winner | 73.4% [68.8%, 77.5%] (398) | 21/33 (63.6%) | 7/8 | home: +14.3 pp [+8.2, +20.4] | yes | no | yes | no |
| UKR | Winner | 71.1% [63.2%, 77.9%] (142) | 19/21 (90.5%) | 4/4 | away: +21.8 pp [+9.4, +34.3] | no | yes | yes | no |

- **Most double chance pairs add nothing in this band.** Eight of the ten pass the count and season bars, but seven of those do not clearly beat a fixed choice on the same games. In EN1, EN2, FR1 and NL1 always picking "12" does slightly better than the model.
- **IT1 passes by a small margin.** The gain over always "12" is 1.4 points, with a lower bound of 0.2, and with ten such pairs tested, one can clear zero by chance. It is the weakest of the three.
- **Live results do not support or refute it.** E has 11 of 18, IT1 12 of 16 and NBA none.
- **The list is smaller than planned.** The plan expected about 60% more picks from every listed pair; these three gave 381 picks in 2025-26.

## Registration

Registered as a later group for games from 8 January 2027 00:00 UTC on, after the first weekly check of the main list. No earlier game is listed or counted.

- **Band.** `maximum_probability` in [policy.json](kanit/target_picks/policy.json) keeps the group below 75%. The code refuses a value that differs from the evidence.
- **Existing rules keep priority,** so existing picks, counts and looks do not change.
- **Counted apart,** in its own section of the list with its own total, probability band and looks.
- **Stop rule.** A look at every 200 settled picks. A rule with at least 30 picks stops when the upper end of its 95% interval is below 70%. The constants are those of the main list, except for the 70%.

The entry was written by `scripts/evaluate_second_list.py register`.
