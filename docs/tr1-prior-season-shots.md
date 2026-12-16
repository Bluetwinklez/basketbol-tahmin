# Süper Lig: previous-season shots on target

**Research only. Do not promote.** On identical archive finals, 1X2
accuracy and probability quality do not improve together, and all holdout
differences include zero in paired day-block 95% intervals. This does not
change models, the live scorecard, frozen predictions, or archive records.

| TR1 season | Role | Shot feature / cohort | Correct reference → candidate | Brier ↓ | Log loss ↓ | Actual draws / picked by either |
|---|---|---:|---:|---:|---:|---:|
| 2024–25 | Development | 206 / 337 | 185 → 183 | 0.566740 → 0.564667 | 0.959291 → 0.955015 | 79 / 0 |
| 2025–26 | Holdout | 56 / 99 | 46 → 48 | 0.598279 → 0.600120 | 1.003773 → 1.004600 | 28 / 0 |
| 2026–27 | Holdout | 86 / 126 | 71 → 70 | 0.558731 → 0.553319 | 0.944733 → 0.936625 | 23 / 0 |

Combined holdout: 117/225 (52.0%) → 118/225 (52.4%). Season-specific
accuracy intervals: 2025–26 −1.60 to +6.19 pp; 2026–27 −4.24 to +2.48 pp.
The 2025–26 test covers only August 8 to November 3 (99 finals out of 306
matches, 207 marked unverified). The later season covers August 14 to
December 7 (126 archive finals, 180 marked scheduled), not an entire season.
No unverified match or date-only result is used as live evidence.

## Protocol and provenance

Fixed at 04:51 UTC on 2026-12-13, before evaluating: reference is the default
opponent-goals model with a fresh fit strictly before each fixture day. The
candidate tilts three logits by [βx, 0, −βx], where x is the difference
between home and away prior-season shots on target per covered match. Fit β
on 2024–25 only, with at least 100 eligible games, constrained to [0, 0.5]
and penalized by 10β² in summed log loss. Frozen coefficient: 0.104456.
Changing an outcome on the same or later day does not affect the reference
forecast. The shot source does not use any target-season numbers. An
unmatched club or insufficient coverage returns the exact reference.

Data: [Forecast.Zone](https://forecast.zone/data), CC BY 4.0. The cited
[aggregate CSV](https://forecast.zone/api/data/dataset.team-seasons.super-lig-jy5bp8b2.csv)
is an independently obtained 2026 snapshot, not proof of historical
publication time or official validation of individual shot counts. Require
at least 80% coverage and exact agreement in games, wins, draws, losses,
goals for and goals against against another source. Reconcile 2023–24 with
the base archive and compare 2024–25 and 2025–26 with the TFF standings
([last round 38](https://www.tff.org/Default.aspx?pageID=1730&hafta=38),
[last round 34](https://www.tff.org/Default.aspx?pageID=1768&hafta=34)).
Retained 18/20, 17/19 and 18/18 team seasons. Trabzonspor and İstanbulspor
(2023–24), Galatasaray and Adana Demirspor (2024–25) did not reconcile.
These aggregate checks are not a source import or a cure for missing
2025–26 match results. No third-party raw records are redistributed.

Run from the fixture archive at main `fabab43f077a5c502d3855b2925a6d65eec0818f`
plus this script. Provide downloaded snapshots of the links above:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
python scripts/evaluate_tr1_prior_shots.py \
  --shots tr1-season.csv --tff-2024 tff-1730.html --tff-2025 tff-1768.html \
  --output replay.json
```

| Snapshot | SHA-256 |
|---|---|
| Forecast.Zone CSV | `615a4e36002a4a4b4e99948a0f67584996dcdac6935a0ed7d63a2f7e3bb54229` |
| TFF round 38 HTML | `99a1105d71474f277127a339024844205827c78fac213f0c28791b20e6582e98` |
| TFF round 34 HTML | `0737b4acaee172e0029feec708cde94475daceb81a0b3fecb809e57dfd3844f1` |
