# KBL live calendar: 168-hour New Year coverage

**Evidence type:** official schedule replay with a simulated future clock. This is a feed coverage fix, not an observed January outage, a model change, or a prediction backtest.

At `2026-12-31T06:30:00Z`, the scheduled refresh would formerly fetch only the 2026 calendar year. The December 8 captures of the public KBL JSON feed were replayed with the same clock and cutoff, through `2027-01-07T06:30:00Z`. The one-request collector keeps the existing current-year finals scan and a seven-day prior-year overlap during the first January week. Its inclusive source dates use Korea time; its fixture cutoff uses UTC.

| Schedule replay | KST source dates | Eligible scheduled games |
| --- | --- | ---: |
| Existing daily refresh | 2026-01-01 to 2026-12-31 | 2 |
| Draft daily refresh | 2026-01-01 to 2027-01-07 | 12 |

The old set (S49G01N126–127) is contained in the draft set (S49G01N126–137). S49G01N138 was on the last requested KST day but after the exact cutoff. The first previously missed fixture, [Wonju DB versus Changwon LG](https://kbl.or.kr/match/preview/20270101/S49G01N128), was listed for January 1, 05:00 UTC (14:00 Seoul, 08:00 İstanbul), before the ordinary 06:30 UTC refresh. Schedules can change.

The December 8 replay used [the former KBL request](https://api.kbl.or.kr/match/list?fromDate=20260101&toDate=20261231&seasonGrade=1) (SHA-256 `b24c2975e71361047f207586fe3899a71fb280cbfdcda746783890a8cbc7b750`) and [the extended request](https://api.kbl.or.kr/match/list?fromDate=20260101&toDate=20270107&seasonGrade=1) (SHA-256 `a16213c6007603caa77e899f25f45448c7892ecb9a155d4506fe598fcb2a78c4`), using the existing public web routing headers. January rows from a separate short cross-year capture contained 11 scheduled games and zero finals. Ten were within the exact replay window; they could replace the fixture snapshot while the existing finals parquet remained byte-identical. No raw feed, archive, forecast, credentials, or player data are published in this change.

Automated regressions verify daily horizon forwarding; midnight in Seoul while UTC is still in December; exact start/end bounds; correct IDs and result/fixture separation; unchanged outputs on empty, malformed, duplicate, out-of-range or timed-out feeds; and zero-final refresh only with an existing KBL archive. A structurally valid but incomplete source snapshot cannot always be detected. No new results or forecasts were written to the repository, and JP/PBA keep their existing ingestion behavior.

A separate current-clock run on December 8 fetched all three KBL endpoints directly and refreshed an isolated copy: the source window contained 227 verified final rows (including existing IDs), the merged archive exposed 2,606 finals, and the 168-hour schedule exposed 11 upcoming fixtures. This is separate from the simulated 12-game New Year replay.
