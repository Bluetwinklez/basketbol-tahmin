# Home-side bias on frozen basketball forecasts

Research only. Baseline main `215f860ba2b0082315af4b126465aa81c4a2684c`; ledger cutoff 2026-12-16 02:36:19.407035 UTC. The original and challenger score the same 576 games. Use the official scorecard's checksum-verified forecasts and saved finals. The feature is the nominal home side, not physical venue and not a claim about home-court causality.

Pool strictly earlier final captures by league, requiring 20 and excluding the target event. Divide realized by expected counts for the two sides, adding 10 to each realized and expected count, multiply the target's original two probabilities by their respective factors and renormalize. Expected counts sum the older frozen forecasts only. There is no training on the target or on later finals. All 261 fallbacks remain in the denominator. One fixed setup, no parameter sweep.

| League | Games | Active | Correct ref → candidate |
| --- | ---: | ---: | ---: |
| All | 576 | 315 | 389 → 393 |
| ABA | 56 | 27 | 40 → 41 |
| ARG_LNB | 65 | 33 | 40 → 40 |
| EuroLeague | 99 | 71 | 60 → 63 |
| ECW | 98 | 48 | 84 → 84 |
| FEC | 128 | 98 | 93 → 94 |
| KBL | 61 | 31 | 33 → 32 |
| NBA | 39 | 0 | 21 → 21 |
| UKR | 30 | 7 | 18 → 18 |

All: 67.53% → 68.23%; Brier 0.200161 → 0.199885; log loss 0.579978 → 0.579196. 16 picks flipped. The paired UTC freeze-day bootstrap interval (2,000 draws, fixed seed) for accuracy difference is −0.48 to +2.32 percentage points. KBL accuracy and both probability metrics worsened. Sparse NBA and absent scored BSL cannot validate either. Do not deploy. Follow-up must use new games and record both predictions before tip, with all fallbacks retained and no tuning or league selection based on this result.

```sh
PYTHONPATH=src:. python scripts/evaluate_basketball_venue_bias.py > replay.json
PYTHONPATH=src:. python -m pytest -q tests/test_basketball_venue_bias.py
```

JSON SHA-256 `6208602c0662775c86bb3c0776c8c2014cd61fa5afb4102a10019e9a3c6f8d0b`. Ruff and 662 locked local Python tests passed. No scorecard, forecast, source data, or deployed model changed.
