# Predeclared research: lagged lineup and coach continuity (2017–18)

No model result has been computed at registration. Public CC BY 4.0 dataset
Pappalardo & Massucco (2019), [Matches](https://doi.org/10.6084/m9.figshare.7770422)
and [Teams](https://figshare.com/articles/dataset/Teams/7765310), described by
Pappalardo et al., *Scientific Data* 6, 236 (2019),
[doi:10.1038/s41597-019-0247-7](https://doi.org/10.1038/s41597-019-0247-7).
Direct Figshare download endpoints returned HTTP 403; used the pinned
[raw archive mirror](https://github.com/koenvo/wyscout-soccer-match-event-dataset/tree/ebc4c54c1093c420a81ce442c69e4186fab33bb4/raw_data)
which identifies original URLs and CC BY 4.0. Verified Git blob IDs against
tree ebc4c54c1093c420a81ce442c69e4186fab33bb4; SHA-256 locked in script.
Original publisher file digest not independently available. StatsBomb license
limits commercial exploitation, so no StatsBomb match or event data was accessed.

All 1826 league fixtures: EN1 380, DE1 306, ES1 380, IT1 380, FR1 380.
Match by explicit team aliases and UTC calendar date, not score; compare score
only to verify paired historical records. Invalid or unseen source records do
not remove a game from the holdout. No target lineup, actual coach, or same-day
events in a feature. Both sides need three immediately preceding observed
same-league lineups with 11 unique IDs and known coach. Mean overlap of the two
consecutive XI pairs /11; one flag for a coach change in those three lineups,
per team. No inferred absence, no target team sheet or future fixture scores.

Raw base: monthly expanding opponent model, previous months only. Matched
control includes base log odds, previous three same-league goal margins and
rest days for both sides, with league intercepts. Add only four lineup/coach
columns to candidate. Ridge25 on both arms, fit once on the identical complete
context training rows before 2018-01-01. Score every final from 2018-01-01
through end of season, including exact control fallback on unknown context.
Accuracy, Brier sum, Log Loss, 2,000 paired day block bootstrap and per-league
metrics. No parameter or selection adjustment after outcomes. Source only one
old season and archival availability is not pregame timestamp proof; research
only, no production or frozen/live changes regardless of outcome.
