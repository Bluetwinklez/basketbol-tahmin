# Basketball Elo margin cap: retrospective only

**No model promotion.** The aim was to see whether a blowout injects too much
signal into the next rating. One fixed candidate limits the absolute score
margin used in Elo updates to 25 points. The winner, K=20, neutral-court flag,
50-point home advantage and 25% season reset are unchanged. The reference
reproduces the repository's existing Elo probabilities bit for bit, for the
same input history and known historical forfeits excluded in both arms.
All forecasts for a UTC day are computed before that day's scores update
either rating. The cap was not selected against any target outcomes.

| Season | League | Correct, reference → candidate | Binary Brier ↓ | Log Loss ↓ |
|---|---|---:|---:|---:|
| 2024-25 | NBA | 866/1321 → 867/1321 | 0.212697 → 0.212371 | 0.612583 → 0.611868 |
| 2024-25 | E | 208/330 → 207/330 | 0.218160 → 0.218355 | 0.623611 → 0.624162 |
| 2024-25 | TR_BSL | 178/264 → 177/264 | 0.196960 → 0.197386 | 0.578205 → 0.579347 |
| 2024-25 | KBL | 171/268 → 170/268 | 0.228913 → 0.229242 | 0.650750 → 0.651279 |
| 2024-25 | Combined | 1423/2183 → 1421/2183 | 0.213611 → 0.213535 | 0.614778 → 0.614632 |
| 2025-26 | NBA | 905/1322 → 906/1322 | 0.206876 → 0.207256 | 0.601369 → 0.602187 |
| 2025-26 | E | 248/402 → 251/402 | 0.225048 → 0.224851 | 0.640071 → 0.639788 |
| 2025-26 | TR_BSL | 187/261 → 185/261 | 0.189515 → 0.189885 | 0.563584 → 0.564436 |
| 2025-26 | KBL | 165/270 → 164/270 | 0.233643 → 0.233655 | 0.660729 → 0.660738 |
| 2025-26 | Combined | 1505/2255 → 1506/2255 | 0.211311 → 0.211543 | 0.611002 → 0.611532 |
| 2026-27 | NBA | 1/3 → 1/3 | 0.389854 → 0.374365 | 1.018467 → 0.975212 |
| 2026-27 | E | 101/160 → 100/160 | 0.222169 → 0.222424 | 0.633432 → 0.634021 |
| 2026-27 | TR_BSL | 58/80 → 58/80 | 0.201995 → 0.202560 | 0.593754 → 0.595131 |
| 2026-27 | KBL | 52/92 → 52/92 | 0.243597 → 0.243256 | 0.679937 → 0.679158 |
| 2026-27 | Combined | 212/335 → 211/335 | 0.224737 → 0.224762 | 0.640176 → 0.640185 |

Across 4,773 fixtures the cap yields 3,138 correct versus 3,140 without it.
The 95% paired day-block interval includes zero for all three pooled seasons'
accuracy differences. Brier and Log Loss worsen in the last completed
and the partial current season. The NBA current archive contains only three
early-season games; the 335-game mixed current-season result is not a current
NBA estimate. BSL probability metrics worsen in every sampled season. These
are Elo-only replays; they are not live or production score-model results.

See [machine-readable results](basketball-margin-cap.json) for per-league
intervals, timestamp coverage, capped-update counts and input hashes.
Run from repository root with locked dependencies:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python scripts/evaluate_basketball_margin_cap.py --output /tmp/basketball-margin-cap.json
```
