# Championship T−60: six verified results

Research only. The [immutable receipt](https://github.com/Bluetwinklez/basketbol-tahmin/blob/09b065db6e5b606613ab1537778d8d911c9064cd/docs/kanit/improvement/en2-t60-receipt.json) was publicly verified at 13:45:47 UTC, before the 14:00 cutoff and the 15:00 kickoff block. [EFL Match Centre](https://www.efl.com/match-centre/g2647504) showed “SAT 19 DEC FT” for every target match. The exact EFL links, ordered ESPN team IDs, and regulation scores are recorded in the JSON. ESPN independently agreed on all six. No actual whistle timestamps are asserted.

| Official final | Result |
| --- | --- |
| [Burnley–Stoke](https://www.efl.com/match-centre/g2647504) | 3–3 |
| [Derby–Lincoln](https://www.efl.com/match-centre/g2647505) | 1–1 |
| [Middlesbrough–Portsmouth](https://www.efl.com/match-centre/g2647506) | 1–0 |
| [Norwich–Wolves](https://www.efl.com/match-centre/g2647508) | 3–1 |
| [Southampton–Blackburn](https://www.efl.com/match-centre/g2647509) | 3–2 |
| [Wrexham–QPR](https://www.efl.com/match-centre/g2647513) | 2–1 |

| Fixed arm | Accuracy | Three-class Brier | Log loss |
| --- | --- | --- | --- |
| Frozen original | 4/6 (66.7%) | 0.545441 | 0.931884 |
| Later date + ten eligible results | 4/6 (66.7%) | 0.539852 | 0.923886 |
| Later date, original history only | 4/6 (66.7%) | 0.545557 | 0.932128 |

Every arm picked the home side every time: 4/4 actual home wins and 0/2 actual draws. No away wins in this cohort. The refreshed arm improved loss on 5/6 matches and Brier on 4/6; the date-only arm was slightly worse than the original on average. The receipt's ten additional result IDs exactly match preflight: they had already been observed before the original forecasts, but were excluded by their calendar-day training cutoff. This is preliminary evidence for changing how known results become eligible, not evidence that waiting alone improves accuracy. No difficult fixtures excluded, no missing finals, no new model or live-scorecard change.

The offline settlement gate passed three tests covering published-receipt integrity, unplayed matches, and synthetic full-cohort scoring with score/order conflicts withheld. It also passed the real six-match EFL/ESPN replay. Six matches do not justify a production rollout.
