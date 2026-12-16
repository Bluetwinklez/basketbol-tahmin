# FUBB LUB: successive snapshots (research only)

The [FUBB calendar](https://www.fubb.org.uy/calendario) and its competition 48785 JSON endpoints reconcile on all 12 teams at the observing times below. The standings are an internal cross-check, not an independent publisher.

| Saved pair | UTC capture end | Finals | Scheduled |
|---|---|---:|---:|
| Previous | 2026-12-15 16:45:52.605255 | 62 | 9 |
| Current | 2026-12-16 10:51:53.837588 | 64 | 10 |

All 62 previous completed games retain the same ID, ordered teams, scheduled timestamp and score. Two previously scheduled games now have confirmed finals: [2919733](https://www.fubb.org.uy/partido/2919733), Unión Atlética 87–89 Larrañaga; [2919710](https://www.fubb.org.uy/partido/2919710), Peñarol 92–77 Urunday Universitario. The [reported results](https://www.elpais.com.uy/ovacion/basquetbol/liga-uruguaya-de-basquetbol-en-vivo-union-atletica-larranaga-y-penarol-urunday-le-dan-continuidad-a-la-fecha) agree. Three IDs are newly scheduled. The Urunday–Hebraica reverse fixture 2919718 is still scheduled, not a settled pick.

Current calendar SHA-256: `b5073442f39ebeb978191df0cba212f8b863868c46277b992dd7f3ec5dfb5b6c`  
Current standings SHA-256: `39f59b45bc4eb01a30f931b78626e701d59c4b552f5f50054d7efabeac7570f3`  
Sorted JSON output SHA-256 (with newline): `865664362adedb15ce7f7bb5006dbe0ea9f3e76bbb9957878858282595dbfe06`

```sh
python scripts/audit_fubb_lub_transition.py old_calendar.json new_calendar.json old_table.json new_table.json \
  --old-capture 2026-12-15T16:45:52.605255+00:00 --new-capture 2026-12-16T10:51:53.837588+00:00
```

Use the recorded timestamps for each saved pair. Both snapshots must pass the existing table/standings audit. Changing a historical final, changing fixture identity (including a reschedule), dropping an existing ID, or introducing a historical final that was not previously tracked requires human review. A new final must have a matching confirmed live summary at zero clock. This fail-closed tool does not operate on live mixed-status boards, publish raw inputs, modify an archive or score any forecast. Capture bounds are not result publication times; eligibility for historical training and production remains unverified.
