# TR1: resolve six known missing licensed finals safely

Pinned main `bc93be90342a33112d497e1a333228eecf2138c3`. The current collector explicitly skipped six independently captured Süper Lig finals because the English Wikipedia matrix had no exact score pairs. The current [dated Italian season calendar](https://it.wikipedia.org/wiki/S%C3%BCper_Lig_2026-2027) contains all six; its page-specific CC BY-SA 4.0 footer and raw bytes were checked. Actual capture Dec 26 01:47:31 UTC, SHA256 bcf9a7f3bab24e07783daeebf300ca271ff728db399b01f1de7efa38cac1385b. The existing explicit first-leg parser accepts 16 rounds (17 has zero played games); rejected round 10 because an explicit date was unavailable, not guessed or imported. The English and Italian source provenance stays separate.

| Fixture | Official TFF identity | Final |
|---|---|---|
| Başakşehir–Erzurumspor | [317921](https://www.tff.org/Default.aspx?macId=317921&pageId=29) | 1–1 |
| Gençlerbirliği–Çorum | [317923](https://www.tff.org/Default.aspx?macId=317923&pageId=29) | 2–1 |
| Beşiktaş–Rize | [317926](https://www.tff.org/Default.aspx?macId=317926&pageId=29) | 3–0 |
| Samsunspor–Gaziantep | [317927](https://www.tff.org/Default.aspx?macId=317927&pageId=29) | 1–1 |
| Trabzonspor–Kocaelispor | [317919](https://www.tff.org/Default.aspx?macId=317919&pageId=29) | 0–1 |
| Çorum–Amed | [317915](https://www.tff.org/Default.aspx?macId=317915&pageId=29) | 0–4 |

Fresh actual [week 15](https://www.tff.org/Default.aspx?hafta=15&pageId=198) and [week 16](https://www.tff.org/Default.aspx?hafta=16&pageId=198) TFF fixture boards verify exact ordered teams, local kickoff converted to UTC, match IDs and regulation score; all six agree with retained ESPN final evidence and the dated licensed source. TFF and ESPN are corroboration only, not redistributed training snapshots. Exact source clocks/hashes and IDs are in the preview receipt. These six were already known as *pending forecast coverage* in #289; **new here is a functioning licensed fallback that actually resolves the training/settlement gate**, not new past predictions.

## Candidate implementation and actual local outcome

- Inspects optional Italian first-leg rows independently, retains primary `results` contract and puts failures under `optional_results`. Fails closed on malformed/undated rounds; no assumptions. Only recent (last 21 days), not-yet-final TR1 identities are eligible, with exact current license, page URL, hash, observed time and replayed parse required. The existing independent identity/date/score and conflict checks are retained. Already-final rows and prior overlays are preserved. Optional-source errors remain distinct and cannot stop the primary feed; a reported capture failure does not reuse an old fallback file.
- Real collector on disposable copies: ordinary English source added zero, optional Italian source added **six**. Repeat added zero. Injected optional failure after success: zero new rows, no primary errors, previous overlay byte-identical. No canonical data writes.
- Actual isolated daily-run after the six accepted rows: **85,359→85,365** historical finals, archive size stays exactly **90,222** rows, all **743** original frozen forecast files checksum-unchanged. All six changed locally from pending to `publisher_final`. The actual source snapshot is local, not committed. Preview SHA256 6326e7699929d8ecb4153b8d43666c2fd0bbac4209cf5ece75b86ff63a7e64c2.
- Original frozen decisions across six: 3/6, one-third were draws and neither predicted draw correctly. Hypothetical coverage-only football 261/510→264/516 (51.16%), Brier .604787124→.605968197, log loss 1.011145508→1.012754114; TR1 18/30→21/36 (58.33%) with Brier .562371990 and log loss .949893438. This is not a model gain. Native card unchanged: football 261/510 (51.18%), basketball 550/827 (66.51%).
- No canonical archive bytes, forecast records, live scorecard, #261 cohort or prior approval-gated source changes are included in this draft. Code and factual audit only; do not conflate local coverage with published success. Optional fallback is restricted to the first leg, not a claim of full calendar coverage.

The initial complete test run exposed the existing primary-result API contract, which was kept intact by separating the optional-source records. Targeted and complete tests rerun on the corrected implementation.
