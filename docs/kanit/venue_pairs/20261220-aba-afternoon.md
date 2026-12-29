# Three additional ABA finals from the December 20 frozen slate

Research settlement only. The [114-pair manifest](https://github.com/Bluetwinklez/basketbol-tahmin/blob/c7713c725b9c247d0b3f4c931627ffec9b16305e/docs/kanit/venue_pairs/20261218.json) was published before the game day. The complete four-game ABA date slice was verified; 111 was already in the [25-game checkpoint](https://github.com/Bluetwinklez/basketbol-tahmin/blob/13e0f469499fff3e9f1a223e2c2feb2e18a3b22a/docs/kanit/venue_pairs/20261220-aba-111.json), so the updated denominator adds exactly three.

| Event | Official result | Reference | Candidate |
| --- | --- | --- | --- |
| [116](https://www.aba-liga.com/match/116/26/1/Overview/q1/1/home/mega-superbet-partizan-mozzart-bet/) | Mega 79–94 Partizan | Correct | Correct |
| [117](https://www.aba-liga.com/match/117/26/1/Overview/q1/1/home/bc-vienna-dubai-basketball/) | Vienna 67–77 Dubai | Correct | Correct |
| [118](https://www.aba-liga.com/match/118/26/1/Overview/q1/1/home/zadar-u-bt-cluj-napoca/) | Zadar 79–87 Cluj | Incorrect | Incorrect |

All new rows were still pending in the pinned main basketball check at 2026-12-20T12:51:18Z (commit `c1a6858051a4f762c14107bcb473de0c3ea1bf52`). Official event ID, ordered league club IDs, season and scheduled tip match. Four period totals and the terminal play-by-play score agree with the post-match result. Exact actual tip is not asserted. The verifier rejects ambiguous terminal tables and only accepts regulation games in this slice. Capture hashes and timestamps are in the JSON receipt; the raw HTML is not redistributed.

| Cohort | Reference → Candidate accuracy | Brier | Log loss |
| --- | --- | --- | --- |
| New ABA only | 2/3 → 2/3 | 0.152591 → 0.153955 | 0.443234 → 0.446740 |
| Entire paired research checkpoint | 15/28 → 14/28 | 0.235656 → 0.235091 | 0.652116 → 0.651624 |

No new winner changes; 86 of the 114 registered pairs are not yet scored in this strict research checkpoint. The candidate remains behind by one winner, and probability scores worsened on the three added games. No promotion and no production ledger or live-scorecard change.

Reproduce with the exact linked manifest, the local timestamped HTML captures and the linked checkpoint:

```bash
python scripts/replay_aba_venue_sunday.py pairs.json captures 20261220-aba-111.json
```
