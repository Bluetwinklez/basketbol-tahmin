# Round 11 evening settlement check

The [beIN round board](https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=11&st=0) (19:44:35 UTC),
[standings](https://beinsports.com.tr/lig/basketbol-super-ligi/puan-durumu) (19:44:40 UTC),
and [fixture page](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur) (19:44:44 UTC)
on December 12 agreed on three newly resolved games:

| Provider ID | Final | Reference | Candidate |
| --- | --- | --- | --- |
| 1518202 | Bahçeşehir Koleji 98–93 TOFAŞ | Correct | Correct |
| 1518198 | Karşıyaka 66–79 Körfez Basket | Incorrect | Incorrect |
| 1518201 | Galatasaray 63–84 Anadolu Efes | Correct | Incorrect |

Both fixture representations agreed on all eight IDs, team order, timestamps, statuses and scores. Each final had matching team IDs, local date and score across the four standings copies. These are separate endpoints from the same publisher; their agreement is not an independent federation confirmation. The audit does not infer when the final whistle occurred.

Across the five resolved games in the fixed eight-game cohort, reference → candidate accuracy was **4/5 → 3/5**, one-probability Brier **0.166940 → 0.191306**, and log loss **0.513360 → 0.544577**. The JSON uses the two-class Brier sum. The candidate's earlier two-game probability advantage did not persist as more games settled. Three games remain pending, and the candidate is not recommended for promotion. Both prior final artifacts and all forecasts, the protocol and the frozen source snapshot were unchanged. Only three final artifacts and a new report were appended. No production score or weights were changed.
