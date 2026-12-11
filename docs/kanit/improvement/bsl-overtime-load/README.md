# Does BSL overtime improve the workload feature?

The [TBLStat BSL archive](https://bsl.tblstat.net/games/2526) flags overtime (`UZ`) in completed seasons. This research variant preserves the original model inputs except for adding 5/40 of one game to the seven-day domestic workload for each explicitly overtime-marked final. It counts only earlier UTC dates, includes the exact seventh preceding day and does not infer how many overtime periods occurred. Unknown is not equivalent to no overtime. All 80 archived 2026–27 matches currently lack this marker, so the running season is excluded. Historical publication timestamps remain unverified.

## Same chronological 525-match comparison

| BSL seasons | Comparison | Winner Accuracy | Brier | Log Loss |
| --- | --- | ---: | ---: | ---: |
| 2024–25 (264) | reference → weighted | 178 → 178 | .393920 → .393920 | .578205 → .578205 |
| 2025–26 (261) | reference → weighted | 194 → 196 | .367478 → .370117 | .550810 → .552924 |
| Both (525) | reference → weighted | 372 → 374 (70.86% → 71.24%) | .380774 → .382086 | .564586 → .565637 |
| Both (525) | reference → weighted, fixed learner family | 372 → 372 | .380774 → .380804 | .564586 → .564625 |
| Directly affected (24) | reference → weighted, fixed learner family | 18 → 18 | .350437 → .350574 | .518759 → .519024 |

Brier is the sum over classes, twice the binary one-probability Brier. Calibration and learner choice only use earlier seasons. The adaptive candidate selected an ensemble over logistic in 2025–26; its two added hits disappeared when the learner family was held fixed. No winner picks improved in the 24 matches whose workload input actually differed. All pooled adaptive 95% date-block intervals include zero. The proper scoring rules did not improve; no production promotion or re-recording.

The [machine-readable result](results.json) records league input SHA, exact script SHA, per-season metrics and paired date-block comparisons. Reproduce with the repository's pinned dependencies:

```sh
PYTHONPATH=src:. python scripts/evaluate_bsl_overtime.py --output /tmp/bsl-overtime.json
```
