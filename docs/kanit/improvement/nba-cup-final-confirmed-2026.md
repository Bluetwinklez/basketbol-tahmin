# NBA Cup final: real pregame venue regression

On December 9, 2026, the [ESPN dated scoreboard](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261211) returned one scheduled game, event `401909456`: designated home BOS (ESPN 2), away SA (ESPN 24, archive SAS), at 2026-12-12 01:00 UTC. ESPN reported `neutralSite=true`, the `NBA Cup Championship` event note, and Hinkle Fieldhouse. The [official NBA game](https://www.nba.com/game/sas-vs-bos-0062600001) independently confirms the ordered teams; the [league announcement](https://www.nba.com/news/emirates-nba-cup-key-dates-schedule) confirms the venue and start time. The ESPN response SHA-256 was `e56dd321245e7f5cc87f5fe299b6b5ed64b3f25a09861cf1e1854d4add94cc1e`.

## Isolated replay

The same unmodified ESPN response was loaded into an isolated daily schedule snapshot using a 96-hour pregame replay window. The standard prediction function was replaced with a synthetic sentinel to observe calls and file creation without making or publishing a model prediction.

| Version | Parsed fixtures | Standard model calls | Upcoming projections | Frozen records |
| --- | ---: | ---: | ---: | ---: |
| main `d7b9b905` | 1 | 1 | 1 | 1 |
| neutral guard `e604a4a2`, also applied to the same main | 1 | 0 | 0 | 0 |

The guarded report identifies the event and says why no ordinary home-court estimate was recorded. The retained compact regression uses only source fields consumed by the parser; separate native-venue controls remain in the NBA schedule tests. The 96-hour window is for replay only; the production default was not changed. This is an eligibility regression, not a forecast, a model lift, or a new result. No existing records were modified.
