# Prospective NBA short-rest calendar

[The historical December experiment](https://github.com/Bluetwinklez/basketbol-tahmin/pull/154) used a frozen 6–30 hour **tip-to-tip** window, exactly one short-rest side. Its 106-game holdout improved 70→71 winner picks, but the uncertainty intervals include no change. This is eligibility for a prospective test, not a new training result.

The Dec 10–22 Eastern calendar matched **96/96 events** on exact tip, ordered teams and explicit venue across [NBA.com](https://www.nba.com/games?date=2026-12-14) and [ESPN](https://www.espn.com/nba/scoreboard/_/date/20261214). In the Dec 14–22 target period, both sites scheduled **68 regular-season matches**; both earlier-tip times were available for all 68. **21** have one short-rest side under the published schedule. There are 5 on Dec 14, 2 on Dec 16, 2 on Dec 17, 4 on Dec 19, 1 on Dec 20 and 7 on Dec 21, all ET.

Earliest: [Toronto at Charlotte](https://www.nba.com/game/tor-vs-cha-0022600355), December 15 00:00 UTC (December 15 03:00 TRT). Toronto 27.5 hours, Charlotte 48 hours between scheduled tips. The report includes exact NBA and ESPN IDs for both clubs' earlier games and both sources' raw response hashes. The NBA Cup championship is neutral and outside the regular-season study.

Before freezing any forecasts, refresh both sources; verify the candidate tip and earlier games actually occurred, do not include missing or delayed games, and compute baseline/candidate at the same cutoff using the frozen research coefficient. Evaluate the paired pre-tip forecasts with Accuracy, Brier and Log Loss only after verified finals. The schedule report contains no predictions or outcomes and changes no model, production data, or frozen records.

To reproduce with saved pages, provide NBA `nba-YYYYMMDD.html` and ESPN `espn-YYYYMMDD.json` for December 10–22 (inclusive), from the two dated sources. The reported capture time is the UTC cutoff after retrieving the boards, not a purported provider publication time.

```sh
PYTHONPATH=src:. python scripts/audit_nba_rest_calendar.py /path/to/snapshots 2026-12-14 2026-12-22 \
  --captured 2026-12-11T01:53:00Z --output report.json
```
