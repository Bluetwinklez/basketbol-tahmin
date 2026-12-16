# Liga Sudamericana: exact fixture coverage (2026)

The [FIBA schedule and results](https://www.fiba.basketball/en/events/liga-sudamericana-de-baloncesto-fiba-2026/games) expose 40 completed senior men's club games (24 group, 12 quarter-final stage, 2 semi-finals, third-place game and final), with 16 clubs. Each game has a stable competition/game/club ID, UTC tip, venue and valid final status. The reader cross-checks displayed local time using the venue's time zone. A venue or listed home side alone does not establish home-court conditions for modeling.

The 51 tracked İddaa capture files include five unique eligible pregame observations in D and F. Exact stage, ordered club IDs and tip (not day or club names alone) resolve all five. Early and repeated captures of one event count once; a capture at or after tip does not count. The audit fails on a changing event identity or two feed IDs claiming the same game.

| Pregame feed ID | FIBA event | UTC tip | Match | Official final |
| --- | --- | --- | --- | --- |
| 3241498 | 131149 | Oct 23 23:10 | Flamengo–Paisas | 84–53 |
| 3241619 | 131151 | Oct 24 23:10 | Flamengo–Oberá | 93–73 |
| 3241716 | 131147 | Oct 25 23:10 | Flamengo–Defensor Sporting | 65–63 |
| 3377787 | 131161 | Nov 14 01:40 | Paisas–Flamengo | 71–104 |
| 3377726 | 131158 | Nov 15 01:40 | Paisas–Boca Juniors | 90–92 |

The Flamengo–Oberá observation was captured before tip at 22:28:58 UTC; the [official box score](https://www.fiba.basketball/en/events/liga-sudamericana-de-baloncesto-fiba-2026/games/131151-FLA-OTC) agrees with the tournament list. All five preserved observations had no model league. **5/5 fixture alignment is not prediction coverage:** validated live/model outputs remain 0/5, and outcome/accuracy metrics are inapplicable. No historic result was used as a pregame feature, no old capture was edited, and this audit does not activate a league or merge the results into another league.

Read-only rerun (the online response hash can change with the site; provide captured HTML for byte-identical replay):

```sh
PYTHONPATH=src python -m scripts.evaluate_lsb_coverage
PYTHONPATH=src python -m scripts.evaluate_lsb_coverage --html path/to/fiba-games.html
PYTHONPATH=src python -m pytest -q tests/test_evaluate_lsb_coverage.py
```

The [captured audit](fiba-2026.json) records all normalized fixtures, the source SHA-256 and hashes of the original tracked pregame capture files. A forecasting candidate still requires multi-season or independently verified pregame cross-league data, a chronological holdout, and an explicit venue/host policy. One completed tournament is source evidence, not a training/validation/test history.
