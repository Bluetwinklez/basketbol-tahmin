# Live forecast scorecard

## Purpose

The live forecast scorecard evaluates immutable, checksum-verified frozen forecasts against final results already stored in the repository's local ledgers. It runs offline using existing ledger files only, without contacting external data providers or modifying any ledger.

It covers two sports from one shared calculation and renders both a machine-readable JSON file (`spec: "live-scorecard-v1"`) and a Markdown summary:

- **Basketball** — class order `home`, `away`.
- **Football** — class order `home`, `draw`, `away`.

## How to run

Run from the repository root:

```bash
python scripts/live_scorecard.py
```

`scripts/live_scorecard.py` adds `src/` to `sys.path` and invokes `bbtahmin.live_scorecard.build_scorecard` and `bbtahmin.live_scorecard.markdown`, writing outputs into `docs/kanit/live_scorecard/`.
Pass `--output PATH` to generate both reports in a separate directory.

## Inputs and outputs

### Inputs

- **Basketball settlement checks:** `data/basketball_ledger/check_*.json` (`spec: "daily-research-v1"`). Most are stored as `check-delta-v1`: only what changed since the full check named in `base`. Read both forms with `bbtahmin.check_delta.CheckReader`, and never remove a full check. `data/improvement_shadow/checks/` uses the same format.
- **Basketball frozen forecasts:** `data/basketball_ledger/forecasts/*.json` (`spec: "prospective-v1"`), plus any JSON files under `data/argentina_ledger/forecasts/` and `docs/kanit/prospective/` referenced by a settlement batch's `record` path in `check_*.json`.
- **Football frozen forecasts:** `data/football_ledger/forecasts/*.json` (`spec: "football-prospective-v1"`).
- **Football daily report:** `data/football_ledger/latest.json` (`spec: "football-daily-v1"`, optional if absent).
- **Football final observations:** `data/football_fixture_checks/settlement_finals.json` (`spec: "football-settlement-evidence-v1"`, optional for older archives).

### Outputs

- `docs/kanit/live_scorecard/scorecard.json` — JSON evaluation report (`spec: "live-scorecard-v1"`), containing `data_cutoff_utc`, `definitions`, and `sports` (`basketball`, `football`).
- `docs/kanit/live_scorecard/scorecard.md` — Markdown tables rendered from the same report object.

## Definitions

All definitions below follow `src/bbtahmin/live_scorecard.py` and the `Definitions` section of `docs/kanit/live_scorecard/scorecard.md`:

- **Cohort:** One game per league and event ID, using the earliest checksum-verified frozen forecast. A timezone-aware start timestamp must be present and strictly later than the freeze time (`frozen_at < start < known_at`). Basketball finals are joined by forecast checksum (`forecast_sha256` / `payload_sha256`) and fixture identity (`event_id`, `home`, `away`) across saved settlement checks, including checks that reference earlier Argentina and prospective forecast records. Football uses `publisher_final` entries from the saved daily report joined to immutable forecasts by fixture identity and freeze time (`recorded_at_utc`). Community publisher finals lack official verification. Football finals with date-only kickoff evidence (missing `verified_start_utc`) and matches flagged for `fixture_review` are excluded.
- **Cutoff:** Latest saved settlement check timestamp (`checked_at_utc`) used, with each sport's cutoff reported separately. Basketball includes per-record check timestamps (`settlements[*].checked_at_utc`), which can follow the report's start time.
- **Accuracy:** Fraction of games where the highest-probability class occurred. Ties break in class order (`home`, `away` for basketball; `home`, `draw`, `away` for football).
- **Log loss:** Mean negative natural log of the realized class probability, floored at `1e-15`.
- **Brier:** Mean squared error of the home-win probability for basketball, `(p_home − y_home)²`. Football sums the squared probability errors over `home`, `draw` and `away` before averaging.
- **Confidence intervals:** 95% Wilson score intervals for accuracy. Log loss and Brier use the 2.5th and 97.5th percentiles of 2,000 bootstrap samples of games with replacement (`NumPy` `default_rng` seed `20261124`, reset per cohort). Games are the resampling unit.
- **Baselines:**
  - **Always home (`always_home`):** Assigns probability `1` to `home` and `0` to every other class.
  - **Expanding league rate (`expanding_rate`):** Per-league class counts from scored ledger finals known strictly before each forecast was frozen (`known_at < frozen_at`). Adds one prior count per class, giving a uniform forecast at cold start. Basketball uses the earliest saved final capture time. Football matches the earliest independent observation visible at the daily report cutoff by provider identity (or unambiguous archive identity), teams, verified kickoff and score. A game missing a matching observation time can contribute to model metrics without contributing to the historical counts.
  - **Market (`market`):** Complete decimal odds strictly greater than `1` in the frozen prediction (`decimal_odds` by class, or `oran_ev` and `oran_dep` for basketball) come first. Otherwise `src/bbtahmin/market_join.py` looks for the game in the archived Iddaa snapshots under `data/observations/odds` and `data/observations/football_odds`. The league and both teams must match exactly one identity, start times must agree within 15 minutes, and the capture must be strictly before tipoff. The latest such price is used. It can be many hours old, can be later than the forecast freeze and is not a closing price. Ambiguous and unmatched games get no market; `market_join` in the JSON counts them by reason and lists team names that could not be resolved. Normalizes reciprocals to sum to one. When odds are present, the `Market` row and its companion rows cover the same odds-available games; otherwise the row is reported as `Market (no market data)` with `n = 0`.
  - **Fixed blend (`fixed_blend_same_games`):** 10% model and 90% market on the market games. The weight comes from `odds.market_blend`, was set in advance and is never tuned on these games. Football uses the same weight as a normalized weighted geometric mean over the three classes. The weight was measured only on NBA closing odds ([accuracy review](accuracy-review.md)).
