# BSL default regular-season fixture integrity

On 2026-12-10, the [beIN default fixture board](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur) advertised round 11 with eight scheduled events (1518195–1518202). The [standings](https://beinsports.com.tr/lig/basketbol-super-ligi/puan-durumu) contained all 16 teams, through round 10. The fixture and standings rounds need not be equal.

An isolated replay at 2026-12-10 22:47 UTC first loaded both original pages, then removed just the opening Çayırova–Petkim row (1518199) from the fixture page's JSON while keeping its HTTP-success shape and active round metadata. This is a fault injection, not a reported beIN outage.

| Replay | Previous code | Candidate |
| --- | --- | --- |
| Healthy provider pages | 8 fixtures, refreshed | 8 fixtures, refreshed |
| Truncated default board | 7 fixtures, refreshed | 8 retained, provider_payload failure |
| Synthetic transport error after truncation | 7 retained, transport failure | 8 retained, transport failure |

All five competition snapshot files stayed byte-for-byte identical after both failed candidate refreshes. The default regular-season board must match the advertised round and stage, and list each verified standings club once. This check does not impose regular-season size on playoffs, require the fixture and standings rounds to match, or infer a missing time or score. It uses the provider's regular-season metadata, leaving the prior per-fixture checks in place for legacy metadata-free boards.

This addresses the **default board**, not #152's alternate next-round endpoint or #153's final-score corroboration. It does not edit model weights, tracked data, or pregame records. Five new regressions cover row omission, repeated team, wrong round, wrong stage, and playoff compatibility.
