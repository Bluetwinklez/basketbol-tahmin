# Eredivisie matchweek 17: pregame coverage audit

Research and review only. Exact report from `c2a5143741bb8806dc7b2f82457fe7c5ff8c1078`, ledger checked 2026-12-16 17:35:02 UTC. The [KNVB appointment sheet](https://www.knvb.nl/downloads/sites/bestand/knvb/30432/aanstellingen-18-20-december-2026) specifies kickoff times for all nine ordered fixtures. All nine pairings agree with the [season programme](https://www.knvb.nl/downloads/bestand/30062/definitiefcompetitieprogrammavriendenloterijeredivisie); that document only gives a date window for this round. Convert local times with Europe/Amsterdam. All seven existing picks were frozen before kickoff and agree exactly on the clock; two were not made.

- **Excelsior–AZ**, 19 December 15:30 UTC, KNVB 52, `NL1_25e40d3cf3ce3da835fd58c6`, also confirmed by [AZ](https://az.nl/wedstrijden/wedstrijden/vriendenloterij-eredivisie/excelsior-az-19-12-2026).
- **NEC–ADO**, 20 December 11:15 UTC, KNVB 134, `NL1_6d1ba2e198fc8c204ab636f8`, also confirmed by [NEC](https://www.nec-nijmegen.nl/wedstrijden.htm?season=2026-2027).

Both are blocked by exactly the same archived, scoreless ADO–Excelsior fixture on 6 December (`NL1_d0540f2fba29557b5fbb59ca`). The raw community archive has other blank results, so reproduce against the regular merged archival loader and history health gate, not raw row counts. [KNVB](https://www.knvb.nl/nieuws/organisatie/berichten/72637/ado-den-haag-excelsior-afgelast) and the [league](https://eredivisie.nl/nieuws/ado-den-haag-excelsior-afgelast-vanwege-ziektegevallen/) confirm postponement. No verified new kickoff was found. Existing timed fixture deferral requires a sourced exact reschedule; deliberately do not bypass that rule, zero-fill results, publish a late pick, or treat 7/9 coverage as accuracy.

```sh
PYTHONPATH=src:. python scripts/audit_nl1_round17.py data/football data/football_ledger/latest.json
```

Use the pinned checkout for this one-round audit. It refused a scored postponed row, an additional unresolved fixture, a frozen-clock mismatch and a report dated at kickoff. Output SHA-256 (newline included): `89eb24a4746be0068dea05ee62f2669f014ec9e0122f2762523542d0011c07b8`. Appointment PDF SHA-256: `ed9ffe5ec93d0a4ebbcb6bdec9b5ec137ba1db37a279f10e3078b3d740ebf5c2`. No modification to forecasts, source archive, or live scorecard.
