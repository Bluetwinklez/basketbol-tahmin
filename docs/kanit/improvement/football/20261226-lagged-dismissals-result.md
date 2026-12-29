# Lagged red-card exposure — 26 Dec 2026

Research only. Preregistered at ff22a7d5f807f42fa1e2c6be298e1606ea3769f8. The first run stopped before metrics because red-card minutes were strings; parser-only correction was committed before scores at 7134394492fa2f707563a8dc6a6436036a4e820c. No outcome-dependent feature changes.

Wyscout CC BY 4.0 [Matches](https://doi.org/10.6084/m9.figshare.7770422) / [Teams](https://doi.org/10.6084/m9.figshare.7765310), pinned same source as #314. Mirror hashes fixed in code; publisher-host downloads were unavailable in that earlier work. Exact join 1,826/1,826 league fixtures, 3,643/3,652 valid individual team records. Held-out 917 matches; 888 known, 29 exact control fallbacks. Training 751/909 complete. No same-date information or target game red cards.

| League | Games | Raw correct | Control correct | Candidate correct | Brier control→candidate | Log loss control→candidate |
|---|---:|---:|---:|---:|---:|---:|
| All | 917 | 496 | 489 | 489 | 0.582477 → 0.583437 | 0.977658 → 0.979963 |
| EN1 | 171 | 93 | 91 | 91 | 0.580404 → 0.579679 | 0.974960 → 0.973096 |
| DE1 | 153 | 76 | 76 | 77 | 0.607351 → 0.604417 | 1.017566 → 1.012828 |
| ES1 | 211 | 119 | 118 | 118 | 0.572038 → 0.573234 | 0.961715 → 0.965603 |
| IT1 | 192 | 110 | 109 | 109 | 0.563166 → 0.565817 | 0.950408 → 0.957624 |
| FR1 | 190 | 98 | 95 | 94 | 0.595422 → 0.599062 | 0.993193 → 0.998200 |

Paired accuracy change 0.00 pp (day-block 95% interval −0.722 to +0.687 pp). Probability scores worsened overall and effects are mixed by league. Both arms 489/917 = 53.33%. Raw baseline 496/917 = 54.09%. Draws correct: 1 → 2 of 226, still inadequate. Reject candidate; no production model, frozen forecasts, or live scorecard changed.

Result SHA256 `8066fae43352a1250c502a1ac607673089ec2ae0c6b49ef6d156823d7f15ced9`; exact repeat, rows SHA256 `e28adf6058f4b362b22482e29dfbfbead36b7d1d15886d4749a20ce529756c96`. Source format correction is unrelated to results.

Final locked suite: 1,254 passed, 22 known warnings; two targeted parser/time regressions passed; Ruff passed. Native main scorecard Markdown matched byte-for-byte and JSON matched at absolute tolerance 1e-14.
