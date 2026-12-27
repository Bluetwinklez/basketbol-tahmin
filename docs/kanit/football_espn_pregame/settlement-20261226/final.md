# Final fixed 19-match Boxing Day cohort

All 19 regulation finals independently corroborated, with original IDs, ordered teams and kickoff times. Newcastle–Manchester City ended 1–2 FT (official Premier League [match report](https://www.premierleague.com/en/match/2645363/newcastle-united-vs-manchester-city/overview) and [FT listing](https://www.premierleague.com/en/matches/premier-league/2026-27)). Original 18 extracts preserved. Fresh ESPN boards captured at 2026-12-27T01:44:16Z and 2026-12-27T01:44:20Z. All input receipts pinned by the prior verifier; final output reproduced byte-for-byte. No forecasts changed. No exclusions from the primary cohort.

| League / variant | Hits / n | Accuracy | Brier | Log loss | Actual draws / picked / hit |
|---|---:|---:|---:|---:|---:|
| EN1 / early_blend | 4/7 | 57.14% | 0.662098 | 1.086323 | 2/0/0 |
| EN1 / early_market | 4/7 | 57.14% | 0.665716 | 1.089689 | 2/0/0 |
| EN1 / common: later_history | 3/6 | 50.00% | 0.689082 | 1.129316 | 2/0/0 |
| EN1 / common: reference | 3/6 | 50.00% | 0.685719 | 1.124465 | 2/0/0 |
| EN1 / later_blend | 4/7 | 57.14% | 0.662364 | 1.087109 | 2/0/0 |
| EN1 / later_market | 4/7 | 57.14% | 0.665939 | 1.090478 | 2/0/0 |
| EN1 / reference | 4/7 | 57.14% | 0.661592 | 1.089657 | 2/0/0 |
| EN2 / early_blend | 2/12 | 16.67% | 0.785482 | 1.250326 | 6/0/0 |
| EN2 / early_market | 2/12 | 16.67% | 0.789705 | 1.255407 | 6/0/0 |
| EN2 / common: later_history | 3/12 | 25.00% | 0.755671 | 1.217394 | 6/0/0 |
| EN2 / common: reference | 3/12 | 25.00% | 0.750916 | 1.210913 | 6/0/0 |
| EN2 / later_blend | 2/12 | 16.67% | 0.785564 | 1.249979 | 6/0/0 |
| EN2 / later_market | 2/12 | 16.67% | 0.789793 | 1.255023 | 6/0/0 |
| EN2 / reference | 3/12 | 25.00% | 0.750916 | 1.210913 | 6/0/0 |
| all / early_blend | 6/19 | 31.58% | 0.740025 | 1.189904 | 8/0/0 |
| all / early_market | 6/19 | 31.58% | 0.744025 | 1.194353 | 8/0/0 |
| all / common: later_history | 6/18 | 33.33% | 0.733475 | 1.188035 | 8/0/0 |
| all / common: reference | 6/18 | 33.33% | 0.729184 | 1.182097 | 8/0/0 |
| all / later_blend | 6/19 | 31.58% | 0.740175 | 1.189974 | 8/0/0 |
| all / later_market | 6/19 | 31.58% | 0.744162 | 1.194401 | 8/0/0 |
| all / reference | 7/19 | 36.84% | 0.718007 | 1.166239 | 8/0/0 |

Both fixed market snapshots and blends lost one correct pick relative to the original (7/19 vs 6/19); both probability metrics deteriorated. All eight actual draws were missed. Updated history had identical accuracy on the common 18 (6/18) and worsened both probability metrics; Villa–Leeds remains explicitly unavailable, not excluded from the primary 19. Different input times are not a model improvement. No candidate promoted. Research cohort, not an addition to the native scorecard. Not wagering advice.

SHA256:
- final.json: `cce97309d0c337f95b00ed131d68f4e370838a505483d8895884b637fe48b794`
- official.json: `2c75fb87bcb0075150a3be6145b532cd9dea9c1b8f44a1438fa7dc15e1058c48`
- official-newcastle-final.txt: `62952db91154e2ccf90baa3c241ae052fc5ed057b09a75b1f8b43da5707d58c1`
- eng.1.json: `00317cb21338d6996ae0930597db8f281f03bb4454cae393483eee5a9965a107`
- eng.2.json: `d075cb06a7d82c10610a31c67ac8518f309367b672e2984e930cb8061f00f8ea`
