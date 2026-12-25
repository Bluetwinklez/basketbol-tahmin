# Lagged NBA rotation: historical result

The fixed [protocol](20261224-nba-lagged-rotation-protocol.md) and code were
[committed before the experiment was run](https://github.com/Bluetwinklez/basketbol-tahmin/commit/1628111cec7123b6d0bfdb6450464d64f4827834).
The candidate uses five strictly earlier same-season player-minute boxes, not
target-game players, and never drops a game. 369 of 3,962 games had insufficient
prior boxes and fell back to exactly the same base probability.

| Cohort | Games | Base correct | Rotation correct | Binary Brier | Log loss |
|---|---:|---:|---:|---:|---:|
| All | 3,962 | 2,660 (67.14%) | 2,662 (67.19%) | .209472 → .208611 | .606377 → .604638 |
| 2023-24 | 1,319 | 873 (66.19%) | 871 (66.03%) | .211361 → .210785 | .610126 → .609047 |
| 2024-25 | 1,321 | 885 (66.99%) | 883 (66.84%) | .210043 → .208917 | .606979 → .604699 |
| 2025-26 | 1,322 | 902 (68.23%) | 908 (68.68%) | .207018 → .206136 | .602034 → .600177 |

Pooled paired 95% game-day bootstrap intervals (5,000 replicates):
- Log loss change −0.001739 [−0.002904, −0.000590].
- Binary Brier change −0.000861 [−0.001383, −0.000358].
- Accuracy change +0.05 percentage points [−0.44, +0.53].
- 100 changed top predictions, net two additional correct.

The prespecified historical comparison passes its modest log-loss criterion
and nondecreasing correct-count condition. It does **not** establish an
accuracy gain or a 70%–80% winner rate: the accuracy interval spans zero,
two seasons lost two correct picks each and 2025-26 had six more. The
previously explored historical seasons are not fresh prospective evidence.

No model or live scorecard changed. Before any live experiment, obtain
fresh, timestamped player minute history (the checked-in NBA archive is
stale), predeclare cutoff, archive inputs and fallback, and compare both
models on the same prospectively frozen fixtures. Do not use target-game
participants or activate the earlier injury model. The afternoon official
injury report still had no submissions from any of the ten December 25
Eastern-date teams; no adjustment can be inferred from this.

[Machine summary](20261224-nba-lagged-rotation-result.json).
Full per-game result SHA-256
`32b80fce2ad75c464718e047abe78c260442057b7f9695dbdbacc69181f8e6a7`.
Two complete independent runs returned byte-identical JSON.
Rows canonical SHA-256
`375c022ed5f197fd8938e96ec77ed0e0fcf8a06af553265dfa08e317d19a97ea`.
Reproduce without network, using locked packages and the pinned archive:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.evaluate_nba_lagged_rotation --output /tmp/new-result.json
```
