# BSL: recent-finals sensitivity (research only)

On 7 December 2026 at 13:46 UTC the tracked 4,131-row BSL archive contained 76 2026–27 finals and ended on December 5. The validated beIN standings view (16 teams) returned 79 current-season finals. Round 10 contained seven final scores: four December 5 scores already in the archive and three December 6 scores missing:

| Publisher event | Match | Final |
| --- | --- | --- |
| 1518191 | Fenerbahçe – Trabzonspor | 105–74 |
| 1518192 | Anadolu Efes – Türk Telekom | 86–79 |
| 1518190 | Körfez Basket – Çayırova | 94–89 |

Archive identity was matched by competition, İstanbul date and ordered canonical team IDs. Scores had to agree in two views of the same publisher (not independent sources). A round row required the exact season/league and an explicit final status; all three had a timestamp and a corroborating day-level score. A missing pairing cannot become a training row. Same UTC-day scores are withheld; the study rejects future finals, duplicate identities and contradictory scores.

Compared the same prior-season-trained production **model class** on identical nine then-unplayed fixtures, with the tracked archive versus an in-memory overlay adding only the three finals. Five of nine home probabilities moved; the largest absolute change was 0.94 percentage points. No projected winner flipped. The one fixture at 16:00 UTC that day was unchanged. The reference matched isolated production predictor calls checked for the first and last fixtures. This is a pregame sensitivity measurement, not an accuracy, Brier or Log Loss gain. No game was scored here, and no production model, archive, or previously frozen forecasts changed.

Run the script against this study's exact tracked archive revision:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.evaluate_bsl_freshness
PYTHONPATH=src python -m pytest -q tests/test_evaluate_bsl_freshness.py
```

[capture.json](capture.json) carries normalized fixture/standing facts and the source response hashes. The tracked archive fingerprint is checked so later live refreshes cannot silently rebase the comparison. The report [result.json](result.json) is the frozen research output, not a change to the paired live experiment in PR #124. The next scheduled production data run, not this study or a green unit test, must verify that the post-merge refresh actually published new BSL/NBA data.
