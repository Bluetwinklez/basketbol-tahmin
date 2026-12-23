# Pending football final coverage (2026-12-23)

Reproduction: `PYTHONPATH=src python scripts/football_pending_preview.py`.
The script prints JSON only. It does not refresh data, train, modify forecasts,
write the production scorecard, or alter any result.

Pinned base: `e905ae7c05b37d4442014987c6509aad7c828f15`.
The saved daily report still marked eight results pending despite accepted ESPN
regulation finals already present by its 00:35:44 UTC cutoff. The preview adds
only an exactly matched immutable earliest forecast: unique provider and
archive IDs, identical ordered team and provider team IDs, verified kickoff,
pregame independent fixture observation, and final observed after kickoff
and by the daily cutoff. Ambiguous or disputed evidence, held fixtures,
duplicate provider aliases, invalid scores, and disagreements are not accepted.
Existing scored games are untouched. Publisher observations are not federation
certification; the preview is not authorization to settle or train from them.

| Cohort | Published | Additional | Hypothetical total |
|---|---:|---:|---:|
| Football 1X2 | 259/507 (51.08%) | 5/8 | 264/515 (51.26%) |
| TR1 | 18/30 | 3/6 | 21/36 |
| PT1 | 20/38 | 2/2 | 22/40 |

Overall Brier 0.605876 → 0.605603; log loss 1.012716 → 1.012276.
TR1 deteriorates with broader coverage: Brier 0.533574 → 0.562372;
log loss 0.909975 → 0.949893. No probability or picks changed. This is
coverage only, not a model accuracy improvement; the published score stays
259/507, not 264/515. The published basketball score is 520/774 (67.18%).

[Saved reproducible output](20261223.json) includes all leagues, exact frozen
forecast checksums, provider IDs, scores and capture times. JSON SHA-256:
`b31da034b28f0bf99e5e5898f2954e922280244ec5abd3d8d0dd50f89b4fb88d`.
