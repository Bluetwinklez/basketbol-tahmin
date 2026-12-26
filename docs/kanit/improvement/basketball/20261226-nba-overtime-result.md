# NBA lagged overtime workload test — 26 December 2026

Protocol committed before calculation: 3fa427163f5dc9bc8a1fd1746677d362430fa1c8. Existing archive exact game identity, same UTC date and overtime flag concordance; 41,188/41,617 known periods, 2,402 known overtime games; 429 missing/conflicting context rows. Extra periods are approximate schedule workload, not actual fatigue. Fixed 3,962 holdouts; known 3,883, exact baseline fallback 79. Same base model/input for both arms, chronological prior-season fitting, no target/same-day result.

| Cohort | n | Known | Control correct | Candidate correct | Binary Brier control→candidate | Log loss control→candidate |
|---|---:|---:|---:|---:|---:|---:|
| All | 3962 | 3883 | 2660 | 2654 | 0.209472 → 0.209420 | 0.606377 → 0.606246 |
| 2023-24 | 1319 | 1293 | 873 | 876 | 0.211361 → 0.211247 | 0.610126 → 0.609855 |
| 2024-25 | 1321 | 1295 | 885 | 878 | 0.210043 → 0.209969 | 0.606979 → 0.606761 |
| 2025-26 | 1322 | 1295 | 902 | 900 | 0.207018 → 0.207050 | 0.602034 → 0.602130 |

Accuracy 67.14% → 66.99% (−6 correct; paired day-block interval −0.405 to +0.099 pp). Brier and log loss slightly improved overall, but both intervals cross zero and final-season probability metrics worsened. 26 changed top classes. Reject promotion. No model, forecasts, scorecard or production settings changed.

Result SHA256 99dab5f5019686ac28c5f79192c6596d3a96c8a809fb66a5a5be1707566f6f83; row SHA256 da243d2e5ce4517048e6a9d80e9b9cf458cdd7d49b2509473b081e608920bf8e.

## Day-before registered cohort operational status (separate)
Pinned main ab1b226701a2250021ec31aed82229195e28de24, 13:42 UTC report: 0/650 settled, 20 started without record, latest 8 refused because original first forecasts failed historical data gate. Earliest checksum-verified first forecasts after the 16:55 UTC cutoff: 30/54 now pass selection gate, 24 fail. The earliest previously eligible first record is 401910211, tip Dec30 00:00 UTC, frozen Dec23 00:34:57 UTC; earliest possible later window Dec29 00:00 UTC. Later forecast gate/fixture freshness still must pass; this is not a recorded pair or promotion. No backfill, no changes to registration.

Day-before gate inventory SHA256 849f633320ee89e8c74eb843c2fca5646280468039670b4457b439fa57af3840. The baseline archive's ordinary NBA table still has only three 2026–27 rows; separate fresh-history model path is what the newer first records use. Do not interpret the 30 eligible first records as a 30-pair result.
Pinned separate NBA overlay contains 455 finals (Oct 21 23:00 UTC through Dec 26 03:30 UTC), unlike the ordinary three-row 2026–27 archive. Existing runtime-history load uses this overlay; no source changes in this experiment.
Exact replay matched byte-for-byte; 1,254 locked tests (22 warnings), 2 targeted regressions and Ruff passed.
