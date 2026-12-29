# Dec 19 Championship T−60 pre-registration

All six matches in the [EFL 15:00 UK block](https://www.efl.com/news/2026/december/17/referee-appointments--18---22-december/):
Burnley–Stoke, Derby–Lincoln, Middlesbrough–Portsmouth, Norwich–Wolves,
Southampton–Blackburn and Wrexham–QPR. Other kickoff blocks are not part of this test.
The script pins all six original event and ESPN IDs. No confidence or outcome selection.

Eligible window: 19 December 13:45:00 UTC inclusive up to 14:00:00 UTC exclusive
(16:45–17:00 TRT). Confirm all six are still scheduled and ordered exactly as registered.
Use publicly timestamped main archives and independent receipts published by capture time;
publish the hashed candidate receipt itself before 14:00 UTC on this draft branch.
Do not pass a synthetic clock to the live command. If the public cutoff is missed, there
is no experiment. No retroactive replacement or removal of an inconvenient match.

Three arms: immutable original model; same opponent model with later date and exact
eligible archive+provider finals; same later date with the old history only to separate
recency-weight date drift from new rows. The old fit must reproduce every original
probability and training count. New rows need matching exact event ID, ordered teams,
regulation score, UTC date and strictly pre-capture observation, with a full-time archive
status. Quarantined results and same-day matches are not used. Candidate issues retain the
original forecasts. The pilot never writes to the production ledger.

Preflight at main `027af7524358fb448b9a120a11a86f64ae974d27`: 6/6 immutable baselines
reproduced; 10 additional eligible earlier-day finals (all already observed before the
original freezes but excluded by the original calendar-date training cutoff);
Lincoln–Norwich and West Brom–Sheffield United not eligible on the pinned archive.
The preflight records zero candidate forecasts. Capture rechecks the training inputs;
do not treat those ten rows as ten newly observed results. This protocol tests an
earlier-date refresh and tracks what is actually eligible, not just kickoff timing.

After independently corroborated regulation finals with exact IDs, compare all matched
arms by Accuracy, Brier and Log Loss, report unmatched rows and keep the original
live scorecard separate. Six games measure feasibility, not a promotion decision.
