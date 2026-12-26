# FBU schedule with an undated, scoreless fixture

The 2026–27 [FBU SuperLeague calendar](https://fbu.ua/statistics/league-224/calendar)
export supplied game 72 (Dnipro–Zaporizhzhya) with both date and time blank
and a `0-0` placeholder. The old collector attempted to parse `None None`
and stopped the entire refresh after reading the results export.

The schedule parser now keeps the row in the identity checks, excludes it
from dated fixtures and reports `undated_placeholders`. Scored or partially
dated invalid rows and duplicate identities still fail. The results-only
path is unchanged. The change does not reconstruct a start or infer a final.

The December 15 replay used captured federation inputs against main
`d17dfd983e468275f870aedfcc264bfa72d126bc`. The old run failed without
altering the existing snapshots. The patched run, on a disposable copy,
parsed 55 current-season finals and 32 dated fixture rows, including six
in the following seven days. All 1,043 prior final records were retained
and one new final was added to the local copy. Those counts do not certify
the upstream season coverage or the accuracy of each future kickoff.
No generated archive, forecast or scorecard is part of the patch.
