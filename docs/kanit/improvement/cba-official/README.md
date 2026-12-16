# CBA official-source coverage pilot (round 11)

The [official schedule](https://www.cbaleague.com/data/#/games) shows eight
completed regular-season games on December 8–9 (China local date) and two
not-yet-started games on December 10 at the time of observation. All eight
scores agreed with [Sina](https://cba.sports.sina.com.cn/cba/schedule/all/?dpc=1)
and [365Scores](https://www.365scores.com/zh/basketball/match/cba-5911/shanghai-sharks-shanxi-brave-dragons-17562-17564-5911).
This does not assume the secondary sites have independent feeds. The
[official standings](https://www.cbaleague.com/data/#/rank) identify 20
clubs; the snapshot records a manual one-to-one proposal against the
existing archive catalog, including separate Beijing and Zhejiang clubs.

The reviewed archive at `84f62c0` has 25 games labeled 2026–27 through
October 21 only. The pilot does **not** measure the entire intervening gap.
Run the read-only local audit with project dependencies:

```sh
python scripts/audit_cba_official_snapshot.py --snapshot docs/kanit/improvement/cba-official/round11-snapshot.json
```

Expected on that archive: **8 missing finals, 2 scheduled controls, 0
already matched, 0 archive conflicts**. A same-day pair with reversed
orientation, different scores, or duplicate archive rows is a conflict
(exit 1), not a safe gap. Invalid snapshot data is refused (exit 2).
Regulation, venue, minute-level timing, or quarters are not inferred.

The fixture is a manually reviewed observation, not a new production feed.
The official match page can briefly render the previous day's cards when
the selected date changes; verify the date printed on each card, not just
the date picker. Snapshot time establishes no original final-publication
time. No undocumented endpoint or automatic retrieval was adopted; a
supported feed and its allowed use were not verified. The tool performs no
network I/O and makes no archive, training, prediction or production changes.
