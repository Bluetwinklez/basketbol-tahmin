# Preserve ESPN decimal live clocks without enabling predictions

The ESPN observation parser previously required integer `mm:ss` and aborted the capture for a fractional clock. ESPN's Clippers–Pacers [summary](https://www.espn.com/nba/game/_/gameId/401910158) contains real play-clock strings including `23.2`. Feeding that clock into an otherwise valid local in-play scoreboard fixture reproduced `Invalid live clock` on the pinned main and then produced a 23.2-second observation with the patch. This is a replay of the format against the scoreboard schema, not a claim that the transient raw scoreboard from the December 20 archive failure was recovered or that its precise failure cause is proven.

Now supports `mm:ss`, `mm:ss.s`, and sub-minute fractional seconds; keeps fractional values and continues to reject seconds at or above 60, out-of-period clocks, invalid offsets and malformed states. Public broadcaster freshness remains unverified and the observations still are not used for model prediction. NBA CDN parsing, final-result admission, and both live prediction scorecards are unchanged.

## Related NBA research hold (no new pair scored)

[NBA game 0022600409](https://www.nba.com/game/ind-vs-lac-0022600409/play-by-play) and ESPN 401910158 agree: Clippers 124–132 Pacers. The previously captured official live `ngss` jump ball explicitly records 03:10:34.320 UTC, matching ESPN to the second. The current official final `hanaV3` action payload gives only a minute label at the end, while ESPN gives 05:38:42 UTC. An official exact terminal endpoint remains absent. The game stays outside the current strict venue comparison (30/114); no retrospective model or source eligibility changes. The independent NBA result check is not the simulated diagnostic scoreboard event above.

- Official earlier live HTML SHA-256: `516cef1f8a874271f62a4e4e7666cfe79d772606bed287a46f29dbe4b2583a7c`.
- Official final HTML SHA-256: `bab8b7432631be92b7d219054c6804af96eb40cda81811dd0a5a81e7e3a19722`.
- KBL S49G01N110 (Busan KCC–Changwon LG) was in Q2 at 10:51:34 UTC. No result asserted.
