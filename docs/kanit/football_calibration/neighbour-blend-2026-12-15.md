# Frozen 1X2 cohort: similar-fixture probability blend

Research only. Base `0424b52d752eb5941c27e92f5f1ddcb19667b259`; scorecard cutoff 2026-12-15 02:32:36 UTC. Both arms use the same 429 earliest frozen, scored fixtures. The blend uses no external or post-freeze features. Eligible neighbours are prior fixtures with independently captured results strictly before the target freeze. Tied sides and fixtures with fewer than 30 eligible neighbours fall back unchanged. All fallbacks remain in the denominator.

Convert to favourite/draw/underdog coordinates. Measure distance as the sum of the absolute differences in draw probability and favourite–underdog probability gap. Use at most 40 nearest observations within distance 0.15, and blend their empirical class counts with 40 pseudo-observations from the target's original probabilities. Pool all leagues. This is a fixed specification, not a parameter sweep or independent prospective validation; selection into today's scored ledger limits interpretation.

| Metric | Reference | Neighbour blend |
| --- | ---: | ---: |
| Correct / total | 216/429 | 216/429 |
| Accuracy | 50.35% | 50.35% |
| Brier | 0.611488 | 0.618310 |
| Log Loss | 1.021331 | 1.032597 |
| First-choice draws (112 actual) | 0 | 0 |

288 rows received an adjustment and 141 retained original probabilities. No pick changed. Correct counts were unchanged in every league: DE1 20, EN1 22, EN2 49, ES1 24, FR1 20, IT1 24, NL1 23, PT1 18, TR1 16. The reproducible JSON has probability metrics by league.

```sh
PYTHONPATH=src:. python scripts/evaluate_football_neighbours.py > replay.json
python -m pytest -q tests/test_football_neighbour_replay.py
```

Output SHA-256: `524d399a4418ca915634a48afdcc8d344046a900557c7c4c65d44d62a2445422`. The tests cover strict before-freeze eligibility, mirroring, a neighbour distance limit, and the equal-side fallback. Do not promote: no gain in picks and both probability metrics degraded. No live forecasts, model configuration, data or scorecard changed.
