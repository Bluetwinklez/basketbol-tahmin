# EuroLeague: reject a truncated official season board before persisting it

In the [official E2026 board](https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/games)
captured on 2026-12-10 at approximately 13:44 UTC, there were 380 rows
with integer `total=380`: 230 confirmed future fixtures and 150 finals.
The confirmed December 10 slate included Fenerbahçe–Anadolu Efes.
Raw capture SHA-256: `f2236329884acd5a025ce6518b26d212166d60ac5346842e1690548acff904f5`.

In an isolated daily-path replay, first replay the complete response,
then remove the six December 10 fixtures and remove `total`, retaining all
150 finals. Before the fix this reported a successful refresh and replaced
the 230-fixture schedule with 224 fixtures. This is an injected failure,
not evidence that the official service actually sent a truncated response.

After the fix, the same malformed response reports failed and preserves
the schedule, overlay Parquet, overlay manifest and frozen archive bytes.
The original full-size response still refreshes successfully.
The regular forecast path does not create a new record on a failed source
refresh. This check applies to the official season board only: it requires
an explicit positive integer count matching the nonempty array of event
objects. It does not prove semantic completeness when the provider returns
a consistently smaller count and array. It does not change model,
prediction scores, betting lines, older collectors or historical records.
