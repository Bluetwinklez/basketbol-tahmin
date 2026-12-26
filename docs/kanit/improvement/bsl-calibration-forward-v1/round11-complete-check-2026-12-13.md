# Complete round 11 frozen comparison

The last frozen fixture, Beşiktaş Fuzul–Yukatel Denizli Basket (beIN
event 1518196), finished **76–71**. At 17:19:47–48 UTC on December 13,
the [beIN round board](https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=11&st=0)
and [fixture page](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur)
showed the same ordered final, with both start fields equal to 15:00 UTC
and all eight round-11 identities intact. Four ordered team, date and score
entries in the [standings](https://beinsports.com.tr/lig/basketbol-super-ligi/puan-durumu)
now corroborated it. These were absent from the earlier standings capture.
The [official Beşiktaş match center, event 26307](https://www.bjk.com.tr/tr/mac_merkezi/canli/26307)
and [Sofascore](https://www.sofascore.com/basketball/match/yukatel-merkezefendi-belediyesi-basket-besiktas-gain/DIcsQOwc)
both identified the same match and final. This is not a federation final
or a claim about the final-whistle time.

Both frozen models picked Beşiktaş (home probabilities **79.20%** and
**92.60%**, respectively). All eight forecasts were frozen before tip
and evaluated; no selected-only records were used.

| Same eight resolved games | Reference | Candidate |
| --- | ---: | ---: |
| Winner accuracy | 6/8 (75.00%) | 6/8 (75.00%) |
| One-probability Brier | 0.161608 | 0.149318 |
| Log loss | 0.500214 | 0.444345 |

The JSON uses the equivalent two-class Brier sum. The paired uncertainty
intervals for accuracy, Brier and log loss all include zero; there were only
three day blocks. The candidate did not improve winner accuracy and is
well below the 100-game, 20-day protocol minimum. Do not promote. The
existing forecasts, seven older settlements, source snapshot, protocol,
training archive and production/live scorecard were not changed.
