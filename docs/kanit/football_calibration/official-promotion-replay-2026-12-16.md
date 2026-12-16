# Official promotion status: frozen 1X2 replay

Research only. Baseline main `215f860ba2b0082315af4b126465aa81c4a2684c`; scorecard cutoff 2026-12-16 02:37:00 UTC. Source membership was public before the start of 2026/27: [Premier League](https://www.premierleague.com/en/news/4673099/the-202627-premier-league-season-officially-starts), [LFP automatic promotions](https://ligue1.com/fr/articles/l1_article_5106-) and [play-off result](https://ligue1.com/en/articles/l1_article_5197-nice-beat-saint-etienne-to-retain-top-flight-status), [TFF ratification](https://www.tff.org/default.aspx?ftxtID=50679&pageID=687). Eight promoted clubs across EN1, FR1 and TR1; match using exact frozen fixture club keys and season after each conservative source date.

Candidate is restricted to fixtures with exactly one promoted side. In promoted-win/draw/established-win coordinates, compare earlier realized counts to earlier model-expected counts, adding 10 to each class in both vectors. Multiply target probabilities by the respective ratios and normalize. Require 12 prior final observations with the independent receipt strictly earlier than the original target freeze. Unavailable, out-of-scope and both-promoted fixtures fall back unchanged, with the full 429-match denominator preserved. Tags do not depend on current standings or results.

| Cohort | Correct ref → candidate | Active | Brier ref → candidate | Log loss ref → candidate |
| --- | ---: | ---: | ---: | ---: |
| All | 216/429 → 216/429 | 6 | 0.611488 → 0.611683 | 1.021331 → 1.021483 |
| EN1 | 22/52 → 22/52 | 1 | 0.655481 → 0.656097 | 1.083275 → 1.083979 |
| FR1 | 20/40 → 20/40 | 3 | 0.624975 → 0.624843 | 1.036429 → 1.035238 |
| TR1 | 16/26 → 16/26 | 2 | 0.511393 → 0.513584 | 0.880636 → 0.883560 |
| Exactly one promoted | 14/26 → 14/26 | 6 | 0.601939 → 0.605158 | 1.005184 → 1.007685 |

No pick flips, no first-choice draws (112 actual draws throughout the scorecard). Reject this correction: overall errors increased and low activation makes the test weak evidence about promotion as a feature. No tuning after replay and no production change. A broader same-protocol prospective cohort or a rights-cleared earlier-season archive would be needed to test strength transfer itself.

```sh
PYTHONPATH=src:. python scripts/evaluate_football_promotion.py > replay.json
PYTHONPATH=src:. python -m pytest -q tests/test_football_promotion_replay.py
```

Sorted JSON SHA-256: `68605da9c0c62718f12a27b672ebaa0e074b8164c3bc8d9165138e6725a4c71f`. Ruff and all 662 locked Python tests passed locally.
