# Complete fixed NBA Christmas pilot — 26 December 2026

The five-game prospective #311 receipt was frozen on Dec 24 at 22:55:03.677638 UTC (raw SHA256 41f4ceed0c31e5034e2481d8f7c74d121ad99931ac0ff18033b063690bccd69b). No input or forecast was changed. The Dec 26 10:43:26 UTC ESPN board and official NBA game pages confirm all five exact ordered IDs, scheduled start, final scores, four regulation periods and terminal minute markers. Earlier four original source captures/timestamps retained. The fifth exact final is Denver 116–108 Golden State, ESPN wallclock 06:03:28 UTC, official NBA 06:04 UTC. All 25 start/period-terminal markers agree within 60 s (max 44 s). Official site independently corroborates minutes, not seconds. The strict #204 second-resolution cohort is unchanged.

| Model / same five finals | Correct | Accuracy | Binary Brier | Log loss |
|---|---:|---:|---:|---:|
| #311 current-history control | 3/5 | 60% | 0.257446 | 0.709347 |
| #311 current-history plus rotation | 3/5 | 60% | 0.266253 | 0.729439 |
| Earliest native forecast (Dec 19; separate coverage preview, not equal input) | 3/5 | 60% | 0.237077 | 0.666892 |

Matched control/candidate accuracy unchanged; probability errors increased (Brier +0.008807, log loss +0.020092). Both top picks identical in all five games. Do not promote rotation on this small prospective cohort. These five are a pilot, not native scorecard improvement.

The native ledger tree is identical between the #323 base bc93be90342a33112d497e1a333228eecf2138c3 and pinned main ec95a876ed269449d346587b559c2b2bed0adc01 (tree 8bc15e711837e21309e0dcf906ccee3047e22673). Native records were checksum verified, exact ID/order/time matched, and all five were frozen Dec 19 before their respective tips. None is yet scored under native _basketball_games; native preview is independent of #279's separate day-before quota and of the matched #311 research forecasts. Native card remains unchanged: basketball 550/827 (66.51%), NBA 62/111, BSL 45/60, football 261/510 (51.18%). No backfill, main write or model change. Native settlement is expected through existing daily pipeline, not implied by this preview.

Final JSON SHA256 93c8af0263d1b23d38e094c280ae19c62f285bd6e3f27535a8baa30122cfbee5. Native preview SHA256 1062c78ba56c9141a67be71a73a386fae2e3c2749faa6ac2091ea3d499255ea6. Both byte-identically reproduced; six verifier tests and Ruff passed with locked dependencies. Previous exact code head 5c0949cc0494521cd603e5423f621ecb989a1a82 hosted Tests and Secret scanning green. This update adds evidence only.