- **Calibration:** Grouped by highest forecast probability in left-closed 10 percentage-point bins, with `100%` included in the last bin (`90%–100%`). Observed frequency is the fraction whose top pick occurred. Bins begin at `50%` for basketball (`50%–60%` through `90%–100%`) and `30%` for football (`30%–40%` through `90%–100%`) to cover all 1X2 favourites.
- **Football class diagnostics:** Per-class pick and outcome counts, mean probabilities, a confusion matrix (actual rows, predicted columns) and draw-probability calibration.
- **Basketball score diagnostics:** Mean absolute margin and total errors, measured coverage and mean width of the frozen 80% intervals, and winner accuracy for probability and margin picks on games where the two picks disagree. Every measure uses its own available-field denominator. Zero predicted margins are excluded from the disagreement comparison.
- **Selected forecasts** (`sports.<sport>.selected_forecasts`): a fixed policy (`SELECTION_POLICY`), registered `2026-12-23T00:00:00+00:00`. A game is selected when its favourite probability is at least `0.65` (basketball) or `0.60` (football 1X2). ABA, E (EuroLeague) and KBL are left out of this tier only, because their favourites were overstated or below the always-home baseline at registration; they stay in every other table. Two cohorts are reported and never pooled: `prospective` (frozen at or after registration, the only prospective evidence) and `retrospective` (frozen before; thresholds and exclusions were chosen after those results were seen). Each shows `n`, coverage (`n` over all scored games of that cohort, excluded leagues included), accuracy with the Wilson interval, log loss, Brier, games removed by the exclusion, and per-league rows with each league's share of the selected set. Read the shares first, since one league (for example ECW) can dominate and inflate the total. An empty cohort shows `—`.
- **Football double chance** (`sports.football.double_chance`): the two most likely 1X2 classes, using the same `1X`, `X2`, `12` definition and tie order as [the double-chance export](football-double-chance.md). A hit means either class occurred. Reported with `n`, a Wilson interval and, on the same games, the rate from always taking home or draw. This is an easier target and must not be compared with 1X2 accuracy.
- **Target picks** (`target_picks`): hit rate of the [target pick list](target-picks.md) rules on games that started at or after the policy registration. Earlier results are never added. A later registration group has its own rows and is not in the total or the bands. `core` counts the main list's picks of at least 80% a second time from their own start, and `double_chance_types` splits double chance picks into "12" and 1X or X2; no rule uses that split.
- **Ledger availability:** Counts by sport and league for scored, pending and applicable exclusion categories. Football disputes list the event and reason. Missing observation time is a subset of scored football games.

