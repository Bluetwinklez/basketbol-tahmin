# Direct 1X2 classifier: EN1, EN2, and TR1

**Research only; do not promote.** A different model architecture did not
improve full-cohort accuracy. Across 1,543 matched finals, correct picks fell
from 718 to 713 (46.53% → 46.21%); multiclass Brier went from 0.625546 to
0.626471 and log loss from 1.040259 to 1.041913 (lower is better). The blend
changed 139 picks. The paired accuracy interval was −1.50 to +0.89
percentage points (95% day-block bootstrap). Neither model picked any of
the 412 draws. EPL improved in the later window but probability
quality worsened, and the gain did not repeat in the other two leagues.

| Season | League | Correct, reference → blend | Brier ↓ | Log loss ↓ |
|---|---|---:|---:|---:|
| 2025–26 | EPL | 187→190 / 380 | .617839→.614029 | 1.030285→1.024768 |
| 2025–26 | Championship | 247→239 / 557 | .641965→.645923 | 1.062909→1.069428 |
| 2025–26 | Süper Lig | 46→47 / 99 | .598279→.588300 | 1.003773→.984910 |
| 2026–27 | EPL | 62→68 / 140 | .623179→.624832 | 1.037859→1.042657 |
| 2026–27 | Championship | 105→100 / 241 | .647257→.652729 | 1.069961→1.078461 |
| 2026–27 | Süper Lig | 71→69 / 126 | .558731→.559589 | .944733→.946043 |

## Fixed design

- Uses all 2,591 archived development finals from 2023–24 and 2024–25. Training
  stops before 2025-07-01; later outcomes never fit the classifier. The same
  reference model is independently refitted on strictly earlier dates per
  league/fixture day. The entire day is held back, even for known times.
- Features: predicted 1X2 probabilities, predicted home and away goals,
  prior-five points and goal difference per team (two neutral draws as
  shrinkage), and fixed league indicators. These are result-based features,
  not observed xG, lineup, injury, or bookmaker data.
- One pooled histogram gradient booster, 100 iterations, fixed seed,
  max 7 leaves, minimum 40 observations per leaf, rate 0.05, L2 10, no early
  stopping. Fixed 1:1 probability blend with the reference; no threshold,
  draw boost, filtering, or tuning against the holdouts.
- The 2025–26 TR1 sample represents the 99 finals in the pinned archive,
  not all 306 games. Current-season samples are incomplete and use the
  pinned reviewed overlays. Historical availability is reconstructed,
  not a record of forecasts made before kickoff. No production code,
  models, live scores, archived results, or forecast records changed.

Reproduce on base commit `fabab43f077a5c502d3855b2925a6d65eec0818f` plus
this experiment, using hash-locked Python dependencies:

```sh
PYTHONPATH=src:. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python scripts/evaluate_football_direct.py --output replay.json
```

The receipt contains hashes, date coverage, league/season confusion
matrices and paired loss intervals. Prefer measuring new, independently
verified pregame information over retuning this rejected candidate.

Locked-model report SHA-256: `5c4d1c529ace48060b424cb4e250396e3beb2687ced57ae1d172ec9e0a1f62be`.
