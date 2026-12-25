# Actual later-history observation and a recovered data gap

Registered script and protocol commit `5a369db7bb2dd8203aec4c6d8dc585e7c7b9f4d1`, before the isolated run at 2026-12-25 19:46:44 UTC. Base `c2dc7dda83838efaa4c743f269a336082b4317a4`. Actual scoreboard captures 19:45:16 and 19:45:18 UTC before all matches; all 19 ordered identities and original immutable forecast hashes matched. The unchanged opponent model and native gates were run on the latest archive in a temporary output, never the official ledger. Receipt SHA256 79a6af427de6573f673dc6bb0d0e3608c48996aa1c888ada3c280974b5f4d5ce. The receipt preserves actual later probabilities, times, original/later record hashes, training counts and archive/code hashes; the temporary complete records were not retained. No outcome has been scored.

| League | Fixed cohort | Later record | Refused | Changed top class |
|---|---:|---:|---:|---:|
| EN1 | 7 | 6 | 1 | 0 |
| EN2 | 12 | 12 | 0 | 0 |
| All | 19 | 18 | 1 | 0 |

All 18 paired vectors changed (maximum ~2.57 percentage points). Training cutoff moved from Dec 19–20 to Dec 25; model name stayed football-opponent-v1. Differences may reflect rolling training windows and archive revisions, not model improvement. The missing Aston Villa–Leeds later record was refused for one unresolved past Villa fixture. It remains refused in this frozen comparison, not backfilled. Both #299/#316 receipts stay separately locked. After the final Dec 26 game, compare actual 1X2 accuracy, multiclass Brier and log loss on the exact paired 18 and separately disclose full original cohort and 1/19 missing coverage; never advertise the subset as a full-slate model gain.

## Actual reproduced source defect and candidate repair

The archive identified Chelsea–Aston Villa by Dec 19 ID EN1_5c2b6049f5d5a12a6bab3930; the official league and both clubs confirm the fixture actually started Dec 21 20:00 UTC and ended 0–2 ([league](https://www.premierleague.com/en/match/2645349/chelsea-vs-aston-villa/overview), [Chelsea](https://www.chelseafc.com/en/match/chelsea-vs-aston-villa-english-premier-league-2026-12-21), [Villa](https://www.avfc.co.uk/news/2026/december/21/report-chelsea-0-2-aston-villa)). Current archive row remains unverified. With the default two-day lookback, the stale archive date is no longer selected after the later proper match ends; the licensed supplement cannot find an independent final for the old ID.

Candidate code extends only unresolved historical dates in the last seven days outside the normal window, still requiring all five neighboring publisher pages, exact league/season/ordered club identity and unique final. A failed historical page or duplicate publisher binding cannot block the ordinary current-fixture refresh. Historical errors are explicit and separated. On the pinned archive the extra bounded group contains six fixtures in two leagues, ten distinct day requests (not another full-season crawl).

A real local replay of all five EN1 dates Dec 17–21 recovered exact publisher event 401879202, final on Dec 21. The captured CC BY-SA 4.0 score matrix independently contains the same ordered score; existing licensed collector build and merge accepted exactly one date-corrected final (85,359→85,360 finals, unchanged total rows), with no new native forecast or scorecard edit. Aston Villa–Leeds diagnostic blocking issues changed from one unresolved past fixture to zero in the local preview. The complete preview includes source hashes, actual captures, license provenance, official links and before/after health. No claim that the historical match was predicted or that the 19th later observation was restored; the previously registered missing row remains frozen. Do not retroactively change any frozen record, #261, or production score data. No licensed overlay bytes are proposed for automatic merge here.

Native production card cutoff Dec 25 18:44:34 UTC: football 261/510 = 51.18%, Brier .604787124, log loss 1.011145508; basketball 550/827 = 66.51%, Brier .207461098, log loss .599230199. New coverage only. Native registered #261 reports 60 pairs, zero settled, no decision before 500. No accuracy gain from this draft.
