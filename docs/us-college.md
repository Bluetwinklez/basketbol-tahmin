# US college basketball, men (NCAAM): retrospective test

Fixed on 1 January 2027, before any row of the source was fetched. Retrospective only: nothing here serves a forecast, and no prediction module changes.

## Source and publication limit

- [CollegeBasketballData API](https://api.collegebasketballdata.com/): `/teams`, `/games` and `/lines`, with a key from the environment.
- Its terms bar republishing raw data in bulk, and this repository is public. Raw rows, per-game scores, lines and predictions are never committed, cached, logged or uploaded. Only aggregates and counts leave the run, and any cell with fewer than 10 games shows its count only.
- Since the live archive was added (January 2027), the sentence above holds for everything readable. Raw rows are also kept encrypted in the Actions cache; see [Private archive](#private-archive).
- Requests: at most 120 a run, retries included. Each season has five date windows. A response with 3,000 rows is an error, because the source cuts there.

## Sample

- Seasons 2018-19 to 2025-26 (completed) and 2026-27 to date. The source calls 2025-26 "2026"; the code checks `seasonLabel` on every row.
- `walk_forward` needs two earlier seasons, so 2018-19 and 2019-20 are history only. Scored completed seasons: **2020-21 to 2025-26**. 2020-21 was short; it stays in and every season is reported.
- Only final games between two teams that have a conference in the `/teams` result of that season (Division I). Other final games are dropped from the history too and counted. An independent without a conference is dropped by this rule.
- Preseason games and games whose `gameType` names an exhibition are dropped and counted. Games without a final status are counted.
- Neutral games stay in the history with `tarafsiz_saha=True` and are not scored; their number is reported.
- The run stops, before any metric, on: a duplicate game or team id, a missing, non-positive or equal score in a game that would be used, a time without a zone, a season label or status it does not know, a game outside its requested window, or a Division I team count outside 300 to 400.

## Method

Unchanged `competition_model.walk_forward('NCAAM', frame)`: for each season, coefficients from seasons before the previous one, spread and feature set from the previous season. Neutral games are in those fits, with the home feature at zero. Non-neutral games of the test season are then scored.

Baseline: the home win rate of all non-neutral games in the history on earlier UTC days. Always-home picks the home side every time.

### The day cutoff

Features, the low-history flag and the baseline use only games of earlier UTC days. In winter a game at 19:00 Eastern starts at 00:00 UTC of the next day. This has two effects:

- **Lost information, not a leak.** Two games of one team on consecutive US days can share a UTC day. The first is then withheld from the second, and rest days can be off by one.
- **A small look-ahead in league averages.** A game that starts at 23:30 UTC is not finished at 00:00 UTC, but counts as the day before. A team cannot play twice at once, so no team's own rating, form or rest contains a result that was unknown at its tip-off. Only league-wide numbers can: average points, average home margin and the baseline home rate. The home margin averages thousands of games, so one evening moves it by about a hundredth of a point or less. The points level is a faster average and can move by around a point; it enters the margin model only through the expected-total features, equally for both teams. The target game's own result is never used.

The prediction modules are not changed for this. The run reports how many scored games start between 00:00 and 03:00 UTC and how many team games share a UTC day with an earlier game of the same team.

## Serve bar

On all scored games of the completed seasons together, all three:

1. At least 500 games.
2. Log loss below the baseline: the paired 95% interval of model minus baseline (10,000 resamples of UTC match dates, seed 20261222) lies below zero.
3. At least as many correct picks as always-home.

## List bar

A pick is a game whose favourite has a probability of at least 75%. Both:

1. Scored completed seasons together: at least 100 picks, Wilson 95% lower bound at least 70%.
2. 2025-26 plus 2026-27 to date: at least 20 picks, at least 70% correct.

The second condition is the only place where 2026-27 counts. Everywhere else that season is reported apart and decides nothing.

## Reported, deciding nothing

- Accuracy and losses by season and by part of the season (November and earlier, December, January, February, March and later). Months are pooled over seasons so that no cell describes single games.
- Picks at 75%, 80% and 85%, and calibration of the home probability in 10-point bins.
- On games with both moneylines: the market's probability without its margin (median over providers) against the model on the same games. The time of these lines is not known. They are possibly closing lines, which know more than a forecast made earlier, so this comparison flatters the market.

## One run

One run decides. A failed bar is not retried this season. A crash or a data defect found before any metric is printed may be fixed and the run repeated; that is then stated here. The script prints and writes metrics only as its last step.

## Result

Run once on 1 January 2027 ([run](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/53162559832), 85 API calls). **Both bars passed.** All numbers: [summary](kanit/us_college/summary.md), [result.json](kanit/us_college/result.json).

- Serve bar: 28,280 scored games in six completed seasons. Accuracy 72.4%, always home 64.1%. Log loss 0.5318 against 0.6529, difference -0.1212 [-0.1265, -0.1161].
- List bar: 10,451 of 12,080 picks at 75% were right, 86.5% [85.9%, 87.1%]. In 2025-26 and 2026-27 to date: 3,016 of 3,455, 87.3%.
- On 26,728 games with both moneylines the market was better: 73.0% and log loss 0.5242, against 72.0% and 0.5387 for the model.

This is retrospective evidence. Division I has many uneven games, so a high hit rate at 75% says more about the fixtures than about an edge over the market. November and December games are the easiest; from January to February accuracy is about 70%.

Passing allows the league to be served and listed. Neither is built yet.

## Private archive

A live forecast needs the history every day, and 54 calls a day would break the limit of 1,000 a month. The `ncaa` job of the [sports-data workflow](../.github/workflows/sports-data.yml) therefore keeps one archive of final games since 2018-19, the Division I teams of each season and the games of the last window without a final.

- **Encrypted cache.** The archive is sealed with AES-256-GCM before it is written. The key is derived from `CBBD_API_KEY`, which must have at least 32 characters. Pull requests from forks can restore a cache of this repository, so the ciphertext counts as public. Only sealed files go into the cache. Nothing is committed, logged or uploaded except [counts](../data/ncaa_ledger).
- **Daily update.** One `/games` call from 3 days before the last update to 2 days ahead, rounded to whole UTC days, and one `/teams` call at the start of a season. The window starts earlier after missed updates, or while an older game still has no final, by at most 30 days. Such a span holds well under 3,000 rows: every completed season was fetched in windows of 26 days or longer, and each stayed below. After more than 27 days without an update the archive is rebuilt.
- **Corrected finals.** A stored final is never overwritten. When the source later shows another score, team, time or site for it, or reopens it, the stored version stays, `changed_finals` counts it and the run warns. The update goes on, so one correction cannot block the league. A rebuild takes the source's version.
- **Defective rows.** A row with an unknown status, a missing score or a similar defect is left out and counted. More than 5 plus 1% of a response stops the run, because the format has then probably changed.
- **Rebuild.** A missing, unreadable or damaged archive is fetched again in full, 52 to 60 calls.

### Call budget

[`budget.json`](../data/ncaa_ledger/budget.json) holds the calls of the calendar month (UTC). Each run adds the most it can use, retries included, before its first request: 8 for an update, 60 for a rebuild. Unused calls are not given back. An update is refused from 950 on. A rebuild is refused when it would pass 900, or within 7 days of the last attempt, successful or not.

The job has no write access; the `refresh` job publishes the count. A sealed copy is also saved to the cache, and no request is made until that copy is confirmed there. The next run uses the higher count and the later rebuild of the two. A failed refresh, a lost artifact or a second run in a day therefore cannot hide calls. If neither copy can be read, nothing is fetched until `budget.json` is restored in a pull request.

January 2027 starts at 85, the calls of the retrospective run. Runs of [research.yml](../.github/workflows/research.yml) are not counted automatically.

To allow a rebuild before the 7 days are over, set `last_rebuild_utc` to `null` in a pull request and delete the `ncaa-budget-v1-*` caches. To force a rebuild, delete the `ncaa-archive-v1-*` caches.

A failure of this job is shown as a warning and in `data/ncaa_ledger/latest.json`. It never stops the other leagues and does not turn the run red, because a red run would make the backup schedule repeat the whole refresh.
