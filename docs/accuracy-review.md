# Accuracy review (October 2026)

Why forecasts look weak, what was changed, and the measured effect. All comparisons use the same data, the same seasons and each module's own chronological walk-forward; the old numbers come from the previous commit run on the identical archive.

## Diagnosis

- **The live sample is too small to judge.** 25 settled basketball forecasts, 16 correct (64%). The 95% interval is roughly 45–83%.
- **Early season is the model's weakest period.** In the KBL walk-forward the first 30 games of a season hit 52%, games after the 180th hit 64%. Early-season probabilities are also overconfident (59% stated, 52% observed).
- **The ceiling of a scores-only model is low.** EuroLeague 2021–26: score model 64.65% vs "home always wins" 63.16%. Market odds, rosters, transfers and injuries are not model inputs. No historical odds archive is checked in, and odds/source hosts are not reachable from the evaluation environment.

## Changes

1. **Extended basketball features, selected per league on the preceding season** (`ozellik.select_columns`): season phase (`min_games_log`, `early`, `elo_diff_early`, `rmarj_12_early`), shrunk season-to-date margin, home-only/road-only form and previous-season margin. They help some leagues and hurt others (FEC, VTB, ABA, TR_BSL in exploratory tests), so each fold picks base or extended columns using only its validation season's log loss. Frozen shadow pipelines keep the base columns.
2. **Football default model is now the opponent-adjusted candidate** (`football/challenger.DEFAULT_VARIANT='opponent'`) for daily runs, CLI and MCP. `--model baseline` is still available.
3. **Windows-style ledger paths** (`data\...`) now resolve in the local application on Linux/macOS. 97 of 589 settlement records were affected; their frozen predictions previously did not display.

## Measured effect

Core leagues, `backtest --ilk-test 2021` (score model `skor`; test seasons 2021-22 to 2026-27 partial):

| League | Games | Log loss before → after | Accuracy before → after |
|---|---:|---|---|
| EuroLeague | 1,751 | 0.6169 → 0.6167 | 64.65% → 64.65% |
| EuroCup | 1,034 | 0.6101 → 0.6088 | 65.96% → 65.86% |
| NBA | 6,608 | 0.6199 → 0.6194 | 65.78% → 66.03% |
| NBL | 874 | 0.6660 → 0.6620 | 59.50% → 60.07% |

Separate league modules, each module's own `walk_forward` (selected/default policy):

| League | Games | Log loss before → after | Accuracy before → after |
|---|---:|---|---|
| ECW | 271 | 0.5764 → 0.5657 | 71.96% → 70.11% |
| FEC | 275 | 0.6130 → 0.6130 | 67.27% → 67.27% |
| VTB | 283 | 0.4257 → 0.4257 | 81.27% → 81.27% |
| ABA | 2,663 | 0.5263 → 0.5269 | 73.15% → 73.30% |
| UKR | 584 | 0.5172 → 0.5168 | 72.26% → 72.60% |
| TR_BSL | 2,014 | 0.5637 → 0.5643 | 71.95% → 71.85% |
| ARG_LNB | 865 | 0.6370 → 0.6370 | 64.74% → 64.74% |
| KBL | 1,872 | 0.6602 → 0.6604 | 61.65% → 61.70% |
| JP_B1 | 2,219 | 0.5877 → 0.5834 | 68.63% → 69.09% |
| JP_B2 | 1,260 | 0.5699 → 0.5699 | 70.32% → 70.32% |

Football (existing same-cohort comparison, 3,973 finals in 2025–26, [details](football-ensemble.md)): 1/X/2 accuracy 47.80% → 49.18%, multiclass log loss 1.02993 → 1.01780; lower log loss in 14 of 17 leagues.

**The basketball gain is small:** about +0.1 accuracy points pooled and slightly lower log loss, within noise for most single leagues. The football default change is the largest measured improvement.

## Tried and rejected

