# NBA Cup championship: regular-season archive audit

The [NBA's tournament format](https://www.nba.com/news/nba-cup-101) excludes the championship game from regular-season records. The other Cup games count. The repository's core archive calls all three historical championship rows `normal`; the ESPN context also assigns each `season_type=2`. Conversely, `asama=normal` alone includes other nonregular-season matches, so it is not the cohort filter.

| Season | ESPN final | Archive key | Designated home–away, final |
|---|---|---|---|
| 2023–24 | [401607495](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20231209) | NBA_202312090LAL | LAL–IND, 123–109 |
| 2024–25 | [401734908](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20241217) | NBA_202412170OKC | OKC–MIL, 81–97 |
| 2025–26 | [401809839](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20251216) | NBA_202512160NYK | NYK–SAS, 124–113 |

The audit fails on ambiguous identities or mismatched UTC tip, team, venue, season or score. The regular-season test set joins ESPN context (`season_type=2`) and excludes the three separately verified finals, leaving 1,230 games per season. The two runs score the exact same 3,690 games. Both use the repository's fixed rolling MOV Elo feature, with no optimization on these games. Earlier game state, including prior playoffs, is held constant except that the candidate skips the three championship updates. All outcomes on a UTC date are held until that day's predictions have been computed. The test does not reconstruct the historical availability time of later archive corrections.

| NBA season | Matches | Accuracy, keep → skip | Binary Brier, keep → skip | Log Loss, keep → skip |
|---|---:|---:|---:|---:|
| 2023–24 | 1,230 | 65.12% → 65.12% | .212251 → .212212 | .610829 → .610760 |
| 2024–25 | 1,230 | 66.10% → 66.02% | .210982 → .210908 | .608878 → .608620 |
| 2025–26 | 1,230 | 69.02% → 69.11% | .205326 → .205258 | .597813 → .597656 |
| Combined | 3,690 | 66.75% → 66.75% | .209519 → .209459 | .605840 → .605679 |

Six winner picks change, with no net accuracy gain. The largest probability change is 3.28 percentage points. Brier and Log Loss improve slightly on this diagnostic run, not enough evidence to claim a better production model. A Cup final is still a real game and could be useful for rest or workload; this test does not decide that question. Keep source data and separate the competition scope in official regular-season evaluations. This audit does not write archives, frozen forecasts, or production model settings.

With the repository's locked Python environment, reproduce from the repository root:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.audit_nba_cup_history
```

[Machine-readable results and input hashes](nba-cup-history.json).
