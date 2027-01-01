# NBA injury report identity safeguards — 25 December 2026

This change fixes data identity, **not** model accuracy. The existing NBA injury
feature remains disabled; the earlier actual-report replay (402 games, 262/402
base vs 253/402 candidate) did not demonstrate improvement. A clean name match
must precede a separate future prospective experiment.

## Reproduction and correction

- The old report matcher silently missed accent variants and selected the last
  lexicographic match ID for ambiguous names. A synthetic regression reproduced
  both incorrect outcomes. Fold Unicode accents, index unique player IDs once,
  and accept only exactly one identity. A collision or unknown name remains
  explicitly unmatched. This does not infer a player from a missing report.
- The old PDF parser retained the last team when a new matchup lacked a recognized
  team, assigning an Out player to a team that was not even in that game. A
  synthetic fixture reproduces it. Reset team context at each matchup and date
  change and reject team IDs outside the matchup. The 37 rows of the real 23:45 ET
  report parse identically before and after this safeguard.
- Both regressions failed on the pinned parent and passed after the fix.

## Measured source validation

On 75 existing report observations, 390 distinct (team, player spelling, Out)
pairs compared against unique historical player names and identities:
313 matched before, 325 after (+12); no previously matched identity was lost or
substituted. All 12 additional IDs independently agree with the accent-insensitive
research resolver. This is **coverage of name identities**, not coverage of games,
roster confirmation, or number of correct predictions.

The [official NBA report](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-24_11_45PM.pdf)
was published 04:45 UTC and retrieved 04:46 UTC on Dec 25, before any of the
five Christmas tipoffs. Both teams are explicitly listed for 5/5 fixtures (10/10
teams). Of 27 distinct Out entries, with the same current pregame player history
already captured for the rotation pilot, 24 matched before and 25 after; no ID
was lost or substituted. Comparing the preceding 20:45 ET PDF shows no changes
to the 37 player statuses. This is not proof that unlisted players will play.

[Evidence, input hashes, and individual differences](20261225-nba-report-identity.json).
The official PDF is referenced by URL and hash, not redistributed. Historical
observations, frozen predictions and the production model remain untouched.
Recomputed native live scorecard Markdown was byte-identical and JSON agreed
within absolute tolerance 1e-14: football 259/507 (51.08%), basketball 544/818
(66.50%). No claim of an accuracy gain.

## Tests

Reproduction: run the two new regression tests on the prior implementation;
both fail. On the patch, run the targeted suites:
`PYTHONPATH=src:. python -m pytest tests/test_eksik.py tests/test_sakatlik.py tests/test_nba_injury_replay.py`
(28 passed). Run Ruff on the four changed Python files.
