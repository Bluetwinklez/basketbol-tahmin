# Archived early market probabilities as an English 1X2 benchmark

**Research only; do not promote.** On the complete 937-game pinned reference
cohort, a fixed 50:50 probability mix moved 434/937 (46.32%) to 436/937
(46.53%). Multiclass Brier improved from 0.632180 to 0.624720; log loss
improved from 1.049678 to 1.037995. The paired day-block 95% interval for the
accuracy difference was −1.17 to +1.67 percentage points. Neither arm picked
a draw among 253 realized draws. The experiment did not validate a 70%
accuracy path or a production change.

| Scope; no dropped reference match | Complete market inputs | Correct, ref → mix | Brier ↓ | Log loss ↓ |
|---|---:|---:|---:|---:|
| Premier League | 380/380 | 187 → 186 / 380 | .617839 → .611027 | 1.030285 → 1.019134 |
| Championship | 552/557 | 247 → 250 / 557 | .641965 → .634063 | 1.062909 → 1.050862 |
| Pooled | 932/937 | 434 → 436 / 937 | .632180 → .624720 | 1.049678 → 1.037995 |

On the **same 932 market-eligible games only**, market alone scored 444
correct, Brier .620830, log loss 1.030649, vs reference 434, .631257,
1.048299. Standalone market accuracy difference interval was −0.90 to
+2.97 points. Premier League: 188/380, .610025, 1.015252; Championship:
256/552, .628268, 1.041249 (same-match reference 247/552, .640494,
1.060700). Market alone selected zero draws on these 932 games. The
five uncovered Championship games were the selected archive's four
semifinal legs and final, not a confidence filter; they retain the
unmodified reference in the full-cohort mix.

## Method and provenance

- The exact historical [reference cohort](./football-direct-1x2.md) was
  restricted to its two completed English 2025–26 league groups. The
  existing opponent-goals reference refits with **strictly earlier calendar
  dates** for each league and fixture day. No same-day or later scores are
  features. Scores only verify the historic identity and later score the
  forecast. We did not tune league weights, thresholds or odds selection
  on these outcomes.
- Use only the three published non-closing market average columns
  `AvgH`, `AvgD`, `AvgA` ([publisher schema](https://football-data.co.uk/notes.txt)).
  Divide each reciprocal decimal price by the sum of reciprocals, then
  mix 50:50 with reference probabilities. Reject non-finite and invalid
  prices. No closing odds, wagering, or profitability calculation.
- Original CSV endpoints did not respond successfully in this environment.
  Restricted to two pinned snapshots attributed to the publisher, not raw
  input copied to this repository. Exact league, local match date, ordered
  team identities, and regulation score must match the repository archive.
  Premier League was corroborated by a second mirror: identical accepted
  columns and normalized fixture keys for all 380. Championship relies on
  one mirror. These files lack **row-level time-of-capture proof**;
  matching mirrors do not supply a clock or licensure. No integration,
  live scorecard entry, or data redistribution is implied.
- Preserve the reference on conflicts or unavailable data. Choose top class
  in home/draw/away order, score multiclass Brier and log loss, and compute
  paired intervals with 2,000 same-day block resamples. Do not use
  confidence-based filtering for the primary result.

For private reproduction from lawful copies, passing the exact matching
inputs (filenames may vary):

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_football_market_reference.py \
  --epl epl.csv --epl-check epl-duplicate.csv \
  --championship championship.csv --output report.json
```

- [EPL source file](https://github.com/liammcdade/Footballdata/blob/6172694bf01e750bc0b3da6ab1b8ff6a18836d0b/data/ENGLAND/Premier%20league/GAMES/2025-2026.csv):
  SHA-256 `e7b387ac3ee2eda59d9e1f31f95457362e29cfbb956e686e939a58e32b23eb11`.
- [EPL second snapshot](https://github.com/CharlieTC-blake/soccer_prediction/blob/08218f8a1d2f7cb1bc7aea6769a6b561b7f750e4/data_backup/season-2526.csv):
  SHA-256 `8b592396a040e742bb2d67750117000e3a236f52aee307d5833573d55d001ad4`.
- [Championship source file](https://github.com/liammcdade/Footballdata/blob/6172694bf01e750bc0b3da6ab1b8ff6a18836d0b/data/ENGLAND/championship/games/2526.csv):
  SHA-256 `9968ae513699a5d2ac22ac421d44c8c1d5d3574fd299b5471e3ee7ecbcfddf96`.

Next gate: separate licensed, timestamped observations from historic
mirrors. Compare matched same-fixture predictions with a verified capture
before the chosen cutoff and maintain the same fallback for unavailable
records. This result calibrates expectations for the benchmark; it does not
solve the missing draw decisions.
