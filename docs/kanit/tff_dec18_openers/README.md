# Süper Lig Friday openers: T−30 availability and unchanged forecasts

Same two matches as the [#188 lineup pilot](https://github.com/Bluetwinklez/basketbol-tahmin/pull/188).
The December 18 T−30 capture qualified for **one of two** fixtures. A postgame
check found full official lineups on both pages. This does not establish that
Amed–Göztepe had a lineup available before 16:30 UTC; its initial capture
lacked one, and the retry did not return a response.

For the single qualifying fixture, only aggregate overlap is reported. The
pregame TFF XI shares **8/11** Kasımpaşa starters with its [preceding league match](https://www.tff.org/Default.aspx?macId=317918&pageId=29)
and **10/11** Fenerbahçe starters with its [preceding league match](https://www.tff.org/Default.aspx?macId=317916&pageId=29).
The prior XI references were read after the fixture. The original 16:20 UTC
capture, not the postgame page, supplies that fixture's current XI. This
is an exploratory signal, not a forecast. No player identifiers, names,
or official HTML are published in this change.

The two independent ESPN full-time results match TFF and the league's
broadcaster. The pinned pregame forecasts, both recorded December 13, scored
**1/2**: the original picked Fenerbahçe in the 0–0 draw, and Amed in its
3–0 win. No lineup-adjusted forecasts were made or inferred after the match.
Main pin `027af7524358fb448b9a120a11a86f64ae974d27` marks these fixtures
pending because its ledger predates the games. This preview does not
settle the live scorecard or change model, data, or policy.

Replay against that pin using
`PYTHONPATH=src:. python -m scripts.replay_tr1_tff_openers <capture-dir>`.
The capture directory needs the full-time ESPN responses for exact game
IDs 401888219 and 401888363, named `espn-<id>.json`.
