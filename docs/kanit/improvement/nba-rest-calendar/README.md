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

## Pre-tip verification

Before freezing the first five eligible fixtures, fetch fresh NBA and ESPN boards for December 10–14 ET, and put the UTC timestamp **after each successful download** in its companion file (e.g. `nba-20261213.time` and `espn-20261213.time`). The preflight rejects captures older than 90 minutes and never issues a receipt at or after any target tip.

```sh
PYTHONPATH=src:. python scripts/preflight_nba_rest_shadow.py /path/to/fresh-snapshots \
  docs/kanit/improvement/nba-rest-calendar/20261214-22.json 2026-12-14 \
  --output preflight.json
```

The preflight matches both providers, checks that the latest eligible prior IDs did not change, verifies both final states and scores, and uses official **actual** prior tips and final times. A change in the short-rest side, unsettled prior or missing timestamp blocks the entire selected day's receipt. The receipt includes timing, identities and evidence hashes but no predictions. Keep it separate from a later pre-tip comparison using the same fresh Elo baseline and the frozen research coefficient from #154.

On December 11 before the candidate slate, the validator accepted nine earlier NBA finals with documented official start/end and matching ESPN scores, rejected four still-live games, and refused to create any receipt for the first five candidates because their prior games were not final. Ten regressions cover the timing, freshness, final and identity gates.

## Record the paired forecasts

Once the day is eligible, capture both boards from the season opener (October 20 ET) through the target date, one file per source and date, with the same timestamp companions. The recorder accepts all earlier dates only when both sources match their complete event boards and agree on regular-season finals. Historical games whose precise end time is absent may enter Elo only as confirmed finals observed before the prediction; no missing end time is fabricated. The immediate rest priors still require exact actual tips and ends. The target Eastern date's scores do not enter Elo.

```sh
PYTHONPATH=src:. python scripts/record_nba_rest_shadow.py /path/to/fresh-snapshots \
  docs/kanit/improvement/nba-rest-calendar/20261214-22.json 2026-12-14 \
  --output pregame-rest-20261214.json
```

Both arms use one common fresh-input Elo history and cutoff, with the parameters verified from #154. Only the candidate adds the prepublished fixed logit coefficient (0.2789810801434027, signed against the short-rest side). No fitting or winner scores are produced here. An incomplete prior date, a changed manifest, or reaching the earliest game by the time the file is ready prevents recording. The output is exclusive-create, research only. Verify the receipt and commit it before the first tip. Tested with 13 actual dual-source prior finals from Dec 10 ET and a synthetic outcome-leakage control; this is not yet a target-day record or a measured accuracy benefit.


## December 14 recording attempt: source conflict, no frozen pairs

Refreshed 112 of 112 NBA.com and ESPN boards covering October 20–December 14
ET. All five prespecified candidates passed actual prior tip/end verification
at 22:46:04 UTC, before the first target's December 15 00:00 UTC tip. The
preflight receipt SHA-256 is
`87c905d87e9786fa424c2539e80459b1ed60ff053072183ec302b4321fbf7aad`.

The full Elo recording stopped on the October 20 ET opening board.
[Official NBA event 0022600003](https://www.nba.com/game/okc-vs-sas-0022600003)
and [ESPN event 401909090](https://www.espn.com/nba/game/_/gameId/401909090)
match on ordered clubs, venue status and the 104–116 final. The NBA board
shows a scheduled tip of 01:30 UTC on October 21 and actual tip 01:52:14
UTC; ESPN's dated board and separate game summary give 01:50 UTC. This
is not an exact scheduled-tip match. The recorder correctly left no
forecast receipt. No events were dropped, times rewritten or coefficient
changed. All 25 focused tests passed. This is a source-integrity result,
not a model or scorecard change.

Separately, the official
[5:30 p.m. ET injury report](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-14_05_30PM.pdf)
fetched at 22:45:46 UTC showed submissions for all ten teams in the five
target games. This is report coverage only, not a model feature and not a
claim that the rosters were injury-free.


## December 15 UTC: actual-clock validation and next slate readiness

This is timing evidence only. Compared the prespecified December 14 ET
fixture IDs to the official NBA actual tip timestamps, with exact NBA/ESPN
scheduled identity and corroborated final status and scores. All five
retained the same unique short-rest side when using actual-to-actual tip gaps.

| NBA ID | Short-rest side | Actual gap (hours) |
| --- | --- | ---: |
| 0022600355 | Away | 27.50 |
| 0022600358 | Home | 28.54 |
| 0022600359 | Home | 26.00 |
| 0022600362 | Home | 26.51 |
| 0022600365 | Away | 25.00 |

Separately, the two December 16 ET targets, [CLE at ORL](https://www.nba.com/game/cle-vs-orl-0022600372)
and [SAS at TOR](https://www.nba.com/game/sas-vs-tor-0022600374), remained jointly scheduled for December 17
00:00 and 00:30 UTC. Both home-side priors had corroborated finals and official actual clocks.
The common visiting-side prior, [SAS at CLE, NBA ID 0022600366](https://www.nba.com/game/sas-vs-cle-0022600366),
was still scheduled at 01:00 UTC December 16 at the Dec 15 22:52 UTC capture. Neither
candidate was eligible for a pregame rest receipt at that check. Recheck after
that prior is final and before the earliest target tips; the full-history
cross-source agreement requirement still applies.

SHA-256 of the local receipt:
`5e224ada0894602d7d948daf895d5cc3480ac922259cd539bed0d65242863d58`.
Fourteen dated boards (NBA.com and ESPN, December 10–16 ET) were captured.
An offline replay verified the above and rejected five corrupted inputs:
duplicate ID, changed scheduled tip, unfinalized past prior, discrepant
scores and impossible final time. No forecasts were constructed after tip
or published; no model, settlement or scorecard changed.

## December 16 UTC: both local preflight candidates pass; no forecasts

Fresh December 14–16 ET boards and the original validator accepted both
fixtures. The shared previous game, [SAS at CLE](https://www.nba.com/game/sas-vs-cle-0022600366),
finished 117–113 to San Antonio. The NBA records actual tip at 01:12:58 UTC
and actual end at 03:48:32 UTC; ESPN corroborates the fixture and final.
The verified away-side gaps to scheduled tip are 22.784 h (CLE at ORL)
and 23.284 h (SAS at TOR). Preflight receipt SHA-256:
`43a81cbe6be26cc9e1cd889cc6d1b7ccf3f390321d92d97af5698b6d857d4415`.

Refetched the opening-day boards, and the unchanged full-history exact-match
gate still rejects October 20 ET. Passing the immediate preflight does not
bypass this requirement. No paired prediction or score was generated, no
historical row was excluded and nothing was promoted.

The separately published December 16 production scorecard added 25 scored
basketball matches. A replay confirmed that the 551 older forecast probabilities
and labels were unchanged; 21 of the 25 new matches were correct. The ten new
NBA winners were rechecked against both providers and eight forecasts were correct.
These are existing in-production forecasts settling, not outputs of this rest experiment.
