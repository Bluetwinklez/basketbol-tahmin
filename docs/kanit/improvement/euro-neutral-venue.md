# EuroLeague pregame venue guard

The official [E2025 board](https://api-live.euroleague.net/v2/competitions/E/seasons/E2025/games)
shows three Final Four entries (E2025_404, E2025_405 and E2025_406) with
phase `FF` even though their explicit `isNeutralVenue` flags were false.
The historical collector already treats `FF` as neutral. The forecast-facing
parser previously dropped both signals, while the standard EuroLeague pregame
model builds its query with home advantage.

An isolated replay reused each official game's ID, clubs, tip and phase, but
masked all final scores and supplied a hypothetical confirmed pregame state.
The previous parser let all three reach the home-advantage model and acquire
a new record; the patched parser and daily workflow blocked all three before
scoring. This is a retrospective fixture-path replay, not three saved live
predictions and not a model accuracy comparison. The official E2026 board
checked on December 10 contains no fixtures labeled neutral or Final Four.

Only positively identified neutral EuroLeague fixtures are withheld from new
daily and manual prospective forecasting until there is a tested neutral
entry point. Existing records remain verifiable and unchanged, but are
excluded from fresh selection when subsequently identified as neutral. Normal
fixtures, other leagues, final settlement, model weights and archives are
unchanged.
