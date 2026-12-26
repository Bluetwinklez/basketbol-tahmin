# Boxing Day T−30 lineup availability

Research only, 19 fixed fixtures and checksum-identified #299 pregame forecasts. Protocol/first observation committed before second capture: 5e8402f46f9593854719ff43a2ce9c207962551c. All 19 retained; no outcome data used, no updated probabilities or production changes.

| Capture | All 19 | Still pregame (16) | 15:00 UTC group (14) | EN1 15:00 (4) | EN2 15:00 (10) |
|---|---:|---:|---:|---:|---:|
| 13:47 UTC ESPN | 0 | 0 | 0 | 0 | 0 |
| 14:13:51–57 UTC ESPN | 10 | 10 | 10 | 4 | 6 |

At second capture, 3 earlier starts remained outside cutoff, two later matches did not yet expose rosters, and four 15:00 EN2 matches lacked complete two-sided explicit starters: West Ham–Norwich (neither), Stoke–Wrexham (home only), Lincoln–West Brom (neither), Charlton–Southampton (neither). None was removed. The 10 complete matches contain 220 explicitly marked starters, unique within matches and joined to fixed ordered team IDs and kickoff. Missing/one-sided data must retain baseline unchanged; source presence does not establish prediction gain.

Independently, rendered official Premier League pages for all four 15:00 EN1 matches showed Squads only at 13:48:29–34 UTC. At 14:14:18–21 UTC, tab displayed Lineups and two visible formation groups, 11 official player links on each side. The second-official.json is a normalized timestamped browser transcript; names/IDs are not automatically equated with ESPN IDs. No substitutions or anticipated lineup used. Official site [Everton](https://www.premierleague.com/en/match/2645358/everton-vs-sunderland/lineups), [Fulham](https://www.premierleague.com/en/match/2645359/fulham-vs-brighton-and-hove-albion/lineups), [Ipswich](https://www.premierleague.com/en/match/2645361/ipswich-town-vs-brentford/lineups), [Tottenham](https://www.premierleague.com/en/match/2645364/tottenham-hotspur-vs-bournemouth/lineups). EN1 has 4/4 independent availability confirmations at about T−46. Exact cross-provider athlete identity crosswalk and statistically validated lineup feature not established.

All captures observed before the hard 14:30 UTC cutoff for 15:00 matches; no backdating. First and second JSON byte-identically reproduced, hashes first f8f7038e706bafa7578e2f264ddb04d28ac32bbea1bc26164d967a18be48b6bb and second ffbf701ff9973c908947762cf418697c9b47b7d4cf60fe0318e2ccd64f61be71. Official transcript SHA 420b2378c115a33e2cdc0a4925bf27eb70d34fad825e195c6e5fb370707e4712. Measure source availability, not accuracy. Native model and immutable forecasts unchanged.

Exact prereg code: 2 targeted tests passed again with locked dependencies, Ruff passed using repository pyproject.toml. Previous parent cycle full 1,254 tests passed.
