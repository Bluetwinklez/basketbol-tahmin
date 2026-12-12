# NBL archive phase and freshness audit

The frozen archive remains unchanged. At archive SHA-256
`b47d00dbc49469d0511f23e1f2282a123e40302cca080aa3e6dcd85e619262b4`, all 50 NBL
2026–27 records were labeled normal: 37 regular-season finals, 10 Blitz games,
and three other preseason exhibitions. The full dated ESPN snapshot and the
[official NBL calendar](https://schedule.nbl.com.au/nbl) agree, game by game, on
83 regular-season finals through December 6 UTC; **46** are missing from the
frozen snapshot. Matches were joined on UTC tip and exact home/away identity,
then cross-checked on both scores. The last frozen NBL result is October 21.

| Control | ESPN event | Official calendar ID | Correct treatment |
|---|---|---|---|
| Cairns 85–82 Perth, Sep 2 07:30 UTC | 401875415 | fff96538-589e-11f1-8ba1-ef8e431e586e | Blitz preseason, not regular |
| Sydney 89–90 Perth, Dec 6 06:00 UTC | 401875325 | 3752cf25-58ad-11f1-9654-2942781e7154 | Regular, missing from the frozen archive |
| Cairns vs Adelaide, Dec 9 08:30 UTC | 401875303 | 3747bba2-58ad-11f1-b586-c9fe4bf38829 | Upcoming Ignite Cup group and regular; not a final |

The [league rules](https://league.nbl.com.au/news/the-hungry-jacks-nbl27-ignite-cup-schedule-tickets-rules-more)
say that group results count toward the ordinary ladder, unlike the separate
February Cup Finals Series. The audited collector skips preseason, preserves
regular group games, and labels league playoffs separately. The already verified
[2026 Ignite championship](https://www.nbl.com.au/news/new-zealand-breakers-ignite-cup-300k-payday-lifelong-bond)
is explicitly excluded using its ESPN identity (401858632, Adelaide 107–111 NZ),
not via a blanket rule against Cup games. The unplayed 2027 February finals'
ESPN encoding is not verified. NBL remains off the daily forecast allowlist.

A transport failure, malformed board, empty board contradicted by the calendar,
duplicate event or invalid completed result now aborts the ESPN collection
instead of returning partial data. The existing archive writer's NBL error path
retains the old rows. It does not guarantee every nonempty, well-formed month is
complete; the two-source reconciliation is what establishes completeness here.
ESPN's month boundary is Eastern time; the December 2022 board correctly contains
an event at 03:00 UTC on January 1.

## Paired historical replay

Three fixed raw margin-of-victory Elo arms; all score the same **46** regular
fixtures from October 22 to December 6. Prior seasons are identical across arms.
For each fixture day, the rolling arm uses only known historical outcomes with
tips earlier than the prior UTC day; target scores are masked. Historical archive
dates are not evidence of exact publication times.

| History used | Accuracy | Binary Brier | Log Loss |
|---|---:|---:|---:|
| Existing 50 rows, frozen after Oct 21 | 54.35% (25/46) | 0.273701 | 0.749583 |
| Remove 13 preseason rows only | 56.52% (26/46) | 0.273264 | 0.750422 |
| Eligible regular finals, rolled forward | 54.35% (25/46) | 0.269268 | 0.739795 |

The rolling input improved probability scores in this replay, not winner accuracy.
Phase-only cleanup slightly worsened Log Loss. This is not a prospective success
rate or a promotion recommendation. No historical or live predictions were
created or overwritten.

Run against captures named in [the receipt](20261208-audit.json) with the frozen
archive and locked Python dependencies. Raw provider outputs are intentionally
not tracked. The official JSON is available from the calendar's public
`/api/calendar/schedule?league=nbl&limit=500&offset=0&year=2026` route.
ESPN monthly/daily captures use the dated scoreboard URL in `veri/nbl.py`.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.audit_nbl_phase LOCAL_CAPTURE_DIR
```
