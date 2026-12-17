# Amed–Göztepe: checked pregame venue context

Research only, no prediction change. Pinned main `bf6ad88cff14d54aa83dfcdacc01387f2aac5f99`. [TFF match 317922](https://www.tff.org/Default.aspx?pageID=29&macId=317922) is Amed home vs Göztepe at Diyarbakır Stadyumu on 18 December at 20:00 Türkiye / 17:00 UTC, match code 1139. It matches the pending ledger entry `TR1_ac98f0971c2fafc0ba228e81`.

The [PFDK decision](https://www.tff.org/default.aspx?ftxtID=52158&pageID=246), item 3, applies to electronic tickets of spectators from 22 named sections at Amed's December 5 Alanyaspor home match. The sanction is entry restriction for those spectators at the next home fixture, not proof of closed sections, a closed stadium, a neutral venue, or lower measured attendance. The [match-specific ticket listing](https://ssrprod.passo.com.tr/tr/etkinlik/amed-sportif-faaliyetler-goztepe-trendyol-super-lig-mac-bileti-passo/14560319) corroborates the scope and attachment to this match (publisher listing indexed; raw fetch returned HTTP 403). The December 11 league game at Çorum was away; the next cup round starts December 22.

Locally saved TFF sources were available by 2026-12-17 01:44:21 UTC. That is before kickoff, **but after the original immutable forecast** (December 13 19:42:50.384830 UTC). The ruling's date alone is not proof of a ledger-time capture. No assumption about absence of restrictions for other fixtures, no estimated attendance delta, no coefficient or scorecard change. For future model research, record exact ruling type, availability and enforcement scope pre-freeze on every eligible fixture; do not use one case to infer a home-advantage change. Keep this distinct from the lineup capture in #188.

```sh
PYTHONPATH=src:. python scripts/audit_tff_ticket_context.py /path/to/saved-pair
```

Inputs: TFF `pfdk.html` and `fixture.html`, their UTC capture timestamps in corresponding `.time` files, pinned `ledger.json`. Receipt SHA-256 `39eddf262ff4ccab5f4602cdf65f43fbd1cf91d879ae9217d1c6bf348af9a233`. Real pair passed; five corrupt inputs were rejected (block code, match code, at-tip capture, ledger kickoff, already scored). No source bytes or production data written to the repository.
