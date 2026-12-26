# Ligue 1 Davidson–Elo forward test

The daily sports-data workflow runs this experiment in a separate ledger at
`data/ligue1_davidson_shadow/`. The reference is the production Opponent
algorithm. Davidson–Elo uses its fixed 60-point home advantage, 30-point update
rate and 14-in-50 draw prior, with the same chronological replay as the archive
research. Its output is home/draw/away probabilities.

The one-day horizon means the preceding UTC calendar date, as in the archive
experiment. Both models exclude the entire freeze date from fitting. The
workflow records the actual freeze time and the exclusive midnight training
cutoff separately. Fresh independent fixture evidence and usable team history
are required. Repeated runs preserve the first pair for each provider fixture.
A final outside the frozen UTC-day horizon is held for review.

Before publishing, the workflow rereads each active pair, verifies its checksum
and filename, checks the frozen model IDs and training cutoffs, and validates
the shared fixture, provider identity and forecast cutoff through the forecast
exchange. The workflow summary includes the number of verified records.
The Ligue 1 step writes in a temporary directory. Its ledger is published
only after the step succeeds. An empty UTC day-before window produces a valid
run with zero new pairs.

The latest report compares the same independently observed finals by 1X2 log
loss, multiclass Brier, accuracy, day-block intervals and fixed confidence
coverage. The report keeps earlier code cohorts separate. Davidson–Elo has no
score forecast. The experiment has no promotion path and never supplies
probabilities to the live model.
