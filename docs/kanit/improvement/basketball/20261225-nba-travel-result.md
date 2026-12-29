# NBA venue-to-venue timezone proxy: no demonstrated gain

[Predeclared protocol](20261225-nba-travel-protocol.md), registered at
`9115eae38fc72850879c242865a22ed3d679dfb8` before computation.
[Full result](20261225-nba-travel-result.json). Two independent local runs
produced identical bytes, SHA-256
9bc3457e31795493d8630220d3f6ca6000c6a9f0ead8129636c00229ddd170e8.

Exact game IDs joined 16,756/16,798 archive games from 2013–14 onward
to context dates; all joined UTC dates agree, 16,714 exact tip times.
Held-out 3,962 NBA games, 3,885 with both prior venue legs known and 77
with exact baseline fallback. City transitions are schedule proxies, not
verified team travel, distances or physiological state. Target venue
metadata is historical; not an assertion of actual pregame capture.

| Season | Matches | Base correct | Travel correct | Binary Brier base → travel | Log loss base → travel |
|---|---:|---:|---:|---:|---:|
| 2023–24 |1319|873|871|.211361 → .211338|.610126 → .610022|
| 2024–25 |1321|885|883|.210043 → .210094|.606979 → .607100|
| 2025–26 |1322|902|903|.207018 → .207006|.602034 → .601962|
| Total |3962|2660|2657|.209472 → .209478|.606377 → .606359|

Accuracy 67.14% → 67.06%, −0.076 percentage points (95% day blocks
−0.253 to +0.102). Log loss −.000018 (−.000240 to +.000191); two-class
Brier sum delta +.0000105 (−.0001875 to +.0001986). Thirteen top picks changed.
No consistent gain; **not promoted**. No frozen/live/production changes.
Native football 259/507 (51.08%), basketball 544/818 (66.50%);
scorecard Markdown byte-identical, JSON equal within 1e-14.

## Current Christmas coverage, separate from historical model

The official NBA 05:45 ET injury report published Dec 25 10:45 UTC was
captured at 10:45:39 UTC, SHA-256
3bafea60d542096d5b613eb970f56d372a5a2c4de9a4bdb7e4f53bece59a5f47
([source](https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-25_05_45AM.pdf)).
Both teams listed for all five fixtures, 37 player statuses and 27 Out
entries unchanged relative to the 23:45 ET report. This does not confirm
unlisted players' availability. The separate five paired Christmas rotation
forecasts in #311 remain frozen and unscored.

A real-clock isolated run of the registered day-before study reported 0
records/0 settled of 650, 15 started without a record, and all five
Christmas fixtures refused because the stored schedule was captured
Dec 24 07:21 UTC (over 24 hours ago). Fresh ESPN scoreboard captured
10:49:50 UTC confirms all five ordered full team names, event IDs and tipoffs,
all scheduled; SHA f3e48fd8be9ae145ca78b0e79ad817dc9c4979c0d828c8ae08e32ae2698deb3d.
The daily check is also stale; independent first-forecast checks found all
five December 19 first forecasts failed their original data gate. A fresh
fixture alone would not make these eligible. Do not retrospectively replace
first forecasts, or change study rules. Production unchanged.

[Current source and refusal receipts](20261225-nba-christmas-coverage.json).
