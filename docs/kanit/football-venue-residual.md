# English football: team-specific venue effects

**Research only. Keep the production model.** We tested whether the pooled
opponent model systematically misallocates goals between teams when one club
has a distinctive home or away scoring share. No prediction, archive, settlement
or live report was changed.

For both arms, fit the production opponent model using only finals strictly
before the most recent Monday on or before match date minus one day. The added
layer takes one ridge-regularized Newton step against the home share of scored
goals conditional on the observed training total. It distinguishes each club's
home and away roles, centers each role within league, and caps a match's
combined shift at ±0.25 log odds. Rebuild 1/X/2 from the original expected
total, redistributing it between home and away. No validation threshold,
hyperparameter search, or exclusions by confidence. This is an archive replay
of that model family, not a reconstruction of actual historical publication.

| Season | League | Correct, baseline → candidate | Brier ↓ | Log Loss ↓ | Actual draws | Draws called, baseline → candidate |
|---|---|---:|---:|---:|---:|---:|
| 2025-26 | EN1 | 185/380 → 182/380 | 0.617665 → 0.616883 | 1.029954 → 1.028630 | 104 | 0 → 0 |
| 2025-26 | EN2 | 245/557 → 239/557 | 0.641848 → 0.642627 | 1.062738 → 1.063375 | 149 | 0 → 0 |
| 2025-26 | Combined | 430/937 → 421/937 | 0.632041 → 0.632187 | 1.049443 → 1.049284 | 253 | 0 → 0 |
| 2026-27 | EN1 | 63/140 → 64/140 | 0.623090 → 0.627625 | 1.037866 → 1.043564 | 42 | 0 → 0 |
| 2026-27 | EN2 | 103/240 → 109/240 | 0.647640 → 0.648574 | 1.070448 → 1.071502 | 66 | 0 → 0 |
| 2026-27 | Combined | 166/380 → 173/380 | 0.638595 → 0.640856 | 1.058444 → 1.061209 | 108 | 0 → 0 |

On the later sample the candidate gets seven more picks right but worsens both
probability errors. The paired match-day bootstrap interval for accuracy
includes zero in each season (2025–26: −2.29 to +0.39 percentage points;
2026–27: 0.00 to +3.46). Combined across both samples the candidate gets
594/1,317 correct vs 596/1,317 for reference. Neither arm picks any of the 361
draws. Do not promote or announce a live accuracy gain.

[Machine-readable results](football-venue-residual.json) include paired
intervals per league, date bounds, and checksums. Replay from the repository root
with the locked test dependencies:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1   python scripts/evaluate_football_venue_residual.py --output /tmp/venue-residual.json
```
