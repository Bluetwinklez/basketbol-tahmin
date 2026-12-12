# Final coverage audit: frozen NBA and Turkish BSL picks

Main `0229af1` had **zero scored in either league**, not zero produced: 54 NBA and 51 TR_BSL records were pending. The overall saved scorecard has 341/494 basketball picks correct (69.0%). That unmodified aggregate does not represent these two leagues. The latest saved basketball check started at 23:24 UTC on December 10, before the NBA slate below; the main BSL daily reader intentionally rejects standings results with only a calendar day. These are different coverage gaps. Rebuilding the original JSON byte-for-byte returned the same published scorecard.

| Complete verified cohort | Correct / games | Accuracy | Binary Brier | Log loss |
|---|---:|---:|---:|---:|
| NBA, Dec 10 ET | 5/13 | 38.46% | 0.294977 | 0.786846 |
| TR_BSL, week 10 | 7/8 | 87.50% | 0.172979 | 0.530704 |

These are small, complete predeclared source-board cohorts, not league-wide accuracy or a model improvement. Outside these audit cohorts, 41 NBA forecasts and 43 BSL forecasts remain unassessed here. No records, odds, training data, model parameters, model choices, or official live totals were changed.

- **NBA:** The main frozen paths exist byte-identically in `84f62c0`, independently attested before all tips by [GitHub Actions run 48508452728](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/48508452728). We replayed [NBA and ESPN's complete dated boards](https://www.nba.com/games?date=2026-12-10) using the [already reviewed two-source final verifier from #157](https://github.com/Bluetwinklez/basketbol-tahmin/pull/157); every exact tip, ordered pair, non-neutral court, final, and actual end matched. Only final facts (not predictions or either arm's scores) are copied into this audit. The numbers are computed from the December 9 main-ledger forecasts; they independently reproduce the shadow's baseline, not its candidate. The ESPN and NBA source URLs, capture clocks and snapshot SHA-256 digests are in the evidence file.
- **TR_BSL:** [Round 10 beIN fixtures/results](https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=10&st=0), standings, and the [federation's round report](https://tbf.org.tr/haber/turkiye-sigorta-basketbol-super-ligi-nde-10-hafta-geride-kaldi-2026-12-07) agree on all eight ordered teams, tips and scores. The [pretip Actions run](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/47467508199) attests the unchanged main forecast blobs, not #124's research picks. The bounded #153 reader returned 8 exact round-10 finals; main's reader returned no BSL finals. Round 11 currently has one ended fixture on the beIN fixture board but no corresponding eligible corroborated same-day result in the replay; leave it pending. Known tip plus publisher final and federation scores are sufficient here; no exact end timestamp is inferred.

## Repeat locally

Use a checkout that includes both evidence commits (deepen/fetch if needed). The scorer does not modify the checkout:

```sh
export PYTHONPATH=src:.
D=docs/kanit/improvement/frozen-basketball-ledger
python scripts/audit_frozen_basketball_ledger.py "$D/nba-evidence.json" > /tmp/nba-ledger-audit.json
python scripts/audit_frozen_basketball_ledger.py "$D/bsl-evidence.json" > /tmp/bsl-ledger-audit.json
cmp /tmp/nba-ledger-audit.json "$D/nba-ledger-audit.json"
cmp /tmp/bsl-ledger-audit.json "$D/bsl-ledger-audit.json"
```

The evidence inputs are normalized verified match facts, not an automatic network source. The auditor checks exact frozen bytes, checksum, pretip publication, unique IDs, teams, tip and valid final chronology again. It refuses a partial cohort and never promotes it to the live scorecard.
