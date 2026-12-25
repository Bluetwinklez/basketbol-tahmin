# First local activation preflight — 24 December 2026

**Not the official 500-pair run; no scored result or model promotion.** Pinned main `85937d4b35d9736c86827cad64cbe86d0ac6117c`. Registration starts 00:00Z on December 24. The published report on that revision was still the December 23 14:28Z zero-pair report; the daily refresh backup is scheduled 06:30Z. The [01:49Z watchdog](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/51485930699) succeeded but did not publish the stack.

The unchanged, registered runner executed at the real post-start clock into a **separate local directory**, not the canonical shadow ledger. First run 01:54:17Z: 42 new, 42 verified, no skips, no settlements, no primary decision. Second run 01:54:33Z: zero new, 42 reused, every original pair file byte-identical. All 42 have strict future verified UTC starts: earliest Dec 26 12:30Z, latest Dec 29 20:15Z. EN1 13, EN2 24, PT1 5. Three top classes differ from the base, but no outcome is known and this is not accuracy. No pair was pushed into the canonical ledger, no threshold or coefficient changed.

## Date leakage versus equal information

Independent replay across eight league/cutoff groups confirmed that replacing every final score on/after the relevant training cutoff (17 row mutations across three groups; other groups had zero such finals) leaves all 42 recorded feature vectors unchanged. This tests **score leakage by date**, not historical first availability. Current archive file hashes match the activation records; each original base normalized archive hash differs from the current normalized archive hash. The latest capture timestamp can be a recapture of an old result: it does not tell us when that result first became available.

To distinguish a recapture from archive drift, the EN2 group with the most late capture stamps was replayed against the exact archive published with both original forecast files in [commit af50582](https://github.com/Bluetwinklez/basketbol-tahmin/commit/af50582d23746bb59f8bc79806ab872023c3ba01) on Dec 19, at 12:45:33Z. We retrieved all 17 EN2 archive/overlay/review blobs from its complete Git tree, verified Git blob hashes, and checked both original forecast files also match that tree. No results after the match start are involved.

- Before the Dec 19 exclusive cutoff, 7,928 eligible prior finals in that published EN2 snapshot versus 7,929 in the new one; no missing or changed common rows. The extra archive row is Lincoln–Norwich dated Dec 13, 2–2, recorded by the licensed supplemental archive later ([source attribution](https://en.wikipedia.org/wiki/2026%E2%80%9327_EFL_Championship)). This is evidence of a later archive addition, not an independently verified official score.
- Both pairs have exactly identical Pi and Elo features against the old and current snapshots. Rest/stage features change, because the available calendar changed between the original freeze and activation. The extra historical final by itself is not proved to have caused these calendar changes.

| Exact fixture | Replay with original published archive | Activation archive | Top-class change |
|---|---|---|---|
| Bolton–Burnley | home .369151 / draw .251581 / away .379268 | home .386889 / draw .253397 / away .359714 | Yes |
| Sheffield Utd–Middlesbrough | home .356591 / draw .274703 / away .368706 | home .354011 / draw .278098 / away .367891 | No |

Both versions precede kickoff and neither reads the upcoming results. Nevertheless, this is **not an equal-information comparison**: one of two choices changes merely because the candidate uses the later calendar snapshot. The date-based cutoff alone cannot verify the claim that all inputs existed at the original freeze. The original normalized archive hash covers all leagues; this targeted replay verified the relevant EN2 blobs, not a full reconstruction of all leagues or all 42 original source snapshots.

Keep the registered 500-pair experiment unchanged, reporting this limitation. A future genuinely equal-information comparison should persist the exact odds-free input rows or feature snapshots at the original freeze (or recreate a verified immutable original archive by content hash), and use a separate registration/ledger if the model or input rule changes. No rewriting historical pairs or retrospectively selecting fixtures.

Native scorecard stays football **259/507 = 51.08%**, basketball **524/782 = 67.01%**. The new model has zero published settled pairs. No early verdict; next check the scheduled refresh has published first official pairs and retain the fixed 500-pair decision.

Reproduce from retained local evidence (original commit tree, 17 source blobs, real-clock pair files and both run reports):

```sh
PYTHONPATH=src:. python scripts/audit_football_stack_activation.py . /path/to/activation-capture
```

The public receipt contains derived features, hashes and counts; local pair files and source captures are not placed in the registered production experiment.
