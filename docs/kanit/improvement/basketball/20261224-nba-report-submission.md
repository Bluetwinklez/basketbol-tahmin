# NBA submission availability: 25 December slate

Research only. The existing injury replay had 74 matches with no player row
for one team; that cannot distinguish no reported injury from a team that
has not submitted. The current publisher parser returns zero player rows
from this morning's real report. Zero player rows is not a healthy roster.

Pinned main `876b8c8ed80e6a44d3e318a1cba0a5bf1247a4e7`.
[Official report, 05:45 ET on December 24](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-24_05_45AM.pdf)
was downloaded at 10:49:23 UTC; independently audited at 10:52:15 UTC,
strictly before all five scheduled games. Its SHA-256 is
`a2697373212c2fe9606ee9fb57c6ddec2a157b4529511fc5e3b8709953bbdc03`.
The 04:00 ET report also has ten explicit not-submitted markers.

The separate submission audit uses Eastern game date and ordered teams to
join the independent scheduled event IDs (date 2026-12-25 ET). It does not
guess AM/PM from the report's game-time column.

| Event | Away @ home | Scheduled UTC | Away/home submission |
|---|---|---|---|
| 401909097 | SAS @ NYK | Dec 25 17:00 | both not submitted |
| 401909098 | MIA @ BOS | Dec 25 19:30 | both not submitted |
| 401909099 | PHI @ LAL | Dec 25 22:00 | both not submitted |
| 401909100 | OKC @ MIN | Dec 26 01:00 | both not submitted |
| 401909101 | DEN @ GSW | Dec 26 03:30 | both not submitted |

All 5 fixtures retained, 10/10 explicitly not submitted, 0/5 with both
teams' submissions evidenced. No player absence, probability update or
accuracy conclusion. The existing model and injury-replay epoch are unchanged.

Parser validation also used the [December 23 09:00 ET official PDF](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-23_09_00AM.pdf),
retrieved retrospectively for format testing only (SHA-256
`d899d742cd6e29bf8741360dcf2c35dbabd5652ab477ed3a9a638e36dd399dfb`).
Its eight pages yielded 30 team states: 24 with player listings and 6
explicitly not submitted. No game results were evaluated. Explicit
no-injury markers are covered synthetically, not observed in these PDFs.
A listed player is not proof of completeness of a team's report.

Next, repeat on newer reports, retaining missing-team and not-submitted
states and every fixture. For a future feature challenger, fall back to the
unchanged base when either team is missing or not submitted; use only a
separately preregistered fixed cutoff and lagged player history, not actual
participants or retrospectively fetched reports. Do not automatically
activate the failed earlier injury model.

```sh
python -m scripts.audit_nba_report_submission --pdf REPORT.pdf \
  --fixtures data/schedules/NBA.json --date 2026-12-25 \
  --output /tmp/new-submission-receipt.json
```

[Receipt](20261224-nba-report-submission.json).
