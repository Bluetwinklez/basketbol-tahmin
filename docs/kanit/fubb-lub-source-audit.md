# FUBB LUB: 2026–27 source feasibility (research only)

On 2026-12-15 at 16:45:52 UTC the [FUBB calendar](https://www.fubb.org.uy/calendario) displayed Liga Uruguaya de Basquetbol 2026/2027 and configured its public calendar widget with competition ID `48785` (website selector ID `280` is a different namespace).

- [Calendar JSON](https://gapi.pixeles.club/ligas/fubb/api/bq/matchesnew?competitionId=48785): 71 distinct match IDs, 12 teams, 62 completed games and nine scheduled games. Local day index exactly matched the flat list. SHA-256 `5efddef69660851f03d8b198e0bda4fd37834e153cc832c01f3942c843bd39e8`.
- [Standings JSON](https://gapi.pixeles.club/ligas/fubb/api/bq/standings?competitionId=48785): played, wins, losses, points for and points against agreed for all 12 teams. This is an internal cross-check, not an independent second publisher. SHA-256 `5e55f6178c8194749b15ce26bbbfc73884c54c99f9fbec80e81274f382b39e98`.
- [FUBB match 2919718](https://www.fubb.org.uy/partido/2919718) embeds the same Genius match ID. Urunday Universitario (21051) hosts Hebraica y Macabi (2454) on Dec 17 at 19:15 Montevideo / 22:15 UTC / Dec 18 at 01:15 Istanbul. Status was scheduled with no scores. [Enelaro record 1723](https://enelaro.com.uy/partido/urunday-universitario-vs-hebraica-macabi-17-12-2026-1723) independently locates the event but credits FUBB as a source. The opposite-venue Oct 24 local match (2919665, 80–77) is not the same event.

## Reproduce on a saved pair of payloads

```sh
python scripts/audit_fubb_lub_source.py calendar.json standings.json \
    --captured-at 2026-12-15T16:45:52.605255+00:00
```

Use the actual capture time for new downloads. On the inspected pair, the offline check passed, and nine mutated inputs were rejected: duplicate ID, clock mismatch, missing score, scored schedule placeholder, incomplete final, winner mismatch, incomplete day index, foreign phase and standings mismatch. The script is intentionally only a strict completed/scheduled snapshot diagnostic for this competition; a live game, anomalous final or reschedule requires audit rather than silent substitution.

## Limits before any model rollout

This snapshot covers one season phase; it does not establish earlier-season coverage, exact result publication times or permission to redistribute raw payloads. Ordered competitors for this match match the home/away listing; do not infer neutral venues or all historical home designations from that alone. Do not treat scheduled kickoff plus duration as a trusted final timestamp, or use the present standings as historical training features. Verify historical scope and permitted use, conduct a chronological replay without leaking outcomes, and freeze a prospective holdout before assessing model accuracy. No data, prediction or scorecard is updated by this diagnostic.
