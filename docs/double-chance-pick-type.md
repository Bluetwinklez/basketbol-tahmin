# Double chance pick type: registered study

Does a double chance pick type ("12", "1X" or "X2") hit below the floor the pick list promises? This study changes no list, rule, threshold, model or probability.

## Not a blind test

- **The pooled numbers were already seen on 25 December 2026,** before this document was written: "12" picks at 75% to 80% hit 74.2% (95% interval 73.1 to 75.2, 7,251 picks) in earlier seasons and 71.9% (68.6 to 75.0, 737) in 2025-26. "1X" and "X2" together hit 79.0% and 80.9%.
- The 77% and 75% lines below were therefore written by someone who knew those numbers. Whatever this study finds, it is not independent confirmation. Only picks made after a new registration would be clean evidence.
- The separate numbers for "1X" and "X2", and the 80% to 100% bands of each type, had been seen only in part (by pick type at 80% and more, not by band).

## Protocol

Fixed and committed before the script ran. It is not revised afterwards.

**Data.** The walk-forward pick cache written by `scripts/evaluate_target_picks.py` on 22 December 2026 (not in the repository). The result records the SHA-256 of every file read.

**Listed picks.** The first registration's rules in [policy.json](kanit/target_picks/policy.json): each pick needs the rule's threshold and at least 75%, at most one pick per game, chosen by the highest lower bound of the rule's confirmation record, as the list does. Later registration groups are not included.

**Seasons.** "2025-26" is each league's confirmation season (2025 for BR1). "Earlier" is every completed season before it. Later seasons are left out.

**Check.** The class totals of all listed picks must equal the list's own record in `policy.json` (2,900 picks in 2025-26, 25,577 earlier, with the same hits). The script stops if they differ.

**Classes.** Double chance pick type ("12", "1X", "X2") by the three registered probability bands: 75% to under 80%, 80% to under 90%, 90% to 100%.

**Criterion.** A class is **below the floor** only if both hold:

1. the upper bound of its 95% Wilson interval over the earlier seasons is under 77%, and
2. its hit rate in 2025-26 is under 75%.

A class with no pick in either period is not below the floor.

**Also reported, descriptive only.** The main list's hit rate and picks per week without the failing classes. This is retrospective and selected on the same data, so it is expected to look better than a future season would. Picks are simply removed; no other market of the same game takes their place.

**Live ledger.** Only reported. It decides nothing.

**What a result means.** Nothing changes by itself. The owner may use it for a new registration, at the earliest at the main list's first look at 200 settled picks.

## Results

Run on 25 December 2026, after the protocol commit. Code: `scripts/evaluate_double_chance_pick_type.py`. Numbers and file hashes: [result.json](kanit/pick_type/result.json). The class totals equal the list's record: 2,347 of 2,900 in 2025-26 and 20,807 of 25,577 earlier. Intervals are 95% Wilson.

| Class | Earlier seasons | 2025-26 | Below the floor |
|---|---|---|---|
| 12, 75-80% | 74.2% [73.1, 75.2] (7,251) | 71.9% [68.6, 75.0] (737) | **yes** |
| 12, 80-90% | 79.0% [73.0, 84.0] (210) | 77.8% [59.2, 89.4] (27) | no |
| 1X, 75-80% | 78.7% [77.3, 80.0] (3,390) | 80.8% [75.8, 84.9] (286) | no |
| 1X, 80-90% | 86.5% [85.5, 87.5] (4,871) | 88.1% [84.6, 90.9] (411) | no |
| 1X, 90-100% | 96.3% [94.9, 97.4] (870) | 96.8% [89.1, 99.1] (63) | no |
| X2, 75-80% | 80.2% [77.5, 82.7] (886) | 81.4% [71.9, 88.2] (86) | no |
| X2, 80-90% | 87.3% [85.2, 89.2] (1,042) | 94.0% [87.5, 97.2] (100) | no |
| X2, 90-100% | 90.6% [79.7, 95.9] (53) | 85.7% [48.7, 97.4] (7) | no |

There is no "12" pick at 90% or more.

**Without the failing class** (retrospective, selected on the same data):

| Main list | Earlier seasons | 2025-26 |
|---|---|---|
| As published | 81.4% [80.9, 81.8] (25,577), 36.9 a week | 80.9% [79.5, 82.3] (2,900), 50.0 a week |
| Without "12" under 80% | 84.2% [83.7, 84.7] (18,326), 26.4 a week | 84.0% [82.4, 85.5] (2,163), 37.3 a week |

- A week here is a calendar week with at least one listed pick (694 earlier, 58 in 2025-26). Counting every week with any game gives fewer picks a week.
- 5 of the removed games had another market that also met a rule. A real rule change would have to say whether that pick takes their place.

**Live ledger, reported only.** At the run of 25 December 14:20 UTC the main list had no settled pick since registration. Of its 59 upcoming picks, 15 were "12" picks at 75% to 80%. Its retrospective record (339 of 413) is not split by pick type here.

**Verdict.** "12" picks at 75% to 80% are below the floor by the fixed criterion. As stated above, this was expected from numbers already seen and is not independent evidence. Nothing changes.

## Limits

- The cache is not in the repository, so the result can be repeated only with files that have the recorded hashes, or by collecting it again.
- The walk-forward picks had no data gate and were made with results to the day before each game.
- Games are treated as independent, and leagues are pooled.
