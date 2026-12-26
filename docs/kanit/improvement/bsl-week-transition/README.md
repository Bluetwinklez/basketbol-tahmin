# Türkiye BSL: fixture coverage between regular-season rounds

The [December 8 scheduled data refresh](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/48135981638) successfully updated the BSL standings but retained eight already-ended round-10 fixtures. The beIN default page's embedded metadata still selected week 10, and no future BSL fixture was eligible. Standings round and fixture round do not need to advance together.

After every tip in the default board has elapsed, use the provider's advertised immediate next regular-season round for the same stage. Discover season and round IDs from the validated page rather than hardcoding the 2026/27 IDs. Read one adjacent public fixture response and require the expected league, round, stage, exact standings team coverage, no duplicate or reused IDs, and at least one verified future tip. Keep the stable ID registry. An invalid, truncated or unsuccessful next-week response does not replace the previous fixture, archive, standings or ID registry. The refresh keeps its distinct transport/data error categories. Do not fetch across playoff/season boundaries or chase arbitrary rounds during live refresh.

## December 8 live control

- Default page embedded round 10: 8 elapsed rows, **0 upcoming**.
- [beIN round 11](https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=11&st=0): **8 scheduled**, IDs 1518195–1518202. The [December 8 TBF bulletin](https://www.tbf.org.tr/res/Dosya/Hakem%20G%C3%B6revlendirme%20B%C3%BClteni%202627-15.pdf#page=1) corroborates the ordered pairings and all 8 times. First tip is Çayırova–Petkim, December 11 19:00 İstanbul / 16:00 UTC. Last is Beşiktaş–Denizli, December 13 18:00 İstanbul / 15:00 UTC.
- The regular-season result archive and standings retain their existing semantics. A day-only score must not settle an exact-time forecast. Existing shadow/live ledgers, original data and production-model code are not modified.

This is measured fixture coverage, not evidence of better winner prediction. The production default and forecast records are unchanged by this draft.

An isolated December 8 22:49 UTC run of `daily.refresh(['TR_BSL'])` and `daily.source_facts('TR_BSL')` reached the public pages, returned all eight scheduled IDs and no source error, and kept the 4,135 archived finals and 16 rows in each of the three standings tables. No repository data files were written or committed.