| Idea | Result |
|---|---|
| Phase-aware Platt calibration (score × early-season term) | Worse log loss in every league tested |
| Carrying last season's scoring form instead of resetting it | Mixed, worse in EuroCup |
| Resetting teams returning after 2+ seasons; new teams starting below 1500 Elo | Mixed, worse in EuroCup, ECW, Japan |
| Carrying EuroCup ratings into EuroLeague (and back) | EuroLeague slightly better, EuroCup worse (0.6101 → 0.6144); not adopted to avoid fitting test seasons |
| Adding the 207 missing TR1 2025–26 scores to the history ([paired test](tr1-history.md), 88 games of 2026–27) | Bar missed: log loss 0.9177 → 0.9181, double chance picks of at least 75% 49/58 → 46/55 |

## Closing odds (NBA), measured after the first PR

NBA closing moneylines for 2014-15…2022-23 were collected with the repository's existing SBR collector (`topla --sbr-izni`; the site's terms ask for written permission, and the file `data/oranlar.parquet` is deliberately **not committed**). Walk-forward, 2017-18…2022-23, 6,758 games with odds:

| Probability source | Log loss | Accuracy |
|---|---:|---:|
| Model (score model, extended features) | 0.6277 | 64.84% |
| No-vig closing market | 0.6070 | 67.15% |
| Model + market as a regression feature | 0.6094 | 66.79% |
| Logistic stack of both | 0.6087 | 66.84% |
| Logit blend, 10% model / 90% market | 0.6069 | 66.91% |

The market beats the model in every one of the six seasons. The model adds almost nothing on top of the closing line. `odds.market_blend` and a "Birleşik" line in `tahmin` (NBA only, when odds are supplied) implement the 10/90 blend; the frozen default forecast is unchanged. Limits: closing lines from one archive; Iddaa odds for other leagues have higher margins and are not validated; no other league has a historical odds archive.

## Tried: roster continuity (already in the repo)

