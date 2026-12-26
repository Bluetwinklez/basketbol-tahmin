# NBA missing-player feature with real injury reports

**Result: no demonstrated improvement.** On 402 finished 2026–27 games, using only injury reports captured before tipoff, the feature left log loss almost unchanged and made nine fewer correct picks. Both intervals include zero. The feature stays disabled.

The [script](../scripts/evaluate_nba_injury_replay.py) docstring holds the protocol. It was committed (`cd944eba`) after coverage was measured and before any 2026–27 outcome was computed. Full numbers are in the [evidence file](kanit/improvement/basketball/nba-injury-replay.json).

## Coverage

- 435 games were finished by 22 December; 402 have an eligible report and 33 do not. The 33 are listed in the evidence and not scored.
- Time from capture to scheduled tipoff: median 15.6 hours, middle half 1.3–22.6 hours, range 2 minutes to 26 hours. Only 153 games have a report at most six hours old.
- In 74 games one team has no row in the report. That can mean a healthy team or a report not yet submitted; the archive cannot tell them apart. They count as no known absence.

## Results on the same 402 games

| Arm | Correct | Accuracy | Log loss | Brier (two-class sum) |
|---|---:|---:|---:|---:|
| Base: production model, no feature | 262 | 65.17% | 0.6354 | 0.4451 |
| Report: Out players before tipoff | 253 | 62.94% | 0.6350 | 0.4447 |
| Oracle: actual absences (**leaky**) | 258 | 64.18% | 0.6394 | 0.4486 |

| Difference | Accuracy, points (95%) | Log loss (95%) | Brier (95%) | Changed picks |
|---|---|---|---|---|
| Report − base | −2.24 (−4.84 to +0.27) | −0.0004 (−0.0078 to +0.0074) | −0.0005 (−0.0072 to +0.0064) | 25; 8 became correct, 17 became wrong |
| Oracle − base | −1.00 (−3.02 to +1.03) | +0.0040 (−0.0046 to +0.0133) | +0.0034 (−0.0040 to +0.0114) | 22; 9 became correct, 13 became wrong |

Intervals resample 58 New York game days. The oracle was meant as an upper reference, but it did not beat the base model here either. This sample is therefore too small, or this part of the season too unfavourable, to show the gain seen over ten full seasons. It does not prove the feature useless.

Descriptive splits, not corrected for multiple comparisons:

| Report age at tipoff | Games | Report − base log loss (95%) | Correct, base → report |
|---|---:|---|---|
| At most 6 hours | 153 | −0.0140 (−0.0325 to +0.0046) | 106 → 103 |
| Over 6 hours | 249 | +0.0079 (+0.0016 to +0.0143) | 156 → 150 |

Older reports made the probabilities worse. The gain with fresh reports is not established.

## Reports against actual absences

Among players averaging at least 12 minutes before the game:

| Report age | Out | Actually absent | Precision | Recall |
|---|---:|---:|---:|---:|
| All | 394 | 749 | 100% | 52.6% |
| At most 6 hours | 237 | 313 | 100% | 75.7% |
| Over 6 hours | 157 | 436 | 100% | 36.0% |

Across all listed players, 9 of 2,476 matched Out entries played. Reports are reliable about whom they name but miss nearly half of absences. Players listed Questionable missed 41% of games (243 player-games) and Doubtful 100% (23).

Training and prediction differ in a second way. In 211 player-games an Out player had not played this season, so the feature used his last known value (24.6 minutes on average). Training never contains such cases. The effect was not isolated.

## Checks after the run

- For three sampled games, the base probability equals the production entry point run on the same history.
- The same code reproduces a full-season log-loss gain from actual absences in 2023–24, 2024–25 and 2025–26 (0.0080, 0.0043, 0.0088). Through 21 December of those seasons the change was −0.0067, +0.0018 and −0.0010, so early-season gains were small and mixed.
- Two scored games rely on a report whose capture time precedes tipoff but whose Git commit follows it.

## Limits

- `data/maclar.parquet` stops on 21 October. Results came from the existing Basketball Reference collector. Player minutes came from the existing sportsdataverse collector because stats.nba.com closed the connection. These files stay in the ignored `data/raw` cache. The base arm is the production method on refreshed results, not the forecasts issued live.
- Minutes in that source are whole numbers; training minutes are fractional.
- As in production, history closes at the start of the UTC day, so an evening game before 00:00 UTC can inform a game after it. All arms share this.
- 13 names on Out rows matched no player with recorded NBA minutes (one is a name split by the PDF parser). They add nothing to the feature.

## Before any later live use

- `rapor_eslestir` compares accented letters literally. It misses 11 names in this archive, including Dončić, Porziņģis and Schröder, whose absence would be silently ignored. The replay uses its own accent-insensitive matcher. The module was not changed because that would start a new experiment epoch.
- Capture reports closer to tipoff: recall was 75.7% within six hours and 36.0% for older reports.

## Reproduce

```
PYTHONPATH=src:. python scripts/evaluate_nba_injury_replay.py --coverage-only
PYTHONPATH=src:. python scripts/evaluate_nba_injury_replay.py
python -m pytest tests/test_nba_injury_replay.py
```

The first run downloads about ten files. Later downloads can include more games.
