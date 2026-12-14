# Süper Lig Friday lineup history, captured before the target matches

The 18 December 2026 cohort is unchanged: TFF **317920** (Kasımpaşa–Fenerbahçe)
and **317922** (Amed–Göztepe), both scheduled 17:00 UTC. Both source pages
were scoreless at enrollment on 14 December. The cutoff is strictly
before 16:30 UTC on 18 December. No target starting XI is asserted here.

The TFF [round 13](https://www.tff.org/Default.aspx?hafta=13&pageId=198),
[round 14](https://www.tff.org/Default.aspx?hafta=14&pageId=198) and
[round 15](https://www.tff.org/Default.aspx?hafta=15&pageId=198) boards
identify the previous three completed league games for each side. The
[receipt](tr1-friday-lineup-priors.json) records the direct match URLs,
capture times and response digests. Eleven unique federation starter IDs
were read for all 12 team-match histories across 11 unique past matches.
Only aggregate figures are reproduced.

| Team | Started all three | Latest XI vs previous | Latest XI vs oldest |
|---|---:|---:|---:|
| Kasımpaşa | 5/11 | 8/11 | 7/11 |
| Fenerbahçe | 8/11 | 8/11 | 8/11 |
| Amed | 6/11 | 8/11 | 8/11 |
| Göztepe | 8/11 | 9/11 | 8/11 |

These are archived lineups from games played before enrollment, not archived
copies from before those older games started. They are only candidate
features for the two upcoming matches, not player ratings, injury evidence,
or an accuracy result. Compare each target XI only after the separate, direct
T−30 validation. Keep the baseline unchanged if either side is not confirmed
in time. Do not train or score a model on these two rows.

Recompute from private response and completion-time files with
`python scripts/audit_tr1_friday_priors.py PRIVATE_EVIDENCE_DIRECTORY`.
The offline parser does not independently prove the recorded time or HTTP
response identity. Do not publish the raw source pages or starter IDs.
