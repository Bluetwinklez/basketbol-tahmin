# Christmas NBA final pre-first-tip source capture

Independent, pregame evidence only. Pinned main `8877d23c791479950e46a1fdaf26a1712affd183`. The [official 11:45 AM Eastern injury report](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-25_11_45AM.pdf) was actually captured at 16:50:43.054230314 UTC on Dec 25, before the 17:00 UTC first game. Its repeated printed header agrees with publication at 16:45 UTC. The [ESPN schedule response](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261225) was captured at 16:50:48.209544547 UTC: all five games explicitly scheduled, same event IDs, start times, ordered full team names and home/away as the freshly refreshed native fixture file. The five identities also exactly match the frozen #311 research cohort at 31e7bef06ec9c2b81235054b583a8cef4b74c658.

- Earlier official Dec 25 05:45 Eastern PDF captured 10:45:39.742921881 UTC: 37 unique player status rows, 27 Out, 10/10 teams.
- Latest: 37 unique player status rows, 27 Out, 10/10 teams. One status changed, Jordan Clarkson (NYK, SAS@NYK) from Questionable to Available. No new Out, no removed player rows, no other changes. The native 07:00 Eastern archived observation (captured at 12:13 UTC) still lists him Questionable. This is a change in known pretip information, not proof of actual participation or improved prediction.
- The audit compares keyed matchup/team/player rows; absent rows remain unknown, not available. Source PDF and scoreboard hashes, capture/publication clocks and ordered fixture identities are in the JSON receipt; raw source documents remain local.
- No candidate probabilities or original #311 record are altered. Injury inputs remain disabled in the production model. Evaluate the original locked rotation-pair probabilities only after all five independently verified finals; later injury information was not available at their earlier freeze.
- The newly published native daily check and fresh fixture capture removed the prior stale-schedule refusal for the distinct registered #279 day-before experiment. All five remain refused because the first forecast failed its data gate. Isolated real rerun confirmed zero records, zero settled pairs of 650, 15 previously started without record. No backfill or gate change.

## Live scorecard (separate from above)

Native scorecard cutoff Dec 25 14:19:45 UTC. Football 261/509 (51.28%), Brier 0.604415396, log loss 1.010658607; basketball 549/826 (66.46%), Brier 0.207646764, log loss 0.599635147. Previous native cutoff: 259/507 and 544/818. The additional records arise from settlement/coverage, not a model promotion. NBA 62/111 (55.86%), BSL 44/59 (74.58%); KBL 43/78, Japan B1 1/2, B2 1/1. No Christmas NBA result is scored in this audit.

Reproduce with the locally retained two original PDFs and ESPN source capture, pinned native fixture file, declared date, and the recorded capture clocks:

```sh
python scripts/audit_nba_pretip_refresh.py --earlier old.pdf --later new.pdf   --board espn.json --fixtures data/schedules/NBA.json --date 2026-12-25   --earlier-captured 2026-12-25T10:45:39.742921881Z   --later-captured 2026-12-25T16:50:43.054230314Z   --board-captured 2026-12-25T16:50:48.209544547Z
```

Fail closed for pretip clock violations, changed ordered schedule, incomplete or duplicate events, unrelated report rows and conflicting player identity. A missing status is recorded as null. No wagers or production modifications.
