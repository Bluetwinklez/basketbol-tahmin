# Original workflow replay, 24 December

This is a separate provenance check of the largest 15-pair group that lacked
current-archive concordance. The existing 500-pair registration remains intact.

- Original [workflow run 51159027660](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/51159027660)
  started December 22 20:14:36 UTC on `e55572109da27f474d31a6a6837e307b313d7a86`.
  Its [sports-data-commit artifact](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/51159027660/artifacts/17589333051)
  (ZIP SHA-256 `94db0ac082c351c5694921945f4deb8e3996796813c4e33932de8198829c0cab`)
  was recovered using the authorized GitHub connection.
- Verified and fetched the Git bundle against its exact parent. Commit
  `60c9df4ec2271484aef670157e8064e384be3920` has the exact same tree
  `7cc052fedf10ea962169323f5eed748e21b9e71d` as the [published commit](https://github.com/Bluetwinklez/basketbol-tahmin/commit/c41fb50674be051a48c792f4efe0bfea708479f9).
  The bundle parent is also the published commit parent.
- All 815 relevant Git blobs (688 football archive files, original Python
  source, 15 original frozen records) checked against the complete tree.
  Original code fingerprint exactly matches each frozen base forecast.
- The current published pairs come from main
  `876b8c8ed80e6a44d3e318a1cba0a5bf1247a4e7`.
  Original predictions were frozen at about 20:15 UTC on December 22,
  then paired December 24 at 07:23 UTC. This replay was performed before each kickoff.
  Repeated run reproduced all receipt fields except the audit clock and checksum.

| Evidence | Result |
|---|---:|
| Original base probability vector reproduced exactly | 15/15 |
| Candidate features changed on original published archive | 0/15 |
| Candidate probability vector changed | 0/15 |
| Target fixture outcomes evaluated | 0 |
| Full original normalized base hash reproduced | **No** |

The original historical loader yields 90,288 rows and digest
`04649d2d83251f3955a0c3561bc49931aacfe34ac6a9f9946ab084e449d379a7`,
stable across two different Python hash seeds. The frozen base digest is
`788a4b17346a3faf215c42a86060ebaf25edb5ee55c00a4e202615ffe6e2becf`.
The later corrected-date loader on the same physical files yields a
different digest again (`3cb7f078ae6af909cade596b9a867a268646f9dc344e03ff5e7c78cf5dde867f`,
90,222 rows). The old loader, code fingerprint and exact archive/prediction
blobs have been verified, so using the new loader is not a valid explanation
of the residual original checksum mismatch. The cause remains unresolved.

This is stronger evidence of the actual probability replay for these 15
pairs, not proof that the full runtime archive matched the stored hash.
Do not relabel them as exact-hash matches, remove any of the 42 previously
unverified pairs, or make an early accuracy decision. The previously found
December 19 EN2 discrepancy is a different cohort, not contradicted here.
Future runs should persist a raw archive manifest and normalized digest at
the exact base freeze, together with the loader environment, rather than
relying on a later full-archive reconstruction.

[Machine receipt](20261224-artifact-replay.json) checksum
`475b70d1e5dcc85c9c80bb1cc6de282b66b47f5cc4b9ff92c267399d5efc5880`.
No published forecast, model, scoring or registration changed.
