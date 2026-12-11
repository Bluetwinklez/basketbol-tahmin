# NBA pregame input-freshness shadow: December 10 ET

This is a prospective research extension of #148, not recommendations or a model promotion. Both arms use identical code and the same 13 confirmed regular-season fixtures, matched exactly by ordered teams and UTC tip against the NBA and ESPN, with independent provider identifiers. The selected model is checked per pair. Neutral, duplicate, incomplete, stale or already-started slates are rejected. Scheduled tip ranges from December 11 at 00:00 to 03:30 UTC.

- Reference: tracked archive with three 2026–27 NBA openers.
- Candidate: same archive plus 337 matched finals through December 7 ET and the two exact December 8 ET semifinals. The semifinal scores, ordered teams, time, venue and completion are checked across both sources. The December 9 ET NBA calendar and ESPN board independently showed zero games.
- Forecast estimates only use history from earlier UTC days than the tip. Supplemental finals were collected before this pregame run; that does not claim historical publication times for each backtest date. No projected lineup, market or injury inputs are added. Archive files, prior frozen records and production defaults are untouched.
- Settlement must use these exact frozen game rows and independent official finals, not new forecasts or mutable source IDs. Compare paired Accuracy, binary Brier and Log Loss with score errors reported separately. Do not treat a small single-day sample as promotion evidence.

Sources: [NBA slate](https://www.nba.com/games?date=2026-12-10), [ESPN slate](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261210). The immutable JSON holds source hashes, collection/recording times and both probability arms. The script uses local captures and prints to stdout; do not rerun to replace the receipt after the fact.

## Settlement

The scoring command checks the SHA-256 of the immutable JSON before reading any final sources. It requires all 13 original NBA/ESPN IDs and exact ordered teams, venue, scores and scheduled UTC times. NBA's explicit end time must follow tip and be no later than either fetch. The command prints a separate result only after all validations succeed. Do not rerun the forecast or treat a missing or postponed game as a loss.

```sh
PYTHONPATH=src:. python scripts/settle_nba_slate_shadow.py ESPN.json NBA.html \
  --espn-captured "$ESPN_CAPTURE_UTC" --nba-captured "$NBA_CAPTURE_UTC" > /tmp/nba-slate-settlement.json
```

Validation on December 9 UTC: the live December 10 ET boards still confirmed 13 upcoming games; settlement returned no metrics. The shared scoring path reproduced all previously recorded metrics for both December 8 ET semifinals using fresh, independently dated NBA and ESPN final boards. That control is not a result for this slate.

## Verified settlement: all 13 games

The original pregame receipt still has SHA-256 `1d17ddf772f3a7fbd541770bd6de0b880b09108c4eae252a3d39cccf77b388b3` and was not edited. The [NBA board](https://www.nba.com/games?date=2026-12-10) and [ESPN scoreboard](https://www.espn.com/nba/scoreboard/_/date/20261210) corroborated all 13 finals, including the exact ordered teams, scheduled tips, and non-neutral venues. The last official end was 06:00:19 UTC on December 11, before both result captures. Per-match errors, timestamps, source URLs and hashes are in [the separate settlement receipt](20261210-et-settlement.json).

| Metric | Reference input | Fresher input |
| --- | ---: | ---: |
| Winner accuracy | 5/13 (38.46%) | 7/13 (53.85%) |
| Brier (lower is better) | 0.294977 | 0.292445 |
| Log Loss (lower is better) | 0.786846 | 0.795183 |
| Total points MAE | 14.037 | 13.187 |
| Margin MAE | 16.389 | 15.980 |

The two winner-pick differences both favored the fresher input (Brooklyn over New Orleans, Houston over the Clippers). Both arms used identical model code. This is one small prospective slate, not a historical backtest or proof of a reliable gain. Log Loss worsened even though winner accuracy, Brier and point errors improved. No model promotion, main-branch change or forecast rewrite.
