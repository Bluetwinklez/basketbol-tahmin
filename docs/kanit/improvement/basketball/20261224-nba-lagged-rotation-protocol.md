# Fixed NBA lagged-rotation experiment

Research protocol, written before computing any result of this experiment.
Pinned main 876b8c8ed80e6a44d3e318a1cba0a5bf1247a4e7.
Prior injury report experiment #254 used actual or reported missing players and
did not show a reliable gain. This experiment uses neither target-game participants
nor injury assumptions.

- All archived finished NBA games of 2023-24, 2024-25, 2025-26 are the fixed
  test cohort, including neutral games. No game is removed for missing player data.
- For each team the last five completed games of the same season before the
  target UTC day must have valid player-minute boxes (230–360 total minutes).
  Calculate the overlap between the last game's minute shares and the mean of
  the preceding four; concentration is the squared-share sum over all five.
  Two relative features (home minus away), plus both-known flag, are fixed.
  Missing/invalid prior box, fewer than five, or new season: zero features and
  candidate probability falls back exactly to the original base prediction.
- All predictions/features of a UTC day precede updating player minutes from
  that day. No target players, injuries, future roster, or target final is input.
- Score model chosen by prior-season production policy (skor for all three).
  Same fixed Elo/form parameters as the production artifacts for each season,
  no missing-player columns. Train before previous season, select base feature
  columns and Ridge penalty on previous season, refit both preceding partitions.
  Challenger appends the three fixed roster features to the same base columns,
  with the same previous-season-only Ridge selection. No feature/threshold
  changes based on test results. No alternate window search.
- Identical fixtures, winner accuracy, Brier (both-class sum and single binary
  probability), log loss, 5,000 paired game-day bootstrap resamples of New York
  dates. Pooled three-season primary comparison: log loss interval excludes zero
  in the improving direction AND correct picks do not fall. Individual seasons
  descriptive. No model promotion from these retrospective archives.
- Archived boxes have no independently verified publication timestamps; this is
  chronological historical research, not a new live scorecard or accuracy claim.
