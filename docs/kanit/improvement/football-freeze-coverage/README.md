# Football date-only freeze audit

The published scorecard at `0229af1` correctly excludes 128 final rows whose frozen payload did not contain a verified kickoff. Keep that rule and the published **181/356 (50.84%)** unchanged. This is an offline measurement of old coverage, not a new model or proof of improvement.

| Cohort at the same 2026-12-10 23:26:38 UTC cutoff | Correct / matches | Accuracy | 1X2 Brier | Log loss |
|---|---:|---:|---:|---:|
| Published scorecard, unchanged | 181/356 | 50.84% | 0.613546 | 1.024936 |
| Exclusions with observed pregame publication | 40/60 | 66.67% | 0.541716 | 0.920544 |
| Exclusions without observed pregame publication | 39/68 | 57.35% | 0.599031 | 1.005686 |
| Sensitivity: published plus the 60 | 221/416 | 53.13% | 0.603186 | 1.009879 |
| Diagnostic only: published plus all 128 | 260/484 | 53.72% | 0.602602 | 1.009290 |

The 60 are an entire timing-defined subset, not hand-picked wins. All eight actual draws in that subset were missed; none of the forecasts picked a draw. Per-league accuracy with pregame evidence: DE1 2/7, EN1 3/7, EN2 7/8, ES1 2/3, FR1 5/5, IT1 10/15, NL1 4/7, PT1 5/5, TR1 2/3. Full per-league Brier and log loss are in [the JSON](summary.json). The scorecard's other pending, review-held and disputed rows are outside this audit. This is not a claim of official federation verification for every match: use the saved compatible ESPN observations at the cutoff, with official spot check below.

## Evidence and limits

- [Run 40590255241](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/40590255241) attests exact published commit `d60b132` at 2026-10-27 21:51:48 UTC. Twelve of its 80 relevant blobs precede kickoff under that receipt. [Run 40590257726](https://github.com/Bluetwinklez/basketbol-tahmin/actions/runs/40590257726) attests `70c1050` at 21:51:49 UTC; all 48 relevant blobs precede kickoff. Times are the public GitHub Actions API run creation times, not local commit author dates or assumed first pushes. The other 68 still have internal pregame timestamps and unchanged blobs, but these receipts do not establish public pregame presence; they also do not prove late creation.
- For each candidate, verify the normalized pinned file SHA-256 and the canonical frozen-payload checksum, match the report's saved record and ordered team identity, compare exact bytes with the receipt commit, exclude review/duplicate providers, and require same UTC match date and ordered record/start/result/cutoff times. Same-day provider timing disputes are screened by the repository settlement reducer. Distinct providers or final disagreements fail closed. No archived odds, fixtures or forecasts were overwritten.
- **Incorrect prediction retained:** the frozen Kasımpaşa–Beşiktaş record picked away. The later [club match centre](https://www.bjk.com.tr/tr/mac_merkezi/canli/25491) confirms a 2–2 draw on November 1; the exact blob has pregame GitHub evidence. The available GitHub receipt is after kickoff for [Konyaspor–Gençlerbirliği](https://datencenter.dfb.de/en/data-center/superlig/2026-2027/9-matchday/2425760), so that match is not in the stronger 60.
- Prior [#104](https://github.com/Bluetwinklez/basketbol-tahmin/pull/104) audited matching independent fixture coverage. This adds the publication-time split, independent frozen-file and full baseline checks, and a score sensitivity. The two reports need not be merged together.

## Replay

Use a Git checkout with the audit branch, a clean worktree at the pinned evidence commit, and both receipt commits available locally. A shallow checkout may need to fetch these objects first. No refresh, model fit, scheduled workflow or repo write is performed by the audit script.

```sh
git fetch origin d60b13299db51aff1170eaa637e545e52b0e6119
git fetch origin 70c105088477db9dca6d50720ffe9792a9c84137
git worktree add --detach /tmp/football-freeze-pin 0229af1185609dd0923d856a14f55e7c7a935a4e
D=docs/kanit/improvement/football-freeze-coverage
PYTHONPATH=src:. python scripts/audit_football_freeze_coverage.py /tmp/football-freeze-pin "$D/receipts.json" --summary > /tmp/football-freeze-summary.json
cmp /tmp/football-freeze-summary.json "$D/summary.json"
```

Omit `--summary` for every row's provider and fixture ID, kickoff and observed publication times, cohort, realized class and predicted class. Run the existing pin verifier and scorecard generator on the clean evidence checkout to reproduce the preserved historical baseline independently.
