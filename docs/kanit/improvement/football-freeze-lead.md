# Football freeze lead and newer form evidence

Replayed the exact main scorecard cohort at `ff15266ca6d0e18e36dfd2ffb0c6d311cbb8a30d`
(cutoff 2026-12-17 22:25:11 UTC). All 429 original top picks and eligibility rules are
unchanged. Lead is the interval from the immutable freeze to the independently verified
kickoff in that frozen record.

| Group | Correct / n | Accuracy | Brier | Log loss |
| --- | ---: | ---: | ---: | ---: |
| All | 216/429 | 50.35% | .611488 | 1.021331 |
| Under 24 h | 0/0 | — | — | — |
| 24 h to under 72 h | 7/11 | 63.64% | .586548 | .983988 |
| 72 h or more | 209/418 | 50.00% | .612144 | 1.022314 |
| At least one newer team final | 101/222 | 45.50% | .641977 | 1.064338 |

"Newer" means another scored fixture of either exact club in the same league whose
independent matching final observation appears at or after original freeze and
strictly before kickoff minus one hour. This is a lower bound based on the available
scored ledger, not a claim that all those finals are independently observable in
real time or that the model would have changed picks. Publisher scores and official
verification retain the same distinction as the live scorecard.

| League | All correct/n | With newer team final correct/n |
| --- | ---: | ---: |
| DE1 | 20/36 | 8/18 |
| EN1 | 22/52 | 12/31 |
| EN2 | 49/99 | 36/75 |
| ES1 | 24/49 | 6/16 |
| FR1 | 20/40 | 10/19 |
| IT1 | 24/51 | 8/19 |
| NL1 | 23/45 | 10/21 |
| PT1 | 18/31 | 7/15 |
| TR1 | 16/26 | 4/8 |

These unpaired lead groups differ in class and league mix. The 7/11 does not establish
a refresh benefit. A follow-up should register the full EN1/EN2 slate before kickoff,
retain the original predictions, and freeze a same-code challenger at T−60 using only
then-observed finals. Use the original forecast if corroborated data or capture is
missing; count all registered matches and compare exact same-match Accuracy, Brier and
Log Loss with matchday-block intervals. This audit did not refit, publish new forecasts,
modify settlements, or claim improvement.

Reproduce: `PYTHONPATH=src:. python -m scripts.audit_football_freeze_lead --output /tmp/freeze-lead.json`.
Exact-base output SHA-256:
`8bd0ac65f659173f9e435454ec6e79377a4c1196af5e2d4b99119eaf389e9cfe`.
