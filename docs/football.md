# Football data and goal research

Football runs separately from basketball: distinct archives, league models, draw outcomes, regulation goals and a separate immutable forecast ledger. Open the local application with `python -m bbtahmin app` and choose **Football** at `/football`. The saved demonstration is labeled; **Refresh & run** refreshes active source seasons and creates a local report in `rapor/football`.

## Available data

The initial import stores **59,240 distinct regulation final scores across 14 leagues**, including **1,884 Turkish Süper Lig scores**. There are 2,511 scheduled rows across all source seasons; that number is not the number of usable upcoming games. The actual seven-day run froze **95 future forecasts**, including 9 Turkish fixtures. All 95 are pending; no prospective accuracy is available. The historical basketball datasets and previously frozen forecasts are unchanged.

Sources are [OpenFootball football.json](https://github.com/openfootball/football.json) and [OpenFootball Europe / Turkey](https://github.com/openfootball/europe/tree/master/turkey), both CC0. This is a community-maintained archive, **not an official federation feed**. Sources, immutable upstream commit links, source hashes, capture times and season counts are retained in `data/football/collection.json` and compressed per-season snapshots. Day precision is retained even when the source includes a clock without verified timezone semantics.

Coverage is incomplete. Turkey has 2018–19, 2019–20, 2020–21 and 2023–24 onward; some later seasons are partial. The source currently lacks active-season files for DE2, ES2, IT2, FR2 and AT1. They have historical support, not current schedule support. Retrieving a repository today does not establish that its results were updated today. The collection report surfaces these gaps; model output independently flags sparse or stale team history.

## Commands

```sh
# Initial backfill; existing valid finals are preserved on failed/regressed sources.
python -m bbtahmin futbol collect --first 2010
# Refresh the current season only.
python -m bbtahmin futbol collect --current-only
# Future source fixtures; preserve earliest prediction, no same-day fixtures.
python -m bbtahmin futbol daily --refresh --days 7
# Manual inspection: not a source-verified fixture or a stored prediction.
python -m bbtahmin futbol predict --league TR1 --home Galatasaray --away Fenerbahçe --date 2026-10-25
# Monthly chronological holdout on available 2025–26 results.
python -m bbtahmin futbol evaluate --season 2025-26 --output rapor/football
# Scheduled pipeline, also available for local/manual runs.
python scripts/refresh_sports.py --sport all
```

League codes: TR1, EN1, EN2, DE1, DE2, ES1, ES2, IT1, IT2, FR1, FR2, NL1, PT1, AT1, BE1, GR1, SC1. The three additions contribute 3,133 stored finals but have no active source schedules; see [sports expansion](sports-upgrade.md) for coverage and explicit research model candidates. Team names use source identities; known Turkish spelling/sponsor aliases are explicit. Unknown teams receive league priors with a warning, not fuzzy identity guesses. Read-only MCP exposes `football_status` and `predict_football`; it does not refresh or place bets.

## Model and measurement

The fixed Poisson baseline estimates separate home/away attack and defence per league using a 1,095-day lookback, a 180-day half-life and eight pseudo-matches of shrinkage. There is no pooling of basketball points into football goals. It exposes home/draw/away probabilities, expected team goals, the most probable scoreline, over 1.5/2.5/3.5 probabilities, both-teams-score probability and a nominal 80% total-goal interval. Expected goals here are model means, **not observed shot-based xG**. Lineups, injuries, odds and player effects are not inputs.

Evaluation fits using only matches before each target month. No same-day/future outcomes fit a prediction. Parameters were fixed before the holdout; target results do not select a candidate. Historical publication times are unknown, so these are retrospective tests. Available 2025–26 cohorts contain **3,744 games**, with **1,789 correct 1/X/2 predictions (47.78%)**. This is not complete coverage of all leagues' seasons and is not prospective performance. The fixed league-frequency comparator uses identical games. The model trails it on winner accuracy in ES2 and IT2; no general accuracy improvement is claimed.

Per-league accuracy, log loss, multiclass Brier score, goal-market accuracy/Brier, total/margin MAE and interval coverage are in `docs/kanit/football/evaluation.json`; all individual predictions are in `predictions.json.gz`. Discrete goal intervals can cover more than their nominal probability; coverage is empirical, not a conditional promise. The baseline comparison covers only 1/X/2, not goal markets.

## Forecasts and ongoing refresh

`data/football_ledger/forecasts/` contains earliest future day-level forecasts with payload hashes, capture times, model cutoffs and archive fingerprints. Re-runs reuse them. Settlement reports are separate; pending, stale, unknown and same-day results do not become finals. A postponed fixture with a changed date is not automatically joined to an old forecast. Only earlier-date finals with matching competition/date/teams can produce a publisher-result comparison. Community-source results are explicitly labeled **not officially verified**, and official accuracy remains unavailable. An independent official final-confirmation adapter is not implemented in this release.

The `Refresh sports data and frozen forecasts` workflow runs daily at **06:30 UTC / 09:30 Europe/Istanbul**, plus manual dispatch. Football and the 10 existing daily basketball competitions refresh independently. Earlier season backfills are not repeated every day. Compressed source snapshots, source failures and both sports' forecast ledgers are persisted to the repository. Frozen forecasts are never regenerated using their outcome. Partial refreshes are persisted but mark the job failed; missing provider data cannot become a successful empty refresh. GitHub scheduling/provider availability is not guaranteed. This is scheduled data collection and forecasting, not autonomous model promotion: changes must pass evaluation and tests.

## Draw and double chance

The match board shows the draw probability beside the top 1X2 pick and gives the highest double-chance probability. The Markdown report adds a **Best double chance** column. The CSV appends `prob_1x` (home or draw), `prob_x2` (draw or away), and `prob_12` (home or away). Each CSV value adds the two stored probabilities and is rounded to six decimal places at export time.

## Calendar source isolation (2026-11-04)

AR1, CO1, US1, JP1 and CN1 calendar imports fetch only `openfootball/football.json`.
They no longer download or require the unrelated `south-america` Brazilian text archive.
BR1 and BR2 retain their text fallback and JSON preference. Reports include a
`revisions` map for all consulted repositories and `source_revision` per imported
file, matching its pinned source URL; the legacy `revision` field is preserved.
Missing season files remain explicit coverage errors and retain existing snapshots.
CC0 validation, day precision and community/not-official result labels still apply.

This collector reliability change adds no verified match records and makes no
claim of improved prediction accuracy. Existing 1/X/2, goal totals, both-teams-score,
calibration, error and coverage evidence is unchanged; no model candidate or frozen
forecast is modified. Regression tests exercise each of the five JSON-only leagues
with an unavailable unrelated source, missing season files and invalid licenses.

## Empty-source protection (2026-11-05)

The shared football archive writer rejects empty source snapshots before merging
or touching disk. Previously an empty JSON matches list could be reported as a
successful refresh while removing stored scheduled fixtures; retained finals could
also make an empty refresh look productive. Collectors now surface an explicit
`Empty football source snapshot` error and preserve the complete prior archive.
An empty first import creates no archive. Legitimate off-season empty responses
therefore mean unavailable coverage, not successful current-season coverage.
Nonempty schedules without final scores remain supported.

Regression coverage checks lists and generators, first imports and existing mixed
final/scheduled archives, and error propagation for all five JSON-only calendar
leagues. This change adds no match records or model performance evidence. Existing
chronological evaluation, official/community distinctions and frozen forecasts
remain unchanged.

## Paired comparator audit (2026-11-06)

The requested-football evaluator now calculates constant home-win, under-2.5 and
BTTS-no comparators only on the events scored by every model. Previously it used
all season finals even if model fitting skipped a month. The cohort validator
rejects duplicate events, unexpected candidates/targets, mismatched candidate
cohorts and conflicting observed scores. Empty evaluated cohorts have null success
rates, not zero-percent performance. Coverage reports both eligible and evaluated
archive events; it does not certify season completeness.

Run `PYTHONPATH=src python scripts/audit_requested_football_cohort.py` to audit the
saved BR2 2024 predictions without refitting or modifying any forecast. Evidence
is in `docs/kanit/requested_football/cohort_audit_20261106.json`, including the
source prediction hash, exact cohort IDs, 1/X/2 and goal-market metrics, probability
reliability bins, score errors and interval coverage for all four candidates.

All four candidates cover the same 380 stored events (no skipped targets in this
existing evidence, so comparator rates are unchanged). Winner accuracy is 51.58%
for the original baseline and 52.63% for the opponent candidate, versus 52.37% for
always-home: only one additional correct result for the opponent candidate.
The ensemble's over/under-2.5 accuracy is 63.42%, versus 62.63% for always-under.
These are exploratory retrospective community-source results from one season,
not official prospective verification or evidence of general improvement. No new
matches, production model changes or rewritten historical predictions accompany
this audit. Missing source seasons and provider outages remain separate issues.

## Missing calibration evidence (2026-11-12)

The shared reliability calculation used by football evaluation scripts now returns
`n: 0`, empty bins and null Brier/log-loss/calibration-error values for empty
cohorts. It previously divided by zero after computing empty means, preventing
reports for unsupported cohorts. A missing measurement is never reported as zero
error or perfect calibration.

Mismatched array lengths, multidimensional arrays, nonfinite values, probabilities
outside [0, 1] and nonbinary outcomes raise explicit errors rather than producing
misleading calibration evidence. Valid boundary probabilities remain included in
exactly one bin. Regression tests check these cases and hand-calculated metrics.
All 28 saved calibration reports (four BR2 candidates across seven markets, 380
matches each) were recomputed from the existing prediction archive and match the
6 November audit exactly. No predictions were refitted or edited, no new matches
were imported, and no improvement in model performance is claimed.

## Turkish team last-50 inventory (2026-11-13)

Reproduce the read-only coverage audit with:

```sh
PYTHONPATH=src python scripts/audit_football_team_history.py --season 2026-27 --cutoff 2026-11-13 --output docs/kanit/football/team_history_20261113.json
```

The report inventories clubs appearing in the archived season and lists up to 50
earlier available league finals per team, across seasons. It includes exact event
IDs, source-kind counts, date range, results/goals summaries and archive SHA-256
fingerprints. It downloads nothing and does not alter archives or forecasts.
Same-day/future results, unfinished fixtures and other leagues are excluded.
Season membership is archive-derived, not an independently certified roster.

Of 18 archived TR1 clubs, 15 have 50 available earlier league finals. Amed has 10,
Çorum has 9 and Kocaelispor has 21, leaving 110 missing team-match records against
the requested threshold. This is not 110 distinct missing fixtures: a match can
contribute to both participating teams. The 50-record threshold does not certify
complete recent history, all-competition coverage, official results or prediction
readiness. Promoted clubs and source gaps need separate licensed backfills; the
report does not invent missing matches. New imported records in this change: zero.
No model evaluation or performance metric is changed by this inventory.

## Turkish second-tier historical expansion (2026-11-14)

TR2 (Turkish 1. Lig) now has 306 normal-season finals for 2019–20, stored separately
from TR1 and basketball. The source is OpenFootball Europe, CC0-1.0, pinned at
`63df627f3c87ce71708f016522ea236cf74332c3`, path `turkey/2019-20_tr2.txt`.
Archive metadata records its source URL, capture time and normalized source-text
SHA-256. These are community results, not official federation verification.

The importer requires the explicit playoff boundary and 306 games across 18
clubs before writing. Five playoff games (including a penalty final) are excluded.
July dates in this specific pandemic-extended season belong to 2020, not 2019.
Duplicate/conflicting records retain the existing archive. Manual backfill:
`PYTHONPATH=src python scripts/collect_turkish_second.py`. It is intentionally
excluded from daily refresh and does not imply current TR2 coverage. It does not
fill the current Amed/Çorum/Kocaelispor gaps or pool TR2 into their TR1 histories.

Reproduce evaluation with `PYTHONPATH=src python scripts/evaluate_turkish_second.py`.
Evidence is in `docs/kanit/football/TR2_2019-20_evaluation.json`. All four fixed
candidates use identical monthly earlier-only cohorts: 194 of 306 games (63.40%);
112 early games lack the required 100 earlier league finals and are excluded.
The report includes 1/X/2 accuracy/log loss/Brier, goal-total and BTTS metrics,
calibration bins, score errors, interval coverage and exact comparator event IDs.
Winner accuracy is 43.81% baseline, 46.39% opponent/ensemble and 46.91% opponent-DC,
versus 42.27% always-home. However, all candidates trail always-under (54.64%) on
2.5-goal accuracy (52.06–54.12%). One historical season is limited retrospective
evidence with unknown publication history, not prospective success or proof that
more data improves the existing models. No model is promoted and no frozen
prediction is changed.

### Historical TR2 import integrity (2026-11-15)

The 2019–20 regular-season importer now requires every directed pairing exactly
once (18 clubs, 17 home and 17 away games each), final scores, the exact league
and season, and dates within the archived regular-season window
(2019-08-16 through 2020-07-19). A 306-row snapshot with a missing pairing and a
replacement duplicate on another date previously passed the row-count guard.
It now fails before any archive write, preserving an existing snapshot byte for
byte. The guard is deliberately specific to this historical competition format.

Run `PYTHONPATH=src python scripts/audit_turkish_second.py` offline to reproduce
`docs/kanit/football/TR2_2019-20_structure.json`. The retained archive passes all
306 pairing checks. No matches were added, no source was downloaded, no frozen
prediction or result was changed, and no model was promoted. Structural
completeness is not independent official score verification. The paired
chronological evaluation and seven-market calibration remain in
`TR2_2019-20_evaluation.json`; their limited historical findings are unchanged.
Current-season source gaps remain separate from this historical integrity fix.

### Paired gains and losses against fixed comparators (2026-11-16)

`PYTHONPATH=src python scripts/audit_football_paired_accuracy.py` audits the saved
BR2 2024 predictions without downloading data or refitting. It checks identical
candidate event/score cohorts and valid goals/probabilities, then reports both
correct, candidate-only correct, comparator-only correct, and both wrong for
1/X/2, over/under 2.5 and both teams to score. Fixed comparators are always home,
always under 2.5 and always BTTS no; binary probabilities use a fixed 0.5 threshold
(ties select yes). No thresholds are tuned to these results.

The 380-event cohort gives the opponent candidate 10 winner gains and 9 losses
against always home: 200/380 versus 199/380, only +0.26 percentage points.
The ensemble gains 5 and loses 2 for over/under 2.5: 241/380 versus 238/380
(+0.79 points). Its BTTS result also has 5 gains and 2 losses. These are descriptive
paired differences, not significance tests or evidence of prospective improvement.
Other candidates can trail the fixed comparators. No model is promoted.

`docs/kanit/requested_football/paired_accuracy_20261116.json` pins the saved
prediction hash and links the existing seven-market calibration, score/total
errors, intervals and cohort coverage report by hash. Results remain retrospective
community data with unknown historical publication times, not independently
verified official results. No new matches or frozen forecast edits are included.

### Empty-history handling and current Turkish coverage (2026-11-24)

The direct `last_matches` query now returns an explicit zero-available history
with the full requested shortfall when the archive is empty, including a newly
initialized archive without columns. Previously this path raised an attribute
error before it could explain missing data. Invalid non-integer limits (including
booleans) are rejected consistently with the season inventory API. No fake matches
or success rates are created; existing same-day, league and final-status filters
remain in force.

The offline inventory `team_history_20261124.json` pins current archive hashes.
Of 18 archived TR1 season clubs, 15 have 50 available prior league finals; Amed has
11, Corum 9 and Kocaelispor 22. The total shortfall is 108 team-match records
(shared fixtures count for each club). This is available archive coverage, not an
official all-competition last-50 certification. The earlier November 13 inventory
had 110 missing team-match records; intervening existing archive updates account
for the difference. This PR adds no match data, downloads or model changes and
makes no predictive improvement claim. Earliest frozen forecasts and existing
chronological calibration/error reports remain unchanged.

### Isolated archive staging files (2026-11-25)

Football snapshot storage now allocates a unique temporary file beside the target
archive and cleans up its own staging file after success or failure. The old fixed
`.part` path could overwrite another writer's staging bytes and left partial files
behind when replacement failed. Validation and compression still complete before
replacement; failed replacement retains the previous archive byte for byte.
Regression tests cover failed replacement and successful writes alongside an
unrelated staging file. This does not serialize concurrent read/merge operations;
collectors targeting the same archive must still run sequentially.

No source download, new match data, model selection or frozen forecast changes are
part of this storage fix. Existing chronological evaluation, calibration and
coverage findings remain unchanged; no predictive improvement is claimed.

### Frozen goal-market reliability (2026-11-26)

The offline football calibration report now includes ten-bin reliability tables,
expected calibration error (ECE), and frozen-probability coverage for Over 2.5
and BTTS. Each market uses exactly the same available frozen probabilities and
eligible results as its paired baseline comparison. Missing probabilities are
excluded, empty cohorts have null ECE/coverage, and probability 1 belongs to the
last bin. ECE is the count-weighted absolute difference between each bin's mean
forecast and observed frequency. It is descriptive and sensitive to sample size
and binning; it is not a fitted recalibration or proof of predictive improvement.
Report JSON pins every input forecast and result snapshot with SHA-256 hashes.

Regenerated offline from the November 25 snapshot: 159 eligible publisher finals,
159 available probabilities per market (100% within this eligible cohort).
Over 2.5 accuracy is 52.20%, ECE 0.084792; BTTS accuracy is 57.86%, ECE 0.025645.
Neither market demonstrates superiority over its pre-freeze expanding-rate
baseline under the existing paired log-loss rule. Publisher finals remain
separate from independently verified official results. The small cohort and
confidence intervals do not establish future success.

This change adds zero matches, performs no downloads, and changes no model or
frozen forecast. The latest refresh report still lists 14 unavailable football
source/season combinations, an NBA HTTP 403, and an automatically disabled PBA
source. Main already includes the subsequent NBA known-blocked classification;
classifying an access restriction does not restore data coverage.

## Brentford–Everton tarih ve skor düzeltmesi

26 Kasım 2026. CC0 temel arşivde 21 Kasım tarihli Brentford–Everton
kaydı tamamlanmamış görünüyordu. Premier League tarih değişikliğini,
Brentford resmî sonuç listesi 23 Kasım tarihini ve 4–0 sonucunu doğruluyor.
CC BY-SA skor matrisi ile bağımsız yayıncıdaki 23 Kasım 20:00 UTC
başlangıcı ve 4–0 finali aynı sıralı takım kimlikleriyle eşleşti.

Eğitimde kullanılan lisanslı katman doğrulanmış tarihe bir sonuç ekler.
Temel arşiv, olay kimliği ve geçmiş tahmin dosyaları korunur.
Fikstür inceleme kaydı, eski tarihe dayalı tahminlerin zaman kontrolü
yapılmadan sonuçlandırılmasını engellemek üzere tutulur.

- Premier League: https://www.premierleague.com/ar/news/4725630
- Brentford resmî sonuçları: https://www.brentfordfc.com/en/matches/mens/results/premier-league
- Bağımsız final: https://www.espn.com/soccer/game/_/gameId/401879237

## Yarıda kalan Rayo Vallecano–Athletic Club maçı

Athletic Club, 10 Ekim 2026'da maçın yarıda kaldığını duyurdu.
LaLiga aynı sezon ve 8. hafta maçını 9 Aralık saat 20.00 Madrid
(19.00 UTC) için gösteriyor. İnceleme kaydı eski tarih ve devam
tarihiyle üretilen arşiv kimliklerini kapsar.

Sadece doğrulamanın ardından ve devam saati gelene kadar bu maç,
diğer fikstürlerin eksik geçmiş kontrolünü bloke etmez. Bu süre
bittiğinde sonuç hâlâ incelenmediyse eksik geçmiş engeli geri gelir.
Her iki kimlik için yeni tahmin, eğitim skoru ve sonuçlandırma açık
inceleme tamamlanana kadar bekler. Devam zamanı yeni bir başlangıç
olarak kullanılamaz. Kaynak arşiv ve kaydedilmiş tahminler değişmez.

- Athletic Club: https://www.athletic-club.eus/en/news/2026/10/10/the-athletic-club-squad-returns-to-bilbao/
- LaLiga: https://www.laliga.com/partido/temporada-2026-2027-laliga-ea-sports-rayo-vallecano-athletic-club-8

## Süper Lig 5. hafta sonuçlarının arşive eklenmesi

26 Kasım 2026. 11–14 Eylül tarihli dokuz 2026–27 Süper Lig
sonucunun CC0 temel arşivinde yalnız fikstür kaydı vardı. CC BY-SA
skor matrisi, bağımsız yayıncının benzersiz final kaydı ve TFF 5. hafta
sonuçları aynı takımları, skoru ve günü gösteriyor. Bağımsız başlama
saatleri TFF yerel saatlerinden UTC'ye çevrildikten sonra eşleşiyor.

Dokuz sonuç ayrı lisanslı katmana eklendi. Eski olay kimlikleri
ve temel dosyalar korundu. Son doğrulanmış fikstür anlık görüntüsüyle
yapılan yerel kontrolde dokuz yaklaşan Süper Lig maçından ikisi
ilk kez geçmiş veri koşulunu geçti. Kalan yedi maçta hâlâ başka
eksik geçmiş kayıtları var. Yeni maç öncesi tahminler yalnızca
kanonik akışta bir sonraki uygun koşuda kaydedilebilir.

- TFF: https://www.tff.org/Default.aspx?hafta=5&pageID=198

## Süper Lig 8. ve 12. haftadan altı final

26 Kasım 2026. İngilizce skor matrisi kalan altı sonucu içermiyordu.
İtalyanca sezon sayfasının CC BY-SA 4.0 lisanslı takvimi, ilk devre
karşılaşmalarında tarihli skorlar sağladı. Ev sahibi ve deplasman
sırası, tarih ve skor bağımsız ESPN finali ve resmî TFF fikstürüyle
eşleştirildi. Erzurumspor adı, aynı sezon ve maçtaki ESPN kulüp
kimliğiyle açıkça doğrulandı. İkinci devre skorları içe aktarılmadı.

Altı sonuç ayrı lisanslı katmana eklendi. Çorum–Rizespor ve
Başakşehir–Çorum'un temel arşivdeki tarihleri doğrulanmış tarihten
farklıydı. Eski olay kimlikleri korundu ve tarih incelemesi
işaretlendi. Yerel geçmiş kontrolünde yaklaşan dokuz Süper Lig
maçından daha önce engellenen yedisi geçti. Bu deneme hiçbir yeni
maç öncesi tahmin kaydı oluşturmadı.

- TFF 8. hafta: https://www.tff.org/Default.aspx?hafta=8&pageID=198
- TFF 12. hafta: https://www.tff.org/Default.aspx?hafta=12&pageID=198
- Lisanslı takvim: https://it.wikipedia.org/wiki/S%C3%BCper_Lig_2026-2027

## Retaining observed football finals

The independent fixture check keeps its rolling schedule report in [`latest.json`](../data/football_fixture_checks/latest.json). It also retains validated publisher observations for paired settlement in [`settlement_finals.json`](../data/football_fixture_checks/settlement_finals.json). Older finals can still settle their original prediction pairs after they leave the rolling window. This file supplies settlement evidence only. It does not add training rows.

The initial archive was reconstructed from 41 first-parent versions of the checked-in fixture report through `341fa69`. It contains 647 distinct publisher fixture identities. In a settlement-only reconstruction at the 26 November 2026 report cutoff, the archive restored scores for 220 distinct matches across older experiments. The diagnostic deduplicates by league and publisher event ID. Each experiment still reports its own results.

The evidence retains publisher and ordered team identities, score, kickoff, first capture time and source URL. A conflicting score, kickoff or status published after a final keeps the match pending until reviewed. Explicitly interrupted or postponed fixtures remain quarantined, and the grader checks the frozen publisher identity and pregame timestamp before scoring.

## Corrected dates in 2019-20

Games played in July 2020 were stored as July 2019, so earlier 2019-20 forecasts could use later results. `football/data.py` moves them to 2020 when rows are imported and loaded. The stored snapshots are not edited; the next import of the season writes corrected rows.

| League | Rows | Cause | Proof of 2020, from the OpenFootball source text |
|---|---:|---|---|
| EN1 | 66 | football.json export, since fixed upstream; the old rows stayed beside the new ones | the corrected export has the same 66 games one year later, same scores |
| EN2 | 77 | football.json export | `england` 2019-20/2-championship.txt: season Aug 2 2019 to Wed Jul 22 2020 |
| AT1 | 12 | football.json export | `austria` 2019-20/1-bundesliga.txt: season Jul 26 2019 to Wed Jul 15 2020 |
| TR1 | 45 | our year rule read an undated July as the first year | `europe` turkey/2019-20_tr1.txt: opens Fri Aug 16 2019, July weekdays fit 2020 only |

The 66 EN1 copies are dropped, so 134 games change date. No other season had this fault. A test checks that dates lie inside their season and that once-a-season pairings are not repeated.

## Corrected final scores

An import never changes a stored final score by itself. It keeps the previous snapshot of that season and reports `Conflicting final score`. On 22 December 2026 football.json corrected three finals (`d2e7f3a`), so the NL1 2023-24 and PT1 2025-26 imports stopped. Each new score was checked against independent match reports and listed in `VERIFIED_SCORES` in `football/storage.py`.

| League | Date | Match | Stored | Corrected | Checked against |
|---|---|---|---:|---:|---|
| NL1 | 2023-10-01 | NEC - Vitesse | 1-2 | 1-3 | NOS, Fox Sports |
| PT1 | 2026-05-16 | Moreirense - AVS | 0-1 | 0-0 | Observador, ESPN |
| PT1 | 2026-05-16 | Casa Pia - Rio Ave | 2-1 | 1-1 | ESPN, Fox Sports |

An entry applies only to that event, from that stored score to that corrected score. The stored snapshots are not edited; the next import of the season writes the corrected rows. Frozen forecasts and past study results are not changed.

## Timing review of date-conflict forecasts

A forecast whose archive date turned out wrong is held in `data/football/fixture_reviews.json` with status `quarantined_date_conflict`. This section is the timing review that the hold was waiting for. It was written on 25 December 2026, before the code and before the effect of this rule was computed. Stored scores were already visible during the diagnosis, and the roadmap of 24 December had already reported a count over these games. The rule therefore uses only identity, time and status evidence, never the forecast's probabilities or whether it was right.

The daily ledger applies the rule on every run. A held forecast is scored only when all of these hold:

1. **Identity.** The retained settlement evidence has exactly one undisputed publisher final for this league and archive event ID. Its home and away clubs equal the frozen forecast's. A publisher event ID stored in the frozen forecast or in the review must equal it.
2. **Kickoff.** That final's kickoff equals the one the review recorded (`observed_start_utc`).
3. **Recorded in time.** The forecast was recorded before that kickoff, and the existing freeze checks still pass (before the frozen verified kickoff, or for date-only records before the frozen date).
4. **Second source.** The archive, including the licensed supplement, holds a final for the same event ID and clubs, dated on the kickoff's UTC day, from a source other than the publisher.
5. **Score agreement.** Both sources give the same score.

The row then has status `publisher_final`, and `review_settlement` keeps the review and both sources. Otherwise it stays `fixture_review_required` and `review_exclusion` names the first failed condition. The registry, the frozen forecasts and the evidence are not edited. Postponed and interrupted holds (`postponed_pending_review`, `interrupted_pending_review`) are not covered and stay held.

The kickoff comes from one publisher, as for every verified kickoff in this ledger. When a game moved later, condition 3 also holds against the originally listed date.

The live scorecard keeps its own rule: a forecast frozen without a verified kickoff is not scored there, and is counted as `no_verified_kickoff`. For a settled review it checks the publisher final against the reviewed kickoff instead of the frozen one.
