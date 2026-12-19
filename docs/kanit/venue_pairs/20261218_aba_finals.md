# ABA League venue-pair check, December 18

The complete two-game ABA slice that was frozen in [#204](https://github.com/Bluetwinklez/basketbol-tahmin/pull/204).
The exact manifest head was publicly checked on December 17 at 04:55:28 UTC,
before either official December 18 local match day. The listed scheduled
times are not asserted as actual tip or finish times.

| Match | Official final | Same pick in both arms |
|---|---:|---|
| [Borac–Cibona](https://www.aba-liga.com/match/114/26/1/Overview) | 72–88 | Borac (miss) |
| [Bosna–Spartak](https://www.aba-liga.com/match/119/26/1/Overview) | 76–83 | Bosna (miss) |

Match URLs, official team IDs, quarter sums and the final play-by-play agree.
On these two ABA games: 0/2 in both arms, Brier 0.346364 → 0.347259 and
log loss 0.888270 → 0.890121. The candidate's small change worsened both.
Across the **12 of 114** fixed pairs reviewed so far (#213 NBA, #216 KBL,
#218 EuroLeague, and these two), both arms are 5/12. The weighted Brier
is 0.251650 → 0.247414; log loss is 0.688847 → 0.679892. These 12 are an
interim, mixed-league sample, not an accuracy improvement or rollout decision.
No fixture was added to the live card.

Replay: `python scripts/replay_aba_venue_pairs.py <pinned-manifest.json> <capture-dir>`.
Supply official game pages saved as `114.html` and `119.html`. The raw
source digests are in the report; no raw pages are published here.
Report SHA-256: `5e1c642b0551ea45b11b3364a39bc8554065328e7dec5083b90fa1d2c98c6ca2`.