`k_kadro_diff` / `k_kadro_ort` (minute share of last season's rotation) were already implemented and previously rejected. Re-tested on top of the extended features: EuroLeague 0.6169 → 0.6174, EuroCup 0.6105 → 0.6114, NBA 0.6193 → 0.6192 log loss. Not adopted.

## Not done: what would move accuracy materially

- **Odds for leagues other than the NBA.** Only the NBA has a historical odds archive here; Iddaa snapshots cover only recent days.
- **Roster continuity and transfers**, especially for European pre-season and early rounds.
- **Player availability** (injuries, rest) as a validated model input, not only display context.

## Japan in the reorganised 2026-27 leagues (December 2026)

| Change | Result |
|---|---|
| Serve B.PREMIER and B.ONE with the existing model ([protocol and result](japan-transfer.md)) | Passed. Picks of at least 75%: 77/88 and 119/143. All games: accuracy 70.0% and 69.8%, log loss 0.574 and 0.583 against 0.691 for the home-win rate. Not an untouched test: 224 of the games had been scored in October. No model change. |

## Tried in December 2026 (closed pull requests)

Figures are taken from each PR body. "not stated" means the PR body does not give the value.

| Idea | Sport | Sample | Correct before → after | Brier / log loss direction | Verdict | PR |
|---|---|---:|---|---|---|---|
| Euroleague/EuroCup match load as an added feature | Basketball (BSL) | 525 | 70.29% → 71.05% (+4 correct) | Brier 0.1991 → 0.1968 (better); log loss 0.5839 → 0.5852 (worse) | Not recommended for production; all paired intervals include zero | [PR 132](https://github.com/Bluetwinklez/basketbol-tahmin/pull/132) |
| Elo-adjusted recent form (last six wins above Elo) | Basketball (BSL) | 525 | 380 → 381 | Brier 0.18872 → 0.18862 (better); log loss 0.55929 → 0.55899 (better) | Nothing promoted; all paired 95% intervals include zero; 2024–25 losses worsened | [PR 156](https://github.com/Bluetwinklez/basketbol-tahmin/pull/156) |
| Same-season CBA total-score correction | Basketball (CBA) | 1,538 | 1,136 → 1,136 (both arms) | Unchanged: Brier 0.175720, log loss 0.523337; total MAE 15.690 → 15.309 | Do not promote; 40-minute seasons worsen on MAE | [PR 161](https://github.com/Bluetwinklez/basketbol-tahmin/pull/161) |
| Overtime workload adjustment (7-day window) | Basketball (BSL) | 525 | 372 → 374 winner picks | Brier 0.380774 → 0.382086 (worse); log loss 0.564586 → 0.565637 (worse) | Research only; pooled intervals include zero | [PR 167](https://github.com/Bluetwinklez/basketbol-tahmin/pull/167) |
| Elo blowout cap at 25 points | Basketball (NBA, EuroLeague, BSL, KBL) | 4,773 | 3,140 → 3,138 | Worse in last completed and partial current seasons; BSL worse on both in all three samples | Hold production model | [PR 172](https://github.com/Bluetwinklez/basketbol-tahmin/pull/172) |
| Leakage-safe winner-probability blend (fixed 25%) | Basketball | 538 | 359 → 359 | Brier 0.199896 → 0.199576 (better); log loss 0.578175 → 0.577518 (better) | Do not promote; day-block accuracy delta interval −0.54 to +0.55 pp | [PR 186](https://github.com/Bluetwinklez/basketbol-tahmin/pull/186) |
| England club draw residuals | Football (EPL, Championship) | 1,317 | 589 → 589 | 2025–26 Brier 0.633364 → 0.633448 (worse), log loss 1.051174 → 1.050954 (better); 2026–27 partial Brier 0.640687 → 0.639099 and log loss 1.061024 → 1.057927 (both better) | No promotion; intervals include zero | [PR 168](https://github.com/Bluetwinklez/basketbol-tahmin/pull/168) |
| Draw thresholds for the 1X2 gap | Football | 429 | 216 (reference); best hindsight cutoffs add +3 (global) and +2 (gap) | not stated (no calibration claim) | Diagnostic only; not a candidate | [PR 210](https://github.com/Bluetwinklez/basketbol-tahmin/pull/210) |
| League-specific football draw odds | Football | 482 | 243 → 244 | Brier 0.609787 → 0.611074 (worse); log loss 1.018270 → 1.020235 (worse) | Do not promote | [PR 232](https://github.com/Bluetwinklez/basketbol-tahmin/pull/232) |
| Draw decision threshold rule (chronological test) | Football | 38 (test set; threshold chosen on 402) | 22 → 22 of 38; 0 of 10 draws caught | Brier 0.565926 and log loss 0.952670 unchanged | No promotion; selected threshold 0 pp | [PR 243](https://github.com/Bluetwinklez/basketbol-tahmin/pull/243) |
| Prior head-to-head draws | Football | 1,217 | 551 → 542 | Brier 0.631805 → 0.634155 (worse); log loss 1.049370 → 1.053283 (worse) | Rejected for production; draw picks 0 → 52 | [PR 181](https://github.com/Bluetwinklez/basketbol-tahmin/pull/181) |
| Team-specific English venue effects | Football (EN1, EN2) | 937 earlier; 380 later | 430 → 421 (earlier); 166 → 173 (later) | Later: Brier 0.638595 → 0.640856 (worse); log loss 1.058444 → 1.061209 (worse) | Do not promote; no draws picked | [PR 171](https://github.com/Bluetwinklez/basketbol-tahmin/pull/171) |
| Short domestic turnaround (English football) | Football (Premier League, Championship) | 1,317 | 600 → 598 | Brier and log loss worse in both target seasons (values not stated) | Keep production unchanged | [PR 173](https://github.com/Bluetwinklez/basketbol-tahmin/pull/173) |
| Opponent-adjusted 8-game form | Football | 937 (2025–26); 380 (2026–27 so far) | 434 → 431; 166 → 170 | 2025–26 Brier 0.632180 → 0.632201 (worse), log loss 1.049678 → 1.049597 (better); 2026–27 Brier 0.638650 → 0.638769 and log loss 1.058539 → 1.058696 (both worse) | Do not promote; no draws predicted | [PR 174](https://github.com/Bluetwinklez/basketbol-tahmin/pull/174) |
| Empirical team goal histograms | Football (EN1, EN2) | 1,318 | 601 → 601 (fitted weight zero) | Unfitted diagnostic (+7 correct): Brier and log loss worse in both seasons | Research only; not promoted | [PR 177](https://github.com/Bluetwinklez/basketbol-tahmin/pull/177) |
| Prior-season shots on target (Süper Lig) | Football (Süper Lig) | 99 (2025–26); 126 (2026–27) | 46 → 48 (2025–26); 71 → 70 (2026–27) | 2025–26 Brier and log loss worse; 2026–27 probability scores improve (values not stated) | Do not promote; all paired intervals cross zero | [PR 178](https://github.com/Bluetwinklez/basketbol-tahmin/pull/178) |
| Class-bias correction | Football | 429 | 216 → 218 | Brier 0.611488 → 0.612515 (worse); log loss 1.021331 → 1.023835 (worse) | Not proposed for deployment | [PR 192](https://github.com/Bluetwinklez/basketbol-tahmin/pull/192) |
| Süper Lig archive repair at 1-day and 7-day cutoffs | Football (Süper Lig) | 134 (expanded cohort); 36 (community cohort) | 134-game: 77/134 (1-day), 76/134 (7-day), stated unchanged; 36-game: 13 → 15 (1-day), 15 → 14 (7-day) | Brier and log loss worse in both comparisons | Research only; no forecast, model or archive change | [PR 194](https://github.com/Bluetwinklez/basketbol-tahmin/pull/194) |
| Similar-fixture calibration | Football | 429 | 216 → 216 (0 pick changes) | Brier 0.611488 → 0.618310 (worse); log loss 1.021331 → 1.032597 (worse) | Do not promote | [PR 196](https://github.com/Bluetwinklez/basketbol-tahmin/pull/196) |
| Previous-season scoreless tendency | Football | 429 | 216 → 217 | Brier 0.611488 → 0.612546 (worse); log loss 1.021331 → 1.022802 (worse) | Do not promote | [PR 197](https://github.com/Bluetwinklez/basketbol-tahmin/pull/197) |
| Regulation-only coverage (follow-up to #197) | Football | 429 | 216 (frozen) → 215 (candidate) | Brier 0.613267 and log loss 1.023722 both worse than frozen | Do not promote | [PR 198](https://github.com/Bluetwinklez/basketbol-tahmin/pull/198) |
| Official promotion status | Football (England, France, Türkiye) | 429 | 216 → 216 | Brier 0.611488 → 0.611683 (worse); log loss 1.021331 → 1.021483 (worse) | No deployment | [PR 200](https://github.com/Bluetwinklez/basketbol-tahmin/pull/200) |
| Shared scoring shocks | Football | 429 | 216 → 216 | Brier 0.611488 → 0.611225 (better); log loss 1.021331 → 1.020704 (better); both worse in FR1, NL1, TR1 | Do not promote | [PR 205](https://github.com/Bluetwinklez/basketbol-tahmin/pull/205) |
| Team residuals against prior evidence | Football | 482 | 243 → 241 | Brier 0.609787 → 0.611295 (worse); log loss 1.018270 → 1.020188 (worse) | Not promoted | [PR 234](https://github.com/Bluetwinklez/basketbol-tahmin/pull/234) |
| Calibration by favourite side and gap | Football | 505 | 257 → 257 (no top picks changed) | Brier 0.607453 → 0.608540 (worse); log loss 1.014929 → 1.016553 (worse) | Reject | [PR 245](https://github.com/Bluetwinklez/basketbol-tahmin/pull/245) |
| Three-match squad core vs latest starting XI | Football | 18 clubs; 198 player slots | not a 1X2 result; lineup slots hit: last XI 155, frequency 147 | not stated | Reject as a replacement | [PR 190](https://github.com/Bluetwinklez/basketbol-tahmin/pull/190) |
| Capped home/away margin ratings, rest and recalibration stacked on the model | Basketball (9 leagues) | 4,216 | 2,869 → 2,854 | Brier 0.41287 → 0.41146 (better); log loss 0.59897 → 0.59751 (better) | Do not promote; correct picks fall and the log loss interval includes zero | [PR 264](https://github.com/Bluetwinklez/basketbol-tahmin/pull/264) |

Do not repeat these without new pregame information.

Rough sample size: a 2-point accuracy gain needs about 1,000 paired games when the two models disagree on 5% of picks, and about 2,000 at 10% (80% power, 5% two-sided).
