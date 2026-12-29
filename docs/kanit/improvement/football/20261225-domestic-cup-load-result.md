# England cup workload result — rejected

Predeclared at `2175f24f1bc0ac0042087281ed2c22fd2d80b020`, before any scoring. The first run encountered a JSON NumPy integer serialization error; `9d93cf9f75732236d7515c2fe1a7c255c99c1728` fixed only counts/output atomicity and added a test, not metrics, features, fit, population or decision rules. [Protocol](20261225-domestic-cup-load-protocol.md) · [Source receipts](20261225-domestic-cup-load-source.json) · [Metrics and confusion matrices](20261225-domestic-cup-load-result.json).

| Same fixtures | N | Raw opponent model | League-calendar control | + domestic cup calendar |
|---|---:|---:|---:|---:|
| Pooled | 1,874 | 925 (49.36%) | 927 (49.47%) | 933 (49.79%) |
| Premier League | 760 | 407 (53.55%) | 405 (53.29%) | 411 (54.08%) |
| Championship | 1,114 | 518 (46.50%) | 522 (46.86%) | 522 (46.86%) |
| 2023–24 | 937 | 468 (49.95%) | 468 (49.95%) | 474 (50.59%) |
| 2024–25 | 937 | 457 (48.77%) | 459 (48.99%) | 459 (48.99%) |

| Pooled metric | Raw | Control | Cup |
|---|---:|---:|---:|
| Log loss | 1.011101 | 1.012159 | 1.014283 |
| Multiclass Brier | 0.605249 | 0.606303 | 0.607508 |

Cup vs matched control: +6 correct, +0.320 pp accuracy (95% day-block interval −0.112 to +0.765 pp); log loss **worse** +0.002124 (−0.001671 to +0.006323), Brier worse +0.001205. Championship proper scores worsen: log loss +0.003108 (95% interval +0.000379 to +0.006164) and Brier +0.001992. In all 462 actual draws, no arm correctly identifies a draw as highest probability. Accuracy gain is not established; the preregistered acceptance gate fails. No deployment.

The eight CC0 cup files have 924 listed fixtures, 923 completed and one explicitly cancelled. All league clubs in all four seasons matched the both domestic competition inventories without ambiguous normalized identities. Only earlier calendar dates enter features. Domestic cup records cannot determine player workload and omit UEFA/international competitions. The full repeated historical experiment is not a new live outcome. Existing 1X2 scorecard unchanged 259/507 (51.08%); basketball 544/818 (66.50%). No older forecasts, model defaults, or registered experiments changed.

Validation: two complete runs byte-identical (full result SHA-256 `8440c384bf5ee57359749675d2c817a27aa71b2f8e3b69320c07d4c0c183ebee`; canonical rows hash in metrics file). 1,209 locked tests passed (22 existing warnings), three targeted tests passed, Ruff green. Existing scorecard Markdown exact, JSON recursively equal within 1e-14 absolute float tolerance.
