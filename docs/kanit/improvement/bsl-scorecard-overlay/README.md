# BSL result coverage: read-only production scorecard preview

This draft builds on #153. It uses the same production scoring function,
the same immutable forecasts and all existing settlement reports from main
`d928760420818478a56a94b32e17e5be43e9d07a`. Final results accepted by the
existing exact fixture, pre-tip, standings and independent federation gates
are added in memory only. The captured result time is observation time,
not the final whistle and not an input for a rest model.

| Coverage | Correct / scored | Accuracy | Brier | Log loss |
|---|---:|---:|---:|---:|
| Pinned main basketball | 359/538 | 66.73% | 0.199896 | 0.578175 |
| In-memory preview | 396/589 | 67.23% | 0.199589 | 0.578168 |
| BSL added only | 37/51 | 72.55% | 0.196355 | 0.578096 |

All 538 original observations were identical and only the 51 BSL rows were
added. This is an expansion of the scored set, not a same-set model gain.
Neither the live scorecard nor any ledger, frozen pick, football metric or
model has been changed. The [JSON](preview.json) pins the raw input digests.
The December 13 official BSL federation facts are from the already
corroborated #153 receipt; the week 11 beIN board and standings were read
again. Reuse of the prior federation evidence is not a fresh TBF read.

To verify privately, use the evidence files described in #153:
```sh
PYTHONPATH=src:. python scripts/preview_bsl_scorecard_overlay.py \
  --repository /path/to/pinned/main --evidence /path/to/private/evidence
```
