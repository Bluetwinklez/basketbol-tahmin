# NBA December 21–22: exact terminal wallclocks corroborated by gamebooks

**Separate research preview, not a change to the original strict clock gate or the production scorecard.**

Pinned main `85937d4b35d9736c86827cad64cbe86d0ac6117c`. All 13 predeclared NBA fixtures from the complete December 21 and 22 Eastern-time slates (ESPN IDs 401910159–171) match immutable original forecasts and native accepted finals. These include all ten previously held in #248, and the three additional December 22 games. No game chosen by its outcome.

NBA's official `statsdmz.nba.com` scorer's final-box PDF was retrievable for all 13 (HTTP 200). Each has ordered teams, exact four-period scores and game duration to the minute. ESPN's independently captured summary has explicit wallclockAvailable, opening jumpball at 12:00, four ending-period markers and an end-game marker at 0.0. Every cumulative period score agrees with the official gamebook. All 13 ESPN first-jump-to-terminal elapsed durations match the NBA gamebook's whole-minute duration exactly after dropping seconds. The official NBA CDN requested for the three new fixtures returned 403; exact NBA-origin UTC action times remain unverified. The ESPN clock evidence is genuinely new corroboration, not proof the NBA PDF contains absolute event times. Some mid-game ESPN wallclocks run backwards after corrections; the first and terminal times remain stream extrema, period markers strictly ordered.

| ESPN event | NBA gamebook | Official final H–A | ESPN jump UTC | ESPN terminal UTC | NBA duration |
|---|---|---:|---|---|---:|
| 401910159 | [0022600410](https://statsdmz.nba.com/pdfs/20261221/20261221_PHICHA_book.pdf) | 107–96 | 00:10:18 | 02:30:19 | 2:20 |
| 401910160 | [0022600411](https://statsdmz.nba.com/pdfs/20261221/20261221_NYKCLE_book.pdf) | 107–100 | 00:11:03 | 02:27:26 | 2:16 |
| 401910161 | [0022600412](https://statsdmz.nba.com/pdfs/20261221/20261221_SACORL_book.pdf) | 136–103 | 00:10:44 | 02:29:27 | 2:18 |
| 401910162 | [0022600413](https://statsdmz.nba.com/pdfs/20261221/20261221_PORBKN_book.pdf) | 112–95 | 00:40:46 | 03:03:38 | 2:22 |
| 401910163 | [0022600414](https://statsdmz.nba.com/pdfs/20261221/20261221_CHIMIA_book.pdf) | 128–122 | 00:41:44 | 03:11:52 | 2:30 |
| 401910164 | [0022600415](https://statsdmz.nba.com/pdfs/20261221/20261221_PHXMIN_book.pdf) | 113–119 | 01:10:42 | 03:34:04 | 2:23 |
| 401910165 | [0022600416](https://statsdmz.nba.com/pdfs/20261221/20261221_MEMNOP_book.pdf) | 90–102 | 01:10:25 | 03:25:48 | 2:15 |
| 401910166 | [0022600417](https://statsdmz.nba.com/pdfs/20261221/20261221_MILSAS_book.pdf) | 118–103 | 01:10:27 | 03:20:20 | 2:09 |
| 401910167 | [0022600418](https://statsdmz.nba.com/pdfs/20261221/20261221_INDLAL_book.pdf) | 109–108 | 03:10:21 | 05:24:51 | 2:14 |
| 401910168 | [0022600419](https://statsdmz.nba.com/pdfs/20261221/20261221_DENLAC_book.pdf) | 88–126 | 03:40:23 | 05:49:04 | 2:08 |
| 401910169 | [0022600420](https://statsdmz.nba.com/pdfs/20261222/20261222_TORWAS_book.pdf) | 109–102 | 00:12:06 | 02:40:31 | 2:28 |
| 401910170 | [0022600421](https://statsdmz.nba.com/pdfs/20261222/20261222_DETOKC_book.pdf) | 117–127 | 01:12:38 | 03:38:07 | 2:25 |
| 401910171 | [0022600422](https://statsdmz.nba.com/pdfs/20261222/20261222_DALGSW_book.pdf) | 118–128 | 03:46:04 | 06:00:26 | 2:14 |

All listed wallclocks fall on Dec 22 UTC for the first ten and Dec 23 UTC for the last three.

| Metric | Original | Venue candidate |
|---|---:|---:|
| 13-game accuracy | 5/13 (38.46%) | 5/13 (38.46%) |
| Brier | .264734 | .264116 |
| Log loss | .720732 | .719203 |
| Dec 22 Eastern three-game accuracy | 0/3 | 0/3 |
| Dec 22 Brier | .404294 | .400837 |
| Dec 22 log loss | 1.013335 | 1.005598 |

The candidate does not improve winner accuracy. All three newest games miss in both arms. This small probability improvement does not justify promotion. All thirteen finals were already scored in native production; new native settlements = 0. The prior strict experiment remains **45/114**, reference 27/45 versus candidate 26/45, because the independent NBA-origin absolute UTC action clock is still not established. Do not append this alternate evidence to it. Preserve the new evidence tier separately if later registered. Current published live rates: football 259/507 (51.08%), basketball 524/782 (67.01%).

Reproducibility: original public scorer PDF and ESPN capture bytes retained locally with SHA-256 and timestamps in the receipt. Re-extract first pages with pdftotext; exact team names, ordered period totals, unique terminal markers, chronology and duration checked. No raw PDF, player data or play stream committed.

```sh
PYTHONPATH=src:. python scripts/audit_nba_gamebook_clock_preview.py . /path/to/captures
```
