# Football 1X2 pregame lineup evidence gate

This read-only tool measures whether both confirmed starting XIs can be verified **at or before 30 minutes before kickoff**, with a fixed list of target fixtures. It neither fits a model nor writes a forecast. A missing or rejected lineup stays in the denominator. A future paired test must retain the existing reference for those fixtures.

```sh
python scripts/audit_football_lineup_cutoff.py \
  --fixtures cohort.json --observations observations.json \
  --snapshots /path/to/private/snapshots --as-of 2026-12-12T16:52:10Z \
  --output coverage.json
```

Declare each cohort fixture beforehand: `league`, `fixture_id`, exact `kickoff_utc`, `enrolled_at_utc`, `home`, `away`, and the exact official `source_url`. Each normalized observation supplies the same identity and kickoff plus `capture_utc`, `state`, `home_starters`, `away_starters` and `snapshot_sha256`. Write `confirmed_pregame` only after the official publisher displays both confirmed lists for that exact fixture. Record player identifiers in that publisher's namespace. Each capture points to a raw snapshot or a documented rendered transcript stored privately as `<sha256>.evidence`. The hash detects wrong or changed file bytes; it does not independently authenticate manual observations or timezone claims. Do not publish or bulk scrape source material.

Only the earliest eligible capture is selected; later valid lineup changes are flagged, not used to rewrite the earliest record. Simultaneous contradictory starting lists are held. An observation after cutoff or from a different kickoff, mismatched teams, a predicted lineup, missing evidence or duplicate IDs is not live input. Use `pending` before the cutoff for a fixture without eligible input and `missing` afterward. EN1 and TR1 official sources are allowlisted for this pilot.

## Two preselected Premier League source checks, December 12, 2026

| Fixture | Official listing | Exact kickoff (UTC) | Both XIs observed (UTC) | Lead time |
|---|---|---|---|---:|
| Liverpool–Leeds | [Liverpool match centre](https://www.liverpoolfc.com/matches/mens-team/liverpool-v-leeds-united-english-premier-league-20261212), ID 2645342 | 15:00 | 13:55:44.756 | 64 min |
| Manchester City–Chelsea | [Premier League lineups](https://www.premierleague.com/en/match/2645343/manchester-city-vs-chelsea/lineups), ID 2645343 | 17:30 | 16:52:08.369 | 38 min |

Both passes demonstrate mechanics, not league-wide coverage, performance gain or an accuracy estimate. The league's City–Chelsea list displayed Emmanuel Emegha as a starter and Danny Welbeck among substitutes; a predicted XI listing Welbeck as starting would have been a distinct input. No production or shadow forecasts were created or altered in this check. The official TFF detail format is suitable for later checking, but no before-cutoff Turkish capture was available in the initial December 12 check.

## Direct TFF observation, December 13, 2026

The [official Fenerbahçe–Trabzonspor fixture](https://www.tff.org/Default.aspx?macId=317916&pageId=29)
(317916, match code 1133) listed a 16:00 UTC kickoff. In the one-fixture source
check, a signed-out direct TFF HTTP 200 response finished at **15:16:46.386 UTC**,
**43 min 13.614 sec before kickoff** and **13 min 13.614 sec before T−30**.
Two distinct, complete starting XIs (22 different TFF player links) and two
separate bench sections were present; the score fields were blank.

The 149,685-byte private response has SHA-256
`90e472295e7fa2d996682aba4b811a30fd8944624929822a5d65320be11129e9`.
Its final HTTP Date was 15:16:45 GMT, with Age 82 seconds and max-age 120.
These describe a response and do not establish TFF's initial publication time.
A search-rendered view did not show the sections around the same time; a blank
renderer does not negate a valid timestamped source response, or prove the TFF
origin was empty. Other checks made with a different method or after cutoff
are not pooled with this single, preregistered direct capture.

To normalize a direct response offline, add the federation's `tff_match_code`
to the preregistered fixture JSON. Supply the exact effective URL, HTTP status,
and recorded response completion time from your private capture:

```sh
python scripts/normalize_tff_lineup.py --fixture single-tff-fixture.json \
  --html private-response.html --effective-url "$TFF_FIXTURE_URL" --http-status 200 \
  --captured-at "$RESPONSE_COMPLETED_UTC" --output observations.json
```

Then store the same response at the digest-named private evidence path and run
the cutoff audit with the cohort as an array. Keep HTTP timing and custody
records separately. This is an offline parser, not a proof of capture time.
A mismatched match, nonempty score, bad response, wrong kickoff, late capture,
or incomplete/overlapping starters yields no observation. Leave the same
match in the audit cohort and use the existing baseline for missing evidence.
Raw page data is not included here. Result: **1/1** source observations on this
single test; no performance claim, recalibration, or change to forecasts.
