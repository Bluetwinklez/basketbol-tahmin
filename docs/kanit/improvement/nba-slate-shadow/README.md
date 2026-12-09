# NBA pregame input-freshness shadow: December 10 ET

This is a prospective research extension of #148, not recommendations or a model promotion. Both arms use identical code and the same 13 confirmed regular-season fixtures, matched exactly by ordered teams and UTC tip against the NBA and ESPN, with independent provider identifiers. The selected model is checked per pair. Neutral, duplicate, incomplete, stale or already-started slates are rejected. Scheduled tip ranges from December 11 at 00:00 to 03:30 UTC.

- Reference: tracked archive with three 2026–27 NBA openers.
- Candidate: same archive plus 337 matched finals through December 7 ET and the two exact December 8 ET semifinals. The semifinal scores, ordered teams, time, venue and completion are checked across both sources. The December 9 ET NBA calendar and ESPN board independently showed zero games.
- Forecast estimates only use history from earlier UTC days than the tip. Supplemental finals were collected before this pregame run; that does not claim historical publication times for each backtest date. No projected lineup, market or injury inputs are added. Archive files, prior frozen records and production defaults are untouched.
- Settlement must use these exact frozen game rows and independent official finals, not new forecasts or mutable source IDs. Compare paired Accuracy, binary Brier and Log Loss with score errors reported separately. Do not treat a small single-day sample as promotion evidence.

Sources: [NBA slate](https://www.nba.com/games?date=2026-12-10), [ESPN slate](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261210). The immutable JSON holds source hashes, collection/recording times and both probability arms. The script uses local captures and prints to stdout; do not rerun to replace the receipt after the fact.
