# EuroLeague: replay with only results captured by the information cutoff

Runtime official results store a match timestamp and the time the repository
first captured them. Previously the EuroLeague prediction and challenger
paths could include a prior-day game from the runtime overlay even if its
recorded capture was after the replay's information cutoff.

On a read-only replay of **Beşiktaş–Panathinaikos (E2026_146)**, December 4 at
17:00 UTC, the requested information cutoff was 14:00 UTC. The unfiltered
overlay leaked seven December 3 result rows, all first captured at
15:12:56.130809 UTC on December 4 (IDs 141–145, 148 and 149, prefix E2026).
The patched replay omitted those seven. The same selected score model's
home probability moved from 0.330159 to 0.329882 and its total from
167.6162 to 168.1091. This is a replay diagnostic, **not a saved pregame
prediction or evidence of increased accuracy**.

Both EuroLeague shadow arms now use the same input clock. The public
prediction path defaults to the earlier of target time and real time, and
the paired runner can provide its earlier fixed cycle clock. The guard holds
out that UTC day's match outcomes and declines runtime rows without a usable
timezone-aware capture or with a capture at/before the listed tip. Past
pre-cutoff captures still enter normally. Offline archive-only analyses
that explicitly load all data retain that behavior. The frozen archive does
not contain first-publication times for all historical rows; this change does
not claim to reconstruct them. No archive, weights, or existing records changed.

Replay data: repository base b7fb265; official runtime overlay SHA-256
9c953470421af946637397894180b15fdae73b85bf05b1ba508ba28866b0bb8e.
