# Ligue 1 coverage report

This offline CLI inspects a published repository checkout. It reads the FR1 archive, the optional licensed FR1 overlay, fixture confirmations and reviews, and the active Ligue 1 shadow report and its frozen pairs. It does not start the canonical workflow, produce forecasts, or change a source ledger.

```powershell
python -m scripts.report_ligue1_coverage --as-of 2026-11-29T10:25:00Z --output ../ligue1-coverage.json
```

Use `--root PATH` to read a different checkout. The default cutoff is the current UTC instant. Omit `--output` to print JSON. An output path must be new. Use the checkout published at the desired time for a historical audit. `--as-of` ignores newer snapshots and records and cannot reconstruct a superseded snapshot.

## Window and status

- The half-open UTC kickoff window is the calendar day after the cutoff date. Inventory covers the cutoff UTC date and the next seven days. It uses visible archive dates and independent kickoff observations, plus any visible saved pairs from the identified experiment. It is an inventory of observed inputs. An unknown kickoff stays null even if the archive lists a fixture date.
- `run_state=published` means this snapshot contains a report for the requested freeze date. `not_published` means the latest visible report is for an earlier freeze date. `unknown` means no report was visible. These are local Git-snapshot states, separate from GitHub job outcomes.
- `source_state=healthy` means a visible confirmation snapshot within 24 hours has no Ligue 1 or global source errors. `partial` identifies relevant errors, `stale` identifies an older snapshot, and `unknown` identifies no visible snapshot. A healthy read alone cannot establish fixture completeness.
- One row has one status. Conflicting identity or a bad frozen record is handled first, then fixture review. `pair_settled` requires a post-kickoff report and exactly one result row per model for the matching fixture and hash. `pair_pending_final` also requires the published cohort counts to reconcile with the available validated files and settlement rows. Otherwise, a valid pair with inconclusive final state is `pair_verified`. A proven kickoff outside the next UTC day is `outside_window`. Other outcomes are dated source error, missing or stale confirmation, fixture not scheduled, a documented history block, or `unknown` with a reason. Global source errors stay at report level.
- Verified archive aliases merge into the archive event key. If a provider ID maps to unresolved different archive fixtures, each conflicting archive claim stays visible and the ambiguous provider ID and kickoff are withheld. A moved kickoff conflicting with a saved pair is an identity conflict for reporting purposes.
- `kickoff_audit.by_league` counts prior football finals missing a verified kickoff and checks whether published independent final evidence matches the saved date, teams, score and pregame timing. This is an evidence inventory. All source records and published scorecards are left intact.

## UI contract

Use the [JSON Schema](ligue1-coverage.schema.json) and [synthetic UI fixture](../tests/fixtures/ligue1-coverage-v1.json) to develop the consumer. Its team names and checksums are test data. A real report has `spec: "ligue1-coverage-v1"`, a UTC `as_of_utc`, the half-open window, optional source/run times and experiment ID, source/run states, status/window totals, and `fixtures`. Each row has `fixture_key`, `league`, `event_id`, `provider_event_id`, `home`, `away`, `kickoff_utc`, `window_membership`, `status`, `reason_code`, `reason_detail`, `forecast_sha256`, and `source_url`. Counts sum to the number of rows. Use `counts_by_window.inside` (default 0) for known next-day kickoffs, and show `unknown` separately.

Use `status` for the primary badge and `reason_code` for machine-readable detail. Display `reason_detail` as plain text. The optional `published_skip_reasons` array preserves original runner messages from the requested freeze date, including those superseded by fixture review, a changed window or stale source evidence in the primary status. Older v1 reports can omit this array. Render an unrecognized status with a generic label.

| Published skip evidence | Primary status when applicable | Reason code |
| --- | --- | --- |
| Only recognized team-history issues, including fewer than ten matches and missing venue history | `history_blocked` | `published_history_block` |
| Confirmation expired before freeze | `confirmation_stale` | `published_confirmation_expired` |
| Previously frozen fixture changed | `identity_conflict` | `published_fixture_changed` |
| Combined requester or source message without evidence of a single cause | `unknown` | `published_skip` |

At the published 29 November snapshot, Toulouse–PSG (provider `401876378`) is outside that day's next-day window. Its independent kickoff falls inside the 3 December UTC freeze date's window. A preview of 3 December from the November snapshot will show stale confirmation and an older publication. It still needs fresh live evidence.
