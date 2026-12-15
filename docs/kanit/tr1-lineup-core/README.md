# Does a three-match core identify the next Süper Lig starting XI?

Archived comparison, not a prospective prediction. All 36 official TFF
match sheets were matched to [round 12](https://www.tff.org/Default.aspx?hafta=12&pageId=198),
[round 13](https://www.tff.org/Default.aspx?hafta=13&pageId=198),
[round 14](https://www.tff.org/Default.aspx?hafta=14&pageId=198) and
[round 15](https://www.tff.org/Default.aspx?hafta=15&pageId=198). Each of
the 18 clubs appeared once per round and yielded 11 distinct starter IDs.
Round 15 is held out from selection. Scoring uses only its starting XI,
never its result. The source pages were retrieved after the round and do
not establish pre-match publication at that time.

Baseline repeats the most recent XI. The candidate ranks each player by
appearances in the three previous XIs, then favours the more recent starts
and uses stable numeric ID only for remaining ties. It selects exactly 11.

| Same 18 club lineups | Correct starter slots |
|---|---:|
| Repeat the latest XI | 155/198 (78.28%) |
| Three-match frequency | 147/198 (74.24%) |

The challenger replaced 18 slots, improved one club, tied 11 and worsened
six. Do not choose it over the latest-XI baseline for this small archived
sample. This is a player-slot count, not league match winner accuracy.
The December 18 pre-match availability test, production forecasts and
scorecard are unchanged. Actual starter IDs and original HTML stay private.

The [receipt](round-15.json) contains team aggregates and source hashes.
Recompute from privately retained `w12.html`–`w15.html` boards and
match-ID HTML files:

```sh
python scripts/replay_tr1_lineup_core.py PRIVATE_EVIDENCE_DIRECTORY
```
