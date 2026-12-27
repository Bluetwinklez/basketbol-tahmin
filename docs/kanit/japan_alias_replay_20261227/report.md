# Japan benchmark identity replay — coverage only

Source club directory: [B.LEAGUE official English list](https://www.bleague.jp/en/club/). Historical identities: [Nishinomiya relocation to Kobe, 2023](https://www.storks.jp/news/detail/id=17675); [Tokyo Excellence renamed Yokohama Excellence, 2021](https://yokohama-ex.jp/news/detail/id=19856). Both teams and league must resolve uniquely; Yokohama Excellence is not Yokohama B-Corsairs. No fuzzy matching.

Pinned main 162ac1d612d3d52997ca025fe96014ab8ad0cef2: exact 25 scored JP_B1/B2 games, same archived snapshots materialized for both arms, existing card hash and registered report hash pinned. Temporary alias lookup only; no change to production matching, forecasts or registered comparison. Results:

| League | Priced before | Priced after | Incomplete after | Unresolved after |
|---|---:|---:|---:|---:|
| JP_B1 (13) | 0 | 1 | 2 | 10 |
| JP_B2 (12) | 1 | 5 | 0 | 7 |
| Total (25) | 1 | 6 | 2 | 17 |

Five recovered frozen fixtures, all distinct provider event IDs, exact ordered identities, zero start difference and capture strictly before both starts:

| Event | Bulletin event | Original names | Start UTC | Captured UTC |
|---|---|---|---|---|
| JP_B1_506698 | 3407412 | Utsunomiya Brex / Nishinomiya | 2026-12-25T10:05:00+00:00 | 2026-12-25T00:15:37.910929+00:00 |
| JP_B2_507509 | 3407396 | Tachikawa Dice / Veltex Shizuoka | 2026-12-26T06:05:00+00:00 | 2026-12-26T02:59:46.867345+00:00 |
| JP_B2_507515 | 3407399 | Tokushima Gambarous / Tryhoop Okayama | 2026-12-26T06:05:00+00:00 | 2026-12-26T02:59:46.867345+00:00 |
| JP_B2_507519 | 3407392 | Rizing Fukuoka BB / Kagoshima Rebnise | 2026-12-25T10:05:00+00:00 | 2026-12-25T00:15:37.910929+00:00 |
| JP_B2_507520 | 3407398 | Rizing Fukuoka BB / Kagoshima Rebnise | 2026-12-26T05:05:00+00:00 | 2026-12-26T02:59:46.867345+00:00 |

Six matched games, same subset: model 4/6, Brier 0.220994, log loss 0.628312; external benchmark 4/6, Brier 0.240259, log loss 0.671880. Tiny coverage-selected comparison; does not establish higher overall accuracy. Registered 55-game preview would change priced count 22→27, original 22 all unchanged; no actual registered count changed. Never interpret as live model improvement. Other names remain unresolved; incomplete prices not imputed.

Audit command on pinned checkout: `python scripts/replay_japan_aliases.py . /tmp/japan-audit.json`. Guard refuses outputs under data or live scorecard/target picks. Local repeat exactly matches SHA256 7f023ec447591be420900ac58d2ddc67b0130e35cfb06d7db4297ea075dcd6d6. Existing market tests and alias regression suite plus encoding: 20 passed. Ruff passed.
