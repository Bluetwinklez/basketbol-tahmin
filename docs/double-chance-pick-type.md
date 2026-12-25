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
