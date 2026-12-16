# Frozen 1X2: prior-season team scoreless tendency

Research only, base `0424b52d752eb5941c27e92f5f1ddcb19667b259`. The new
feature is team-level prior-season scoring blanks and clean sheets relative to
what a Poisson distribution with the same prior average would predict. The
reference is the checksum-verified frozen match probabilities and rates.
Use only a fully reconciled 2025/26 regular season ending strictly before
the target freeze. For each side average its scoring-blank residual with
the opposing clean-sheet residual, halve the average, cap at ±0.10 and
use it to adjust the probability of scoring zero. Positive-score mass is
rescaled proportionally; neither rolling target-season outcomes nor test
labels set the adjustment. Freeze-time publication of the current archive
snapshot itself is not established; this is retrospective.

EN2's raw 557 rows include [four officially scheduled playoff
semifinals](https://www.efl.com/news/2026/may/02/sky-bet-efl-play-offs--scheduled-confirmed-/)
and the [Hull–Middlesbrough final](https://www.efl.com/news/2026/may/23/live--sky-bet-championship-play-off-final/).
The audit excludes those five exact ordered identities, not an arbitrary date
range, leaving 552 regular-season games. The initial strict fallback-only EN2
diagnostic yielded 216/429 overall. The stage-corrected replay below activates
52 of the 99 Championship forecasts. FR1/NL1 each have one unverified result
and TR1 has 207; those complete-season checks failed and the model falls back
unchanged for all affected fixtures. No forecast is dropped.

| Scope | Reference correct / n | Candidate correct / n | Brier before → after | Log Loss before → after |
| --- | ---: | ---: | ---: | ---: |
| Overall | 216/429 | 217/429 | .611488 → .612546 | 1.021331 → 1.022802 |
| Premier League | 22/52 | 22/52 | .655481 → .658350 | 1.083275 → 1.086835 |
| Championship | 49/99 | 50/99 | .644887 → .644457 | 1.067493 → 1.066752 |
| Süper Lig | 16/26 | 16/26 | .511393 → .511393 | .880636 → .880636 |

Five picks changed. Still zero first-choice draws out of 112 realized.
215 forecasts received an adjustment; 214 fallbacks remain in the
denominator (103 missing a prior team profile and 111 with an unusable
league archive). Other league correct counts did not change. Do not promote:
one net extra correct pick does not offset the pooled probability degradation
or establish live generalization.

The intended separate shots-on-target source, [Forecast.Zone](https://forecast.zone/data),
advertised the CSVs under CC BY 4.0, but the download endpoints returned
HTTP 503 in this environment. No shot values were used, estimated or substituted.
This replay uses only the existing attributed OpenFootball/club archive
files already in the repo; the generated JSON logs every input hash.

```sh
PYTHONPATH=src:. python scripts/evaluate_football_team_scoreless.py > replay.json
python -m pytest -q tests/test_football_team_scoreless.py
```

Replay SHA-256: `7262ef32833fa0053fcbc45e5d4d693288cbbf64e2c17277879949141c141199`.
No source archive, frozen forecast, scorecard, or production model is modified.
