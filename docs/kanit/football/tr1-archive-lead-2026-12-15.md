# TR1 verified prior-season results at two pregame lead times

**Decision: do not promote.** Adding 207 verified prior-season finals to
the history did not consistently improve top picks, and both probability
scores worsened in all tested comparisons. This makes the archived finals useful
for coverage, not evidence of a stronger live predictor.

| 2026–27 test cohort | Lead | Correct, original → repaired | Brier, original → repaired | Log loss, original → repaired |
|---|---:|---:|---:|---:|
| Community archive, 36 | 1 day | 13 → 15 | .644061 → .651463 | 1.060341 → 1.070460 |
| Community archive, 36 | 7 days | 15 → 14 | .634206 → .644779 | 1.048455 → 1.063117 |
| Plus attributed CC BY-SA results, 134 | 1 day | 77 → 77 | .550333 → .552852 | .932820 → .936586 |
| Plus attributed CC BY-SA results, 134 | 7 days | 76 → 76 | .548288 → .551781 | .930812 → .935935 |

Use the unchanged opponent model from main
`d17dfd983e468275f870aedfcc264bfa72d126bc`. Both arms use exactly the same
test rows within a cohort. Fit only on dated finals strictly before the UTC
calendar cutoff (target date minus the declared lead). The alternate history
replaces scoreless 2025–26 records in memory, using actual dates and
regulation scores verified against [TFF round and season results](https://www.tff.org/Default.aspx?pageId=1768).
The earlier rebuild corroborated all 306 identities against weekly boards
and standings. All 99 already valid finals remain unchanged; 108 scoreless
rows had a different date in the dated TFF archive. Wikipedia contributors'
CC BY-SA 4.0 rows are used only in the separate expanded check.

```sh
PYTHONPATH=src:. python scripts/evaluate_tr1_archive_lead.py verified-overlay.json
PYTHONPATH=src:. python scripts/evaluate_tr1_archive_lead.py verified-overlay.json --include-licensed
```

The local input is a JSON array of verified replacements with event ID, ISO
local date, ordered home and away team keys and integer regulation goals.
The replay refuses conflicting or duplicate identities and does not fetch data.
These are reconstructed date-level cutoffs, not independently archived
pregame captures. No archive, model, or scorecard was updated.
