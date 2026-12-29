# BSL round 13: source verification and component comparison

Pinned main 020f787b098718e0b4f5400639729d777673b791, native cutoff 26 Dec 13:41 UTC. [Federation round 13 fixtures and table](https://www.tbf.org.tr/ligler/bsl-2026-2027) rendered at 22:46:26.183 UTC: 8 exact ordered fixtures, 5 finals, 3 pending. All 16 teams' played/won/lost/points match the current beIN standings; all 5 final scores and exact starts match the beIN round-13 board and beIN standings results. Normalized federation facts and raw source SHA256s recorded; publisher raw HTML remains local. No changes to production or the older approval-gated proofs.

| Cohort | Original Elo | Score component | Logistic component | Ensemble |
|---|---:|---:|---:|---:|
| Native 61 | 46/61 (75.41%) | 46/61 | 45/61 | 45/61 |
| Round 13 completed five | 4/5 | 5/5 | 5/5 | 5/5 |
| Three missing native finals only | 2/3 | 3/3 | 3/3 | 3/3 |
| Native + three (preview only) | 48/64 (75.00%) | 49/64 (76.56%) | 48/64 | 48/64 |

Native 61 Brier/LogLoss: Elo .188557/.561931; score .179145/.539247; logistic .175903/.529974; ensemble .179785/.540896. Round 13 completed 5: Elo .101480/.370130; score .083065/.315727; logistic .071406/.281246; ensemble .083971/.321320. The five include two already scored, never add them twice. Three missing matches: Galatasaray 87–75 Türk Telekom (reference missed), Beşiktaş 101–87 Körfez (hit), Çayırova 87–93 Efes (hit). A coverage-only native preview would be 573/861 basketball and 48/64 BSL. No live model uplift, no new fill-in forecast, no production changes. Results are descriptive and post-outcome, not proof for promotion.

Next prospectively fixed cohort: remaining 3 round-13 plus every fixture in rounds 14–17 (35 total). Three existing round-13 frozen checksums stored in protocol.json; register other exact fixtures before their start using the original earliest checksum-verified pretip record. Keep missing/postponed fixtures in denominator inventory, never silently replace or backfill. Run fixed model component comparison only when all 35 eligible settled, retain separate coverage; no policy promotion on this small cohort alone. 
