# Screenshot competition coverage

The 24 October 2026 screenshots contain nine distinct pairings across Colombia Primera B, USL League One, USL Championship, El Salvador Primera División, Honduras Liga Nacional, Bolivia División Profesional and Brazil Série B. These competitions must not be mapped to European leagues or to each other's team names.

## Data added

The calendar-year importer adds 2,716 community CC0 finals from eight Série B seasons (2018–2025). The 2019 archive contains 379 finals and 2025 only 57: these are partial archives, not assertions of complete seasons. Sources are pinned OpenFootball south-america / football.json revisions with per-file hashes and row provenance. They are not official result verification. The 2020 pandemic season explicitly permits January 2021 through its documented final date, 29 January; other calendar seasons cannot silently spill into another year.

`CRB AL` is an explicit alias for the archive's `CR Brasil AL`; `Londrina PR` is kept distinct from unverified name variants. Existing earliest forecasts and screenshot manual selections are not rewritten or scored as model forecasts.

## Verified historical Colombia Primera B fixtures

Both entries are from the regular season of Torneo BetPlay DIMAYOR II 2026 (round 15). The [Colombian federation referee assignments](https://www.fcf.com.co/2026/10/22/designaciones-arbitrales-fecha-15-torneo-betplay-dimayor-ll-2026/) confirm the ordered pairings; the [Win Sports round schedule](https://www.winsports.co/futbol-colombiano/noticias/torneo-betplay-2026-ii-partidos-y-cuentas-para-clasificar-a-los-ocho-454604) confirms the shared scheduled start: 24 October 2026, 15:30 Colombia (20:30 UTC, 23:30 Istanbul). This is the scheduled time, not a measured first whistle.

| Request | Match on that date | Full time | Result corroboration |
| --- | --- | --- | --- |
| `request-001` | Bogotá FC vs Real Santander | 1–1 | [Sofascore](https://www.sofascore.com/football/match/real-santander-bogota-fc/cMKsiMK), [365Scores](https://www.365scores.com/es/football/match/primera-b-5080/bogota-fc-real-santander-9834-10226-5080) |
| `request-002` | Real Cundinamarca vs Independiente Valle del Cauca | 1–0 | [Sofascore](https://www.sofascore.com/football/match/independiente-valle-del-cauca-real-cundinamarca/xNTdsMDqj), [365Scores](https://www.365scores.com/es-mx/football/match/primera-b-5080/independiente-yumbo-real-cundinamarca-7642-9835-5080) |

The manifest preserves the recorded screenshot label “Independiente Yumbo”; the dated competition sources name the away club Independiente Valle del Cauca. This match-level link is not a cross-season alias rule. The original screenshots were not re-inspected for this verification. The two results are historical evidence only. They do not establish an integrated CO2 archive, create a pregame forecast, or change the live accuracy denominator.

## Verified historical Central and South American fixtures

These five requested identities were resolved independently of forecasting.
All were scheduled on **24 October 2026** at the venue and in UTC; the
corresponding time in Istanbul was already **25 October**. The original
screenshot labels are preserved in the manifest. These are historical final
scores, not reconstructed forecasts, active data feeds, or live scorecard entries.

| Request | Competition | Ordered home and away | Venue-local kickoff | UTC kickoff | Historical final |
| --- | --- | --- | --- | --- | --- |
| 005 | El Salvador Apertura 2026, round 17 | Alianza FC – AD Isidro Metapán | 15:00 | 21:00 | 1–0 |
| 006 | El Salvador Apertura 2026, round 17 | CD Águila – CD FAS | 15:00 | 21:00 | 3–1 |
| 007 | Honduras Apertura 2026, round 11 | CD Choloma – Génesis PN | 15:00 | 21:00 | 3–1 |
| 008 | Bolivia División Profesional 2026, regular phase round 23 | San Antonio Bulo Bulo – Real Potosí | 17:15 | 21:15 | 2–1 |
| 009 | Brazil Série B 2026, first phase round 35 | CRB (AL) – Londrina SAF (PR) | 18:30 | 21:30 | 2–1 |

- **005:** The [broadcaster's updated advisory](https://www.tcsahora.com/cuando-y-donde-ver-el-partido-de-alianza-y-metapan/) places the match at Estadio Las Delicias, Santa Tecla, and supersedes the earlier night listing. [El Gráfico's match report](https://www.elgrafico.com/primera/alianza-impone-su-juego-y-derrota-a-metapan-20261024-0012.html) confirms the home win.
- **006:** The [club's fixture and results calendar](https://clubfas.com/calendario/) and [match report](https://www.elsalvador.com/deportes/futbol/aguila-golea-fas-clasico/1300310/2026/) agree on Saturday and the score at Estadio Juan Francisco Barraza; the old Sunday listing was superseded.
- **007:** The [public broadcaster's schedule](https://tnh.gob.hn/television/que-ruede-el-balon-asi-se-disputara-la-undecima-jornada-del-futbol-hondureno) and [HRN's result](https://www.radiohrn.hn/choloma-vs-genesis-en-vivo-hora-marcador-donde-ver-j-11-liga-nacional-de-honduras-2026-10-24) tie home Choloma to the round 11 match at Estadio Rubén Deras, rather than a reversed or differently numbered generic feed listing.
- **008:** [Diez's same-day schedule](https://diez.bo/futbol/san-antonio-recibe-a-real-potosi-e-independiente-cierra-la-jornada-ante-abb_1792793383) and the [Visión 360 match report](https://www.vision360.bo/noticias/2026/10/24/74010-san-antonio-freno-la-racha-de-cinco-partidos-invicto-de-real-potosi-en-el-todos-contra-todos) match the regular-phase fixture at Estadio Félix Capriles, Cochabamba, not a cup meeting.
- **009:** The [official CBF match page, ID 833260 / game 349](https://www.cbf.com.br/futebol-brasileiro/jogos/campeonato-brasileiro/serie-b/2026/crb-x-londrina-saf/833260?view=documentos) confirms the ordered score and listed kickoff at Estádio Rei Pelé, Maceió. One verified fixture does not establish a reusable or complete 2026 Série B archive.

## Current limitations

No 2026 Série B source file is available in the selected CC0 repositories. CRB–Londrina is therefore blocked for current recommendations: historical data exists but is stale, even though this specific result is verified. Some other screenshot competitions now have licensed historical archives (see regional-football.md), but single-fixture verification does not establish active-season coverage. CO2/USLC/USL1 still have no integrated competition archive. The audit lists them explicitly as unsupported; no made-up score or probability is substituted. No live red-card or in-play goal model was added.

The daily refresh uses current calendar years only, while weekly backfill refreshes historical years. A missing active source is surfaced as a partial refresh, retains prior archives and never replaces them with empty data. The calendar report is separate from the European collector's report.

## Model validation

Run `PYTHONPATH=src python scripts/evaluate_requested_football.py`. It compares baseline, opponent, opponent_dc and fixed-weight ensemble on the same 380 completed 2024 Série B matches, each trained only before the first day of its target month. All four report three-way results, goal total/margin errors, interval coverage, over 1.5/2.5/3.5, BTTS and probability calibration bins. Always-home, always-under-2.5 and always-BTTS-no comparisons are included. Historical publication times are unknown; this is retrospective research, not forward validation.

The baseline gets 51.58% match outcomes and 62.63% over/under 2.5 directions right; the opponent candidate gets 52.63% and 62.63%. The ensemble reaches 63.42% goal directions (241/380), compared with 62.63% (238/380) for always-under. This three-match difference does not establish a reliable goal-direction improvement or justify changing the default model. More imported history is a coverage increase, not proof of improved future accuracy. Full metrics, calibration and per-match paired predictions are in `docs/kanit/requested_football/`.