## Latest results

Use the [generated Markdown report](kanit/live_scorecard/scorecard.md) or its [JSON counterpart](kanit/live_scorecard/scorecard.json) for the current sample sizes, exclusions, metrics and data cutoff. The local app exposes the same report at `/performance`.

The [GitHub sports data workflow](../.github/workflows/sports-data.yml) generates both scorecard files in a temporary directory and publishes them after successful generation. If the scorecard step fails, eligible data and forecast updates can still publish, the previous scorecard stays in place and the run reports failure with the scorecard outcome. Refer to the cutoff printed in the report when citing results.

## Freshness watchdog

`scripts/check_freshness.py` checks saved files read-only (standard library only, no network, no writes) and prints one `OK` or `STALE` line per check with its age in hours and limit:

- **Football ledger:** `data/football_ledger/latest.json` (`checked_at_utc`), at most `36` hours old.
- **Basketball ledger:** newest `data/basketball_ledger/check_*.json` (`checked_at_utc`, readable directly in both full and `check-delta-v1` files), at most `36` hours old.
- **Target pick list:** `docs/kanit/live_scorecard/target_picks.json` (`generated_at_utc`), at most `36` hours old.
- **Basketball odds snapshot:** newest `data/observations/odds/iddaa_*.json` (`captured_at_utc`), at most `30` hours old with at least one priced `moneyline` row (`home_odds`, `away_odds` > 1).
- **Football odds snapshot:** newest `data/observations/football_odds/iddaa_*.json` (`captured_at_utc`), at most `30` hours old with at least one priced `three_way` row (`home_odds`, `draw_odds`, `away_odds` > 1).

Basketball and football bulletin snapshots are stored in separate directories with separate schemas, so they are checked separately. Missing, unreadable, invalid, zero-priced, or future-dated (more than `1` hour ahead) inputs fail and exit `1`. Pass `--root` or `--now` (ISO 8601 UTC) to check another directory or timestamp.

The [watchdog workflow](../.github/workflows/watchdog.yml) runs the script four times a day (`41 3,9,15,21 * * *` UTC) and on manual dispatch with read-only permissions, no secrets, and no issue creation. A second job runs `scripts/audit_target_picks.py` on the full history. It fails when a pick the list showed is neither counted, pending, excluded with a reason, nor overdue, or when a counted hit differs from the stored final.

## Limitations

- **Football observation coverage:** A missing first-seen timestamp does not establish when a game could have informed the baseline. The report counts scored games with no usable observation and excludes those games from the expanding history. A visible disputed or incompatible final is excluded from scoring and reported.
- **No market data:** When neither the frozen forecast nor the archived bulletin has complete decimal odds, the report shows market sample size zero. Basketball snapshots from 23 October 2026 23:09 UTC until the late December parser repair contain no prices because the bulletin changed its market names; they are not backfilled. The bulletin also lists some heavy favourites at `1.00` instead of a real price. These games are counted as `incomplete_price` and get no market, so market rows under-represent lopsided games and must only be compared with the model rows for the same games. Football odds collection starts after that. Any market comparison uses only matches with matching recorded odds.
- **Matches without verified start timestamps are excluded:** Only games with a timezone-aware start strictly after the freeze are scored. In football, finals with date-only kickoff evidence (missing `verified_start_utc`) and matches flagged for `fixture_review` are excluded. The generated report lists the date-only exclusions by league.
- **Unverified football publisher finals:** Football relies on community `publisher_final` entries from `data/football_ledger/latest.json`, which lack official verification.
- **Small per-league samples:** Small per-league cohorts can produce wide 95% confidence intervals. See the league rows in the generated report.

## How not to read the results

- **No profitability or market-beating claim:** Beating naive baselines (`Always home` or `Expanding league rate`) is not evidence of beating betting markets or generating profit. Check the market sample size and the matched model row before making a comparison.
- **Not a general performance guarantee:** Point estimates on small per-league cohorts or sparse calibration bins have wide uncertainty and should not be extrapolated as stable long-run accuracy.
- **Not proof of complete coverage or official verification:** Excluded matches without verified kickoff times and unverified community publisher finals mean the scored cohort is a filtered subset of ledger activity.
