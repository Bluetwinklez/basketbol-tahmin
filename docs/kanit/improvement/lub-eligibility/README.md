# Uruguay LUB archive eligibility audit — December 8, 2026

This diagnostic uses the existing captures only. It neither consults market prices nor creates forecasts, final records, or an import source. Iddaa and Enelaro have different ID namespaces.

Run from the repository root:

```sh
python -m scripts.audit_basketball_bulletin --league "Uruguay Basketbol Ligi" --as-of 2026-12-08T19:47:00Z
```

At base `5893e22de621a19d86067daaae92e0da1dd7bb10`, 41 of 51 archived capture files contained the exact LUB label. **101 pregame observations covered 46 Iddaa identities, all competition 28546.** 45 were stable and unmapped; the remaining one was also unmapped but requires identity review. `stable` means only that observed start times, ordered team labels and mappings did not disagree within this bounded archive; it does not mean official or complete. **No trained LUB mapping and no forecast accuracy can be inferred.** A label match is not an authorization to add a model.

## Point checks

| Case | Source identity | Match identity and timing |
| --- | --- | --- |
| October regular-season final | Iddaa 3304645; [Enelaro 1659](https://enelaro.com.uy/partido.php?id=1659) | Hebraica Macabi 80–77 Urunday, Larre Borges; October 24 21:30 Uruguay = October 25 00:30 UTC. Four archived pregame observations, no project forecast. [Local schedule](https://basquettotal.com/2026/10/24/para-cambiar-la-pisada-2/). |
| September negative control | [Enelaro 1840](https://enelaro.com.uy/partido/urunday-universitario-vs-hebraica-macabi-29-09-2026-1840) | September 29 friendly at Malvín, Urunday designated home, 71–83. Not a LUB regular-season result or the December rematch. |
| December scheduled rematch | [Enelaro 1723](https://enelaro.com.uy/partido.php?id=1723) | Urunday home versus Hebraica, at Urunday; December 17 19:15 Uruguay = 22:15 UTC = December 18 01:15 İstanbul. [Montevideo Portal](https://www.montevideo.com.uy/Deportes/Basquet-ganaron-Penarol-que-sigue-invicto-y-Hebraica-Tabla-y-como-sigue-la-LUB-uc984577) agrees. Official federation ID and future source stability unverified; no prediction. |
| Detected schedule revision | Iddaa 3304711; [Enelaro 1664](https://enelaro.com.uy/partido.php?id=1664) | Nacional–Goes was listed first for October 26 23:00 UTC, then for October 27 00:30 UTC, same ordered teams and provider ID. The [local October 26 schedule](https://www.montevideo.com.uy/Deportes/Agenda-deportiva-del-lunes-26-de-octubre-desde-el-clasico-turco-hasta-Nacional-Goes-uc979896) agrees with the later posting. Treat it as one identity for review, never two matches or an automatic rewrite. |

## Source decision

- [FUBB's official fan app](https://apps.apple.com/uy/app/fubb/id1612844878) and [provider overview](https://www.gesdeportiva.es/es/noticia-7580/ya-esta-disponible-la-nueva-app-fubb-donde-tendremos-el-basket-de-todo-uruguay) establish the official viewing route, not a verified public season-level machine feed for these event IDs.
- The [Mi Basket provider schema](https://developers.mibasket.app/openapi.json) documents authenticated APIs, not anonymous feeds. Historical match statistics and live feeds use separate keys; its live endpoint is not a future-schedule endpoint. No key acquired or user account connected. Its [consumer terms](https://mibasket.app/terminos/) describe personal, noncommercial use; they are not a grant for public bulk redistribution.
- [Enelaro's policy](https://enelaro.com.uy/legal.php) permits reasonable cited references and does not grant mass reproduction. These limited cited observations are not an ingestion integration.
- Before training: verify authorized fixture and final feeds, exact season/phase, stable official event IDs, correction and timestamp semantics, archived availability before tip, and multi-season completeness. Until then scoreboard references stay separate from forecast artifacts. No retrospective confidence values are fabricated.
