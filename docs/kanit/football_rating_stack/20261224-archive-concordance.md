# 24 December: archive concordance before kickoff

Pinned public main: `876b8c8ed80e6a44d3e318a1cba0a5bf1247a4e7`. The registered
shadow report at 07:23 UTC has 47 pairs, 47 pending, and no primary read.
This independent audit ran at 07:52 UTC against that immutable checkout.

The base publisher saves a digest of its normalized full archive. The stack
publisher saves a different digest of its raw archive files. Do not compare the
two digest strings directly. Recompute both from one checkout, verify every
frozen record and registered coefficient, and reproduce candidate features
and probabilities from that archive. A base hash that does not match is
unverified, not proof of leakage or a bad forecast.

| Archive concordance | Pairs |
|---|---:|
| Exact normalized base + raw stack match | 5 (EN1) |
| Base archive unverified | 42 (EN1 13, EN2 24, PT1 5) |
| Candidate features and probabilities reproduced | 47 |
| Result comparisons performed | 0 |

All five matching records were frozen today at 07:16 UTC, before the stack
pair capture at 07:23 UTC. The normalised archive SHA-256 is
`e327cbf441f263eb984b1ccdae37dee30089d0220cbfb1e51b6d401eefd6c9c8`.
Candidate archive SHA-256 is
`ee581c2d0868ca133d495c09e2cbdada46bb3a8800245763794d3d5149bbb627`.

This certifies archive concordance, not publication time of each input,
absence of all leakage, or equal non-archive information. The 42 older
records need their original archive snapshots. The existing prospective
500-pair denominator remains unchanged, and no new model, outcome or
accuracy is inferred. The five matched cases must not be used as a selective
model-success metric. At future refreshes, save a separate pregame receipt
immediately after publishing new base and stack records, before another
archive refresh; preserve mismatches as coverage evidence.

```sh
python -m scripts.audit_football_stack_equal_inputs --repo . --output /tmp/unique-receipt.json
```

[Exact receipt](20261224-archive-concordance.json) (record checksum
`1b034d825b835bab4b8012f44f5facb984f9f4c7d36cb2ffeee8c674d4a1bfd7`).
No canonical data, forecast or workflow changed.
