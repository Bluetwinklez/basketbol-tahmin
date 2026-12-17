# BSL: exact-time score matching, separate from model history

On main `5893e22`, the daily reader returned eight round-10 fixtures and zero exact-time finals. The final for Bordo Bandırma–Beşiktaş was in model history under a day-only key, not its fixture key `TR_BSL_BID2026_1518187`. The day-only row must not be promoted to a midnight or inferred-tip result.

The collector keeps a separate atomic `TR_BSL_finals.json` under the existing refresh output directory. A candidate must be marked ended, carry a full start time coherent with the fixture time and earlier than capture, and have positive, untied scores that agree with standings for the same ordered teams and Istanbul date. Once stored, the same score keeps its original observation timestamp; conflicting confirmed revisions fail closed. The daily reader exposes the stable fixture ID for settlement. If the fixture page moved one published regular-season week ahead of the standings, the previous advertised board is validated against the same league, stage and team inventory before use. This is not a full historical backfill, and missing or uncorroborated finals remain pending.

## Live-source check, 2026-12-09 UTC

An isolated refresh used the actual [beIN fixture page](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur) and [standings](https://beinsports.com.tr/lig/basketbol-super-ligi/puan-durumu). All eight round-10 finals matched the [TBF round report](https://www.tbf.org.tr/ligler/21278/haber/turkiye-sigorta-basketbol-super-ligi-nde-10-hafta-geride-kaldi-2026-12-07) for ordered teams, starting hour and final score. For example, event 1518187 retained its key, tip 16:00 UTC and final 80–87. The model parquet stayed byte-identical (4,135 matches; SHA-256 `6a0f66e757432ac9a06f908d41d8128a276155fb59308a2570b775b8674229f7`). Provider inputs are not committed. No live forecasts, archive, fitted model or previously reported outcome were changed. Eight verified results is coverage, not accuracy or eight newly scored forecasts.

The tests use synthetic fixtures and a pregame frozen record to verify settlement without rewriting it, including incomplete boards and changed scores. The TBF report is an independent check for this sampled round, not a production dependency.

## Next-day live replay, 2026-12-12 UTC

The published main snapshot [`f64c102`](https://github.com/Bluetwinklez/basketbol-tahmin/blob/f64c102e4b898dac42f01fc6cad1a460167c474f/docs/kanit/live_scorecard/scorecard.md#basketball) had eight BSL fixture rows, zero timestamped finals, and 51 pending BSL forecasts. Before the UTC date roll, the round-11 beIN board showed one ended game but the corroboration gate admitted zero.

After the date rolled, another isolated run of `collect(first=2026, last=2026)` using the real fixture and standings pages returned eight fixture rows and **one exact-time final**: event `TR_BSL_BID2026_1518199`, Glint Çayırova Belediyesi 88–81 Aliağa Petkim Spor. Both pages agree; the [broadcaster's published highlights](https://www.youtube.com/watch?v=TopqGSRIXi4) confirm the score, and the [TBF programme](https://tbf.org.tr/ligler/16026/haber/turkiye-sigorta-basketbol-super-ligi-nde-11-hafta-basliyor-2026-12-10) confirms the fixture and scheduled start of 16:00 UTC. The club site served a no-score fixture in this check, not an independent result. The earliest accepted final snapshot was captured at 01:53:16 UTC; that is not an inferred end timestamp.

The same previously checksum-frozen production-ledger prediction was settled locally with the exact ID and start: home 58.88%, correct winner, binary Brier .169099 and log loss .529696. This is one verified source case, not an accuracy estimate or a new published settlement. The second real refresh kept the separate exact-final snapshot byte-identical. The temporary model archive grew from 4,135 to 4,136 matches with one routine calendar-day-only row for the new game; all previous scores, teams and start fields were unchanged. None of the refreshed archives, frozen forecasts, scorecards, or raw provider responses were committed. No week-11 shadow aggregate was calculated.

Targeted regression replay: `python -m pytest -q tests/test_turkey_refresh.py tests/test_daily_e2e.py tests/test_live_scorecard.py` (42 passed).

## Read-only audit of the 51 pending production-ledger forecasts, December 13 UTC

Pinned main `fabab43f077a5c502d3855b2925a6d65eec0818f` still returned eight fixture rows and **zero timestamped BSL finals** from the regular reader. The published scorecard therefore showed all 51 BSL records as pending. This is a settlement-coverage gap, not evidence that those forecasts were wrong or missing.

The offline audit enumerated the earliest checksum-verified pretip production-ledger records, excluding experimental ledgers. It resolved the original fixture IDs using the pinned provider registry and required an exact tip and ordered pair of club identities. It checked `matchEnded`, unchanged exact start, a valid score, and agreement between the beIN round board and standings. In addition, every local settlement required matching ordered teams, Istanbul date/time and scores in the independent TBF weekly result report. Those listed federation start times are not evidence of the time of the final whistle.

| BSL week | Pinned pending | Locally verified finals | Correct from existing forecasts |
| --- | ---: | ---: | ---: |
| 5 | 3 | 3 | 2 |
| 6 | 8 | 8 | 5 |
| 7 | 8 | 8 | 5 |
| 8 | 8 | 8 | 5 |
| 9 | 8 | 8 | 7 |
| 10 | 8 | 8 | 7 |
| 11 | 8 | 5 | 4 |
| **Total** | **51** | **48** | **35** |

Local accuracy **35/48 (72.9%)**, one-probability Brier **0.199162**, log loss **0.584555**. Only the three not-yet-started December 13 games remained pending. This is local evaluation of published immutable predictions with newly matched finals, **not a published scorecard update or model improvement**. No future games, experimental #144 results, or changed forecasts entered the calculation. No collector behavior, original ledger, or model input is changed by the audit. The normal collector still does not scan weeks 5–11 during each refresh.

Federation sources: [5](https://tbf.org.tr/ligler/bsl-/haber/turkiye-sigorta-basketbol-super-ligi-nde-5-hafta-heyecani-yasandi-2026-10-25), [6](https://www.tbf.org.tr/ligler/19080/haber/turkiye-sigorta-basketbol-super-ligi-nde-6-hafta-noktalandi-2026-11-02), [7](https://www.tbf.org.tr/ligler/kbbl/haber/turkiye-sigorta-basketbol-super-ligi-nde-7-hafta-karsilasmalari-oynandi-2026-11-09), [8](https://tbf.org.tr/haber/turkiye-sigorta-basketbol-super-ligi-nde-8-hafta-geride-kaldi-2026-11-15), [9](https://www.tbf.org.tr/ligler/bsl-1968-1969/haber/turkiye-sigorta-basketbol-super-ligi-nde-9-hafta-tamamlandi-2026-11-22), [10](https://www.tbf.org.tr/ligler/21278/haber/turkiye-sigorta-basketbol-super-ligi-nde-10-hafta-geride-kaldi-2026-12-07), [11](https://www.tbf.org.tr/ligler/17194/haber/turkiye-sigorta-basketbol-super-ligi-nde-11-hafta-heyecani-yasaniyor-2026-12-12). Use `scripts/audit_bsl_pending_rounds.py --repository PINNED_MAIN --evidence EVIDENCE_DIR` from this checkout with `PYTHONPATH=src:.`. Evidence names: `bein-r{5..11}.json`, matching `.utc` captures, `standings.html` + `standings.utc`, and `tbf-results.json` (normalized rows, see `tbf_results`). The JSON it prints includes individual frozen record checksums and input fingerprints; the raw publisher data are not committed.

## Complete fixed 51-forecast replay, 2026-12-14 UTC

The independent [TBF round-11 final report](https://tbf.org.tr/ligler/8873/haber/turkiye-sigorta-basketbol-super-ligi-nde-11-hafta-geride-kaldi-2026-12-13)
now gives all eight finals. The three former pending matches passed the
same beIN match ID, season/round, ordered teams, exact tip, standings
corroboration and federation score gates:

| beIN event | Official final | Tip (UTC) | Frozen production winner pick |
| --- | --- | --- | --- |
| 1518200 | Türk Telekom 99–82 Trabzonspor | Dec 13, 10:00 | Correct |
| 1518197 | Bursaspor 87–81 Esenler Erokspor | Dec 13, 12:30 | Incorrect |
| 1518196 | Beşiktaş 76–71 Denizli | Dec 13, 15:00 | Correct |

On the **unchanged** pinned [main ledger](https://github.com/Bluetwinklez/basketbol-tahmin/tree/6a3fb88e3746dd210f5fbf8c62c0e1c368448246/data/basketball_ledger),
the replay now matches **51/51** pretip records in round order:
3 (round 5), then 8 each in rounds 6–11. The exact historical 48 match
entries stay identical. The full fixed set scores **37/51 (72.55%)**,
one-probability Brier **0.196355**, log loss **0.578096**. Round 11 alone:
**6/8**, Brier **0.158602**, log loss **0.493293**. This is the local
evaluation of production-ledger predictions previously left unresolved.
It is **not** an update to the live scorecard, a promoted model or a
combination with the independent #144 shadow experiment.

A repeated run using the same inputs produced the [identical receipt](./rounds-5-11-federation-replay-2026-12-14.json),
SHA-256 `64f9263286965446ac10477a0ea68d27daa4a668cfb58c21715c0d7fba8e968e`.
Every local ledger input matched its pinned Git blob. Removing the three
Sunday federation rows from the same later beIN capture recovered exactly
the earlier 48 matched entries; changing just the Beşiktaş score in the
federation input admitted 50 and held that one conflict. The 5–10 beIN
boards were byte-identical to the prior captures. The observation time in
the receipt is not the final whistle. Raw publisher bodies, forecasts,
training archives and main scorecard were not committed or altered.
