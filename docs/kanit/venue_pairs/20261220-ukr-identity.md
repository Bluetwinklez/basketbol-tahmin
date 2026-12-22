# December 19–20: FBU renumbering and ABA published result

Research only, pinned main `c1a6858051a4f762c14107bcb473de0c3ea1bf52`. The full [#204 preregistered manifest](https://github.com/Bluetwinklez/basketbol-tahmin/blob/c7713c725b9c247d0b3f4c931627ffec9b16305e/docs/kanit/venue_pairs/20261218.json) fixes the original fixture IDs and forecasts before play.

## Ukraine

The [FBU's weekend schedule](https://fbu.ua/news/superlga-ggbet-rozklad-translyacy-19-20-grudnya) lists six games. The official result-only workbook lists exactly six rows in the date range; each matches a frozen pair's ordered teams and timezone-correct scheduled tip, but **all six publisher game numbers changed**.

| Frozen number → result number | Match | Result (home first) |
|---|---|---:|
| N74 → N73 | Rivne – Cherkaski Mavpy | 73–56 |
| N76 → N74 | Kharkiv – Hoverla | 76–49 |
| N77 → N75 | Kyiv-Basket – Khmelnytskyi | 97–91 |
| N78 → N76 | Rivne – Niko-Basket | 81–76 |
| N80 → N77 | Kharkiv – Khmelnytskyi | 83–51 |
| N81 → N78 | Kyiv-Basket – Hoverla | 77–59 |

Joining by game number alone would assign other teams' results. The reviewed preview does not settle any of the six using an inferred alias. Both Volyn games (N75 and N79) are absent; Dnipro–Zaporizhzhia (N73) is also absent in this date range, with no status determination from this workbook. No games removed from the experiment. The [FBU decision](https://fbu.ua/news/bk-volin-ofcyno-povdomiv-pro-pripinennya-uchast-v-superlz-ggbet) separately records Volyn's withdrawal and nullification of its regular-season results for official competition purposes. Five historical Volyn games (3 correct) are in the existing live scorecard. That is a definition/reconciliation issue, not five corrections to prediction performance. Keep the live ledger and historical evaluations unchanged; do not apply any implicit removal.

The workbook comes from the same public federation season export referenced in the original pairs; use `results_only` locally. The checker verifies capture, full manifest, date and ordered teams, records the mismatches and replayed live exposure, and deliberately cannot admit an alias. Next step is to identify a stable official game ID also available in the pregame evidence, and test exact uniqueness and chronology separately.

## ABA

[Game 111](https://www.aba-liga.com/match/111/26/1/Overview/q1/1/home/crvena-zvezda-meridianbet-fmp-mrbit/) ended Crvena Zvezda 97–77 FMP, with the exact canonical match URL, scheduled time, both club IDs, four quarters, terminal play-by-play and final score agreeing. Both arms correctly chose the home team (1/1); no actual-tip wall clock claimed. Same-checksum game was pending in pinned main, so this is not a live settlement. Cumulative #204 is 25/114 scored: reference 13/25 vs candidate 12/25; Brier .245624 → .244827 and Log Loss .677182 → .676210. No promotion. Later ABA games were outside this early match check.

Published live totals remain 454/681 basketball and 243/482 football. No production change.
