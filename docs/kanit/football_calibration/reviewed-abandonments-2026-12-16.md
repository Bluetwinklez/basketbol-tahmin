# Prior-season replay: two officially reviewed interruptions

Research-only sensitivity on the same 429 frozen 1X2 matches. The previous
[#197 experiment](https://github.com/Bluetwinklez/basketbol-tahmin/pull/197)
gave FR1 and NL1 no adjustment because each archive had one unverified game.
The missing fixtures have different outcomes and must not both become
ordinary finals.

- **NAC Breda–Heerenveen**: the [KNVB ruling](https://www.knvb.nl/nieuws/betaald-voetbal/vriendenloterij-eredivisie/71803/wedstrijd-nac-breda-sc-heerenveen-definitief)
  ordered the remaining minutes to be played. [NAC reports](https://www.nac.nl/nieuws/winst-in-twee-delen-voor-gedegradeerd-nac)
  the completed 2–0 on May 11. Include once as a resumed regulation final
  in an in-memory view; don't change original date or home/away identity.
- **Nantes–Toulouse**: the [LFP on May 27](https://www.lfp.fr/article/commission-de-discipline-les-decisions-du-27-mai-2026)
  ratified the interrupted 0–0. This is a standings result, not a
  full regulation observation. Exclude only that exact identity from the
  scoring feature, leaving 305 completed regulation games. Do not fill
  it with a fabricated 90-minute 0–0.

Opt-in only, exact pinned archive hashes and identity/status validation.
Reviewed evidence dates must precede every affected target freeze; all
retrospective measures use only the prior-season view and frozen predictions.
No current outcome, production snapshot, or coefficient changes.
Replay at main ledger `5fb27239987b50737ba24dce957afc4fb3dc5f94` with
cutoff December 16 02:37:00 UTC. All 429 test fixtures remain in every arm.

| Arm | Correct / total | Brier | Log Loss |
| --- | ---: | ---: | ---: |
| Frozen model | 216/429 | .611488 | 1.021331 |
| #197, no reviewed archives | 217/429 | .612546 | 1.022802 |
| Review FR1 only | 216/429 | .612912 | 1.023283 |
| Review NL1 only | 216/429 | .612902 | 1.023241 |
| Review both | 215/429 | .613267 | 1.023722 |

With both reviews, FR1 falls 20/40 → 19/40 and NL1 23/45 → 22/45 vs
the frozen model. 32 FR1 and 30 NL1 forecasts gain coverage; the 277
adjusted and 152 fallback matches all count. Seven picks change and no
draw is a top choice (112 actual draws). Do not promote: extra
historical coverage did not improve the model.

```sh
PYTHONPATH=src:. python scripts/evaluate_football_team_scoreless.py --reviewed FR1 --reviewed NL1
```

Both-variant digest: `16b05404ad74ec51b96776488c359f46dc3f7724bd58e09d4b52ebc1c50b3b64`.
No production records or archives are updated.
