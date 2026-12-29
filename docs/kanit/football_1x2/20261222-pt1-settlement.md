# PT1: two-game pregame benchmark, settled

Both matches from [the published, pregame benchmark #249](https://github.com/Bluetwinklez/basketbol-tahmin/pull/249) now have agreeing regulation-time finals in Liga Portugal and ESPN. No rows were added or removed after results.

| Game | Official final |
|---|---:|
| [Braga–Académico](https://www.ligaportugal.pt/match/20262027/ligaportugalbetclic/15/4) | 3–2 |
| [Sporting–Estoril](https://www.ligaportugal.pt/match/20262027/ligaportugalbetclic/15/9) | 3–1 |

| Same two matches | Correct | Brier | Log loss |
|---|---:|---:|---:|
| Frozen production reference | 2/2 | .234116 | .489151 |
| Archived source benchmark | 2/2 | .114275 | .312747 |

The second arm used a **later** but still pregame snapshot (22 Dec 13:48 UTC instead of 16 Dec). It assigned more probability to the two winning home teams. Two observations and different information times cannot establish an improved model, better calibration, or a higher hit rate. These results remain separate from the newer production odds archive and the registered rating-stack pilot. Both original games are pending on the pinned production snapshot; no live ledger edits or new forecast.

Pinned live card: football 259/507 (51.08%), basketball 520/774 (67.18%).
