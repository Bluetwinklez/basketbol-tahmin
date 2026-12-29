# Prior-half-time England 1X2 replay, 27 December 2026

Protocol and code registered before first execution at commit `0ce4bf11694111627bc7be89c821825e280c6cf3`; first execution 13:49:08 UTC. Main input `32866124164bb5425083aa0f16ebf4581d033b9b`. OpenFootball public domain [source](https://github.com/openfootball/football.json/tree/d2e7f3a19cc33c927bc094a6206e6251475cfa20); all eight files verify SHA-256. 3,748 exact ID and regulation score matches; 3,504 have half-time scores. Source has date precision only; this is an exploratory historical replay, not a timestamped live model test.

Development 908/937 eligible fixtures, fixed holdout 1,874, 1,831 eligible and 43 identical raw fallback. Same dates and outcomes, no filters, all within-day games read before any update. Feature window five earlier league matches (three valid HT required for each club); 2022-23 warmup, 2023-24 train, 2024-25 and 2025-26 test. Control has baseline log odds and recent FT net/total; challenger adds prior HT net/total/draw rates. Both use fixed matched training rows and ridge strength 25. No test tuning.

| Cohort | Raw correct | Control correct | HT correct | Control Brier → HT | Control log loss → HT |
|---|---:|---:|---:|---:|---:|
| All 1,874 | 885 (47.23%) | 862 (46.00%) | 867 (46.26%) | .628332 → .630848 | 1.043311 → 1.047658 |
| EN1 760 | 384 | 372 | 363 | .612592 → .616595 | 1.021215 → 1.027822 |
| EN2 1,114 | 501 | 490 | 504 | .639070 → .640572 | 1.058386 → 1.061191 |
| 2024-25 937 | 464 | 448 | 447 | .616757 → .620706 | 1.027397 → 1.033496 |
| 2025-26 937 | 421 | 414 | 420 | .639907 → .640991 | 1.059225 → 1.061821 |

Candidate vs matched control accuracy +0.27 pp, date-block 95% interval −0.67 to +1.20 pp. Brier +.002516 [+.000428,+.004741]; log loss +.004347 [+.001041,+.007888] (worse). All three arms missed every one of 502 actual draws. EN2 +14 over control (+3 over raw) does not generalize to EN1, and EN2 probability errors worsen versus raw. **Reject promotion.** Stronger signals are needed, not forced draw decisions or after-the-fact selection. No main ledger or prediction affected.

Independent live scorecard at this pinned main cutoff 11:39 UTC regenerated exactly (Markdown byte match; JSON float tolerance 1e-14): football 268/529 = 50.66%, basket 597/897 = 66.56%; football EN1 36/74, EN2 57/124; BSL 48/64, NBA 68/124. The first registered 19 shadow-stack pairs are 7/19 base vs 5/19 stack, Brier .71801→.72516 and loss 1.16624→1.17349; 53 pending of 72. Registered decision remains at 500 settled, not at this interim count. [Native scorecard](https://github.com/Bluetwinklez/basketbol-tahmin/blob/32866124164bb5425083aa0f16ebf4581d033b9b/docs/kanit/live_scorecard/scorecard.md) and [shadow summary](https://github.com/Bluetwinklez/basketbol-tahmin/blob/32866124164bb5425083aa0f16ebf4581d033b9b/data/football_stack_shadow/latest.md).

Result file SHA-256 `c4a1e0234bc2299668d412c4f09896928f29375e0555be9dc902709ebcd4bf78` exact independent repeat. Row payload SHA-256 `0b32cd2f66fc2960f166a29c52e0eabf96d0f473ceb344c4a3e2f5c29dac06e6`. Two focused synthetic regressions pass, Ruff clean. Reproduce in an isolated research output directory with eight separately downloaded exact source files. No raw source files or actual-place predictions included.

Full pinned locked Python suite: 1,254 passed, 22 warnings in 59.02 s.
