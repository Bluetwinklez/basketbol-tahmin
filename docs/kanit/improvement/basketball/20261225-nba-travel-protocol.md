# Preregistered NBA venue-to-venue schedule proxy

Before results: test whether schedule-derived city transitions and east/west
timezone shifts improve the NBA score model beyond its existing rest,
back-to-back, road streak, load and rating features. This is not measured
travel, distance, flight or physiological fatigue. City/state metadata comes
from the existing archived SportsDataverse ESPN schedule context;
no new paid or private data. Explicit mappings only for 2013–14 onward.
Timezone rules from [IANA](https://www.iana.org/time-zones/tz-link), US zone
authority [DOT](https://www.transportation.gov/regulations/time-act).
North American and international mapped city keys are listed in code.
Check archive and context UTC calendar days by exact game ID; missing stays
unknown. Historical venue metadata was recorded retrospectively, not proof
of its pretip publication. For a live experiment actual scheduled venue
would be required.

For each team take only the preceding final on an earlier UTC day in the
same season, including actual historical neutral venue. Destination is
the scheduled match's city as represented in the archive; no outcome or
participant data used from the target. East/west UTC offset differences
evaluate both zones at the target's instant (DST alone is not travel);
city-change indicator and two nonnegative shift terms weighted by fixed
2^(-(days-1)/2) up to seven days, zero beyond. Team differences and known
flag only. Previous missing venue cannot be skipped. No distance inferred.
If either leg unknown, later candidate returns base exactly.

Identical prior-season parameter sets and score regression variant for both
arms; select base columns using prior validation only, append four features
to candidate. Three expanding held-out seasons 2023–24, 2024–25, 2025–26;
last full season before each is validation, earlier is training. No fixture
removed for missing venue information. All 3,962 finals, including neutral.
No test-season model selection; no hyperparameter search beyond existing
prior validation. Same day-block 5,000 bootstrap, accuracy/Brier/log loss.
No promotion from retrospective alone, no main or frozen score changes.
