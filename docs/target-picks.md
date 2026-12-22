# Target pick list

## Why

Published picks should hit about 70–80%. The accuracy over all games cannot get there: football 1X2 favourites win about half the time. The list therefore chooses which game and which market to publish. It changes no model, no probability and no frozen forecast.

## Protocol

Written and committed before any result below was computed. The rule is not revised afterwards.

**Leagues.** Basketball: every code in `daily.LEAGUES`. Football: every league with frozen forecasts in `data/football_ledger` (EN1, EN2, ES1, IT1, DE1, FR1, NL1, PT1, TR1, BR1).

**Predictions.** Out-of-sample predictions from the repository's own chronological backtests with the production model.

| League | Code | Model |
|---|---|---|
| E, NBA | `backtest.run` | The model `tahmin.en_iyi_model` picks from earlier seasons only |
| KBL, JP_B1, JP_B2, PBA_GOV | `asia_model.walk_forward` | `selected_policy` |
| ABA, UKR, TR_BSL, ARG_LNB | `regional_model.walk_forward` | `selected_policy` |
| ECW, FEC | `competition_model.walk_forward` | Fixed Ridge model |
| Football | `football.challenger.fit`, refitted at the start of every month | `DEFAULT_VARIANT` (`opponent`) |

EuroLeague and NBA games marked neutral are left out, because production does not forecast them. Football games whose forecast carries history issues are left out, because production refuses them.

**Markets.** Basketball winner. Football 1X2, double chance (the two most likely classes), over/under 2.5 and both teams to score. The pick is always the model's favourite side of that market.

**Season split.**

- SELECT: every walk-forward season before the last completed one.
- CONFIRM: the last completed season, used once. That is 2025-26, or 2025 for BR1, which plays by calendar year. The BR1 2026 archive is incomplete and is not used.
- LIVE: the ledger of frozen forecasts, reported last and separately. It never chooses anything. Results from 2026-27 are used nowhere else.

**Rule.** For each league and market, take the lowest threshold from 0.50 to 0.90 in steps of 0.01 whose SELECT picks number at least 100 and have a 95% Wilson lower bound of at least 0.70. No such threshold means the pair is not published.

**Double chance hurdle.** The threshold must also beat always taking home or draw on the same selected SELECT games: the lower 95% bound of the mean paired difference (hit minus home-or-draw hit, normal approximation) must be above zero. In CONFIRM the hit rate must be at least the home-or-draw rate on the same games.

**CONFIRM.** A pair passes with a CONFIRM hit rate of at least 70% on at least 20 picks. Fewer picks means unconfirmed. Pairs that fail or stay unconfirmed are not published.

**Headline.** All pairs with a SELECT threshold, pooled over CONFIRM, at most one market per game (the pair with the highest SELECT lower bound). Only leagues whose production model can forecast 2026-27 count; Japan is shown apart because its model refuses the reorganised 2026-27 leagues. Dropping the pairs that fail uses CONFIRM, so the number after dropping is no longer clean evidence. Both are reported.

**The list.** At most one market per game, the published pair with the highest CONFIRM lower bound. Basketball forecasts must also pass the existing data gate (`selection_eligible`), since stale history is not what the backtest measured. This gate does not look at outcomes. The historical games were not filtered by it.
