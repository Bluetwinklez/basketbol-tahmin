# Past head-to-head draws: chronological 1X2 replay

**Research only. Keep the current model.** This fixed challenger got 12 draws right that the reference never selected, but lost 21 correct home/away selections net, leaving nine fewer correct picks overall: 551/1217 (45.28%) → 542/1217 (44.54%). Brier and log loss both worsened. The same-day-block 95% interval for the overall accuracy delta is −1.58 to 0.00 percentage points (2,000 paired resamples, no multiple-comparison correction). No live improvement or %70 claim.

| Season / league | Correct | Brier ↓ | Log loss ↓ | Actual draws | Correct draws |
|---|---:|---:|---:|---:|---:|
| Total | 551 → 542 / 1217 | 0.631805 → 0.634155 | 1.049370 → 1.053283 | 333 | 0 → 12 |
| 2025-26:EN1 | 187 → 185 / 380 | 0.617839 → 0.619088 | 1.030285 → 1.033337 | 104 | 0 → 5 |
| 2025-26:EN2 | 247 → 241 / 557 | 0.641965 → 0.646186 | 1.062909 → 1.068691 | 149 | 0 → 5 |
| 2025-26:TR1 | 46 → 45 / 99 | 0.598279 → 0.600942 | 1.003773 → 1.010176 | 28 | 0 → 0 |
| 2026-27:EN1 | 24 → 24 / 50 | 0.622496 → 0.624958 | 1.039731 → 1.043565 | 16 | 0 → 1 |
| 2026-27:EN2 | 34 → 35 / 95 | 0.662633 → 0.661647 | 1.093822 → 1.094485 | 29 | 0 → 1 |
| 2026-27:TR1 | 13 → 12 / 36 | 0.645798 → 0.638612 | 1.062827 → 1.048738 | 7 | 0 → 0 |

Used the regular archive and excluded licensed overlays in both arms. The complete eligible cohort remains in the denominator, not just the 1,085 games with a prior same-league pairing. No same-day or future results enter the chronological feature update or reference fit. Before each fixture, use up to the six latest unordered pair meetings and shrink their draw rate toward the prior league rate with a weight equivalent to 12 games. Apply the resulting odds multiplier only to the draw; no arbitrary draw quota, reordering of home vs away, or test-set threshold tuning. Leave the reference exactly unchanged with no earlier meeting.

Data and reference code: exact main snapshot `d928760420818478a56a94b32e17e5be43e9d07a`. The two newer league archives are partial; missing games were not reconstructed. Repeated historical experiments are exploratory, not independent forward validation. The [JSON receipt](h2h-main.json) records input hashes and complete matched denominators. SHA-256: `49d0a26913ed8ee99fb5ef44f4d4a18d32d859beae0b17876381ef470d0b5cbe`.

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_football_h2h.py --output /tmp/h2h-results.json
PYTHONPATH=src:. python -m unittest discover -s tests -p test_football_h2h.py
```
