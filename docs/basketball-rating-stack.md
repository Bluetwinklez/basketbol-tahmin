# Basketball rating stack

Do margin ratings or recalibration improve basketball winner forecasts when they are stacked on the current model? Research only. Nothing here changes a forecast.

## Protocol

Written and committed before any result was computed. Code: `scripts/evaluate_basketball_rating_stack.py`. It follows [football-rating-stack.md](football-rating-stack.md).

- **Closest earlier work.** No earlier study stacked running ratings on the model for these leagues. A frozen previous-season margin residual added nothing in EuroLeague and KBL (branch `codex/agent2-basketball-candidates`). [Regional recalibration](kanit/improvement/regional-calibration-v1) lowered accuracy and worsened log loss in ABA, UKR, TR_BSL and ARG_LNB together; it was fitted per league on half a season, here it is pooled. The [home advantage](kanit/improvement/basketball-home-advantage.md), [workload](kanit/improvement/basketball-rest-decay.md) and 25-point Elo cap (PR 172) studies changed the model's own inputs.
- **What the base already uses.** Elo with a margin multiplier, two opponent-adjusted points ratings (rates 0.04 and 0.12, uncapped), smoothed margins, rest, back-to-back and seven-day load differences, and optionally season stage and venue form. New here are the margin cap, separate home and away ratings, and learning on top of the finished forecast.
- **Base.** The walk-forward winner forecasts behind [target-picks.md](target-picks.md) for E, NBA, KBL, TR_BSL, ABA, UKR, JP_B1, JP_B2 and ARG_LNB. ECW, FEC and PBA_GOV have too little history.
- **Ratings.** Each team has a home and an away points rating. The error of the expected margin, with the result capped at 20 points, moves the rating of that venue by 0.1 and the other by 0.07. A new season keeps 75%. These are round defaults and are not tuned.
- **Features.** `margin` is home rating minus the opponent's away rating. `home_edge` is the home team's home rating minus its own away rating. Context is rest days up to 7, back-to-back, league games in the last 7 days (each for both teams) and season stage (days since the league's first game / 240, at most 1).
- **Dates.** All games of a date are predicted before any is learned. NBA and ARG_LNB use local dates, because evening games there fall on the next UTC day.
- **Stack.** Logistic regression with the base log-odds as offset, pooled, with league intercepts. The ridge penalty pulls towards the base. Each season is predicted from earlier seasons, using only games before its first date.
- **Candidates.** `recalibration` (base only), `margin`, `margin_home`, `margin_home_context`.
- **Selection.** The penalty (1, 10, 100, 1000) comes from 2017-18 to 2023-24, the candidate from 2024-25 log loss.
- **Confirmation.** 2025-26 once, after `selection.json` is committed. Paired 95% intervals resample match dates. Brier is the sum over both classes.
- **Promotion bar.** The pooled log loss gain has an interval that excludes zero, and correct picks do not fall. Results per league, without NBA and for the other candidates are descriptive and decide nothing.

```sh
python scripts/evaluate_basketball_rating_stack.py select --cache CACHE
git commit docs/kanit/basketball_rating_stack/selection.json
python scripts/evaluate_basketball_rating_stack.py confirm --cache CACHE
```
