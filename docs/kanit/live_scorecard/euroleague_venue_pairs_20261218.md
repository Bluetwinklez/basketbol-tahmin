# EuroLeague: six frozen pairs on December 18

Research only. The [#204 match census](https://github.com/Bluetwinklez/basketbol-tahmin/pull/204)
is pinned at `c7713c725b9c247d0b3f4c931627ffec9b16305e` and opened
2026-12-17 04:55:24 UTC, before the December 18 local date of all six
games. The audit does not claim actual wall-clock tips or finishes.
No match in the predeclared EuroLeague December 18 slice was omitted.

The [official fixture and results feed](https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/games)
and six official play-by-play endpoints agree on ordered team IDs and score.
The scores also sum from the four quarters. Both arms use the original
prepublished probabilities. No new forecasts, official production settlements,
scorecard edits, or model promotion.

| EuroLeague | Correct | Brier | Log loss |
|---|---:|---:|---:|
| Frozen reference | 3/6 | 0.231296 | 0.640945 |
| Venue candidate | 3/6 | 0.220976 | 0.619304 |

The candidate did not change any pick. Probability error decreased in
three games and increased in three; this is a small sample, not stable lift.
KBL and NBA results already audited in #216 and #213 are not counted here.
To replay, provide the pinned #204 manifest and the official directory
(`games.json` and `p175.json` through `p180.json`). Source URLs are in
the report. The generated report is separate from the production scorecard.

Pinned inputs: [manifest at the exact #204 head](https://github.com/Bluetwinklez/basketbol-tahmin/blob/c7713c725b9c247d0b3f4c931627ffec9b16305e/docs/kanit/venue_pairs/20261218.json).
Exact-head GitHub checks began on December 17 at 04:55:28 UTC.
Regenerated report SHA-256: `0b72858b2b3d938dfaa43c7ae87facce4236ff0f32661587633d709a6d5b237e`.
