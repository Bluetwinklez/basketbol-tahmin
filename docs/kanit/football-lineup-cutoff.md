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

Both passes demonstrate mechanics, not league-wide coverage, performance gain or an accuracy estimate. The league's City–Chelsea list displayed Emmanuel Emegha as a starter and Danny Welbeck among substitutes; a predicted XI listing Welbeck as starting would have been a distinct input. No production or shadow forecasts were created or altered in this check. The official TFF detail format is suitable for later checking, but no before-cutoff Turkish capture was available for this report.
