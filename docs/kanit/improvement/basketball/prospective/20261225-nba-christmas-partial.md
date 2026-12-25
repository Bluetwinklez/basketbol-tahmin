# Two official Christmas finals; new official terminal-minute data path

This is an incomplete research receipt for the five previously fixed #311 rotation pairs, not a full-cohort accuracy comparison, live model update or selected recommendation. Pinned main bc93be90342a33112d497e1a333228eecf2138c3. Frozen pregame receipt exact #311 head 31e7bef06ec9c2b81235054b583a8cef4b74c658, SHA256 41f4ceed0c31e5034e2481d8f7c74d121ad99931ac0ff18033b063690bccd69b; no recomputation or altered probabilities.

At actual 2026-12-25 22:44:31 UTC [ESPN board](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261225), two final, one in progress, two scheduled. The official NBA CDN boxscore/PBP returned HTTP 403 and statsdmz scorer PDFs at the attempted paths returned 404. However, the public **official game page HTML** contains `__NEXT_DATA__` with exact game identity, official terminal state/score, per-period totals, and `playByPlay.actions` with explicit timezone-bearing descriptions of period starts/ends (hanaV3). Real HTML captures, not search snippets, at 22:45:00 and 22:45:07 UTC.

| Fixed ID | Official NBA ID and result | Official reported final minute (UTC) | ESPN terminal wallclock (UTC) |
|---|---|---|---|
| 401909097 | [0022600010](https://www.nba.com/game/sas-vs-nyk-0022600010), NYK 91–93 SAS | 19:50 | 19:49:36 |
| 401909098 | [0022600011](https://www.nba.com/game/mia-vs-bos-0022600011), BOS 131–85 MIA | 22:02 | 22:01:51 |

Both official and ESPN ordered teams, event IDs, scheduled UTC starts, final statuses, scores and all four cumulative period scores agree. Each first-period start and four period-end clocks have the same explicit timezone-converted minute to within 60 seconds (10/10 markers, maximum absolute difference 40 seconds). The official site prints minutes only: **not independent exact second confirmation**. No promotion into the stricter #204 cohort or native live card. The two official results agree with both frozen highest-probability classes, but no interim aggregate Brier/log-loss/accuracy read is performed because the fixed five-game comparison remains incomplete.

The remaining three are retained explicitly, not dropped: [PHI–LAL 0022600012](https://www.nba.com/game/phi-vs-lal-0022600012), [OKC–MIN 0022600013](https://www.nba.com/game/okc-vs-min-0022600013), [DEN–GSW 0022600014](https://www.nba.com/game/den-vs-gsw-0022600014). Only when all five corroborate official finals and actual terminal times may the script report its separate five-pair accuracy, binary Brier and log loss; no small-cohort promotion. If any source remains unavailable, preserve coverage and missing reason. `all_five_metrics` is null now. Use the original five #311 pairs and a new capture after last game's actual final. Do not reuse the current incomplete board.

Separate actual late injury source: [Dec 25 5:45 PM ET PDF](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-25_05_45PM.pdf), captured 22:45:55.800369306Z before the final two scheduled games (01:00 and 03:30 UTC). Only these two are eligible for that later pretip observation; compared with 11:45 AM ET, 21→22 listed statuses, Out 17→19, one new Out row and one Questionable→Out. No missing-player-health inference, no change to the earlier #311 forecasts or production injury inputs. Captures and hashes preserved separately; raw source data not redistributed.

Native card unchanged since 18:44:34 UTC: football 261/510 (51.18%), basketball 550/827 (66.51%), BSL 45/60, NBA 62/111. The partial source check is not a native scorecard addition.

Reproduce:
```sh
python scripts/audit_nba_christmas_official.py original-311-pregame.json captures-directory
```
The actual partial receipt SHA256 is 631fb5a64fc2d797e97979e413eceb8e15656416bb82016b574d005d4d38b788 (repeat byte exact). No production merge or changes.
