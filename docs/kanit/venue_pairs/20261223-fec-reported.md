# FEC December 23: ten reported finals, three changed schedules

**Research-only preliminary reconciliation. Not strict terminal evidence, not a scorecard addition or model promotion.**

Pinned main `f6e72e589f2eee9d56af7ab884e4994d96d594f5`. All ten December 23 UTC FEC matches in the 114-pair [fixed manifest](https://github.com/Bluetwinklez/basketbol-tahmin/blob/c7713c725b9c247d0b3f4c931627ffec9b16305e/docs/kanit/venue_pairs/20261218.json) have their original forecast identity, ordered club IDs, freeze timestamp, probabilities and checksum confirmed. None occurs in the normalized final archive or the native scorecard at the pinned cutoff. The official games-page request returned HTTP 403; this prevents a full-data refresh and proves neither missing matches nor a parser defect. Last valid archive is untouched.

All ten reported finals were located before 22:52:39Z. Federation [matchday recap](https://www.fiba.basketball/en/news/chalon-mykonos-win-deciders-trepca-stun-trier-as-final-five-advance) confirms seven score facts, and [VEF's official report](https://www.vefriga.com/jaunumi/vef-riga-izcina-uzvaru-par-fribourg-olympic-un-nodrosina-pirmo-vietu-h-grupa/) confirms one. Two remain secondary-only: [AA syndication](https://ajansspor.com/haber/basketbol-fiba-erkekler-avrupa-kupasi-741834) for Bakken and [BTA](https://www.bta.bg/bg/news/sport/1273306-lokomotiv-plovdiv-dopusna-sedmo-porazhenie-i-priklyuchi-uchastieto-si-v-turnira-) with [Report.az](https://report.az/komanda/fiba-avropa-kuboku-neftci-qrupdaki-sonuncu-oyununda-qelebe-qazanib) for Neftchi. These two are not official FIBA finals. The Vienna result includes double overtime; no regulation-only final is inferred.

| Event ID | Match | Reported final | Evidence | Latest scheduled shift |
|---|---|---:|---|---:|
| 135692 | Trepca–Trier | 73–68 | FIBA | 0 min |
| 135693 | Opava–Promitheas | 55–64 | FIBA | +30 min |
| 135781 | Vienna–Nitra | 127–117 (2OT) | FIBA | 0 min |
| 135812 | AEK–Iraklis | 74–71 | FIBA | 0 min |
| 135842 | Kalev–Chalon | 72–94 | FIBA | 0 min |
| 135872 | Bakken–Denizli | 101–80 | AA | 0 min |
| 135873 | LANDAU–Benfica | 60–82 | FIBA | -120 min |
| 135901 | Neftchi–Lokomotiv | 117–87 | BTA / Report.az | +90 min |
| 135902 | Oradea–Mykonos | 64–72 | FIBA | 0 min |
| 135903 | VEF–Fribourg | 79–77 | VEF | 0 min |

The latest archived fixture snapshot, 14:23:54Z on December 23, still lists nine as scheduled and LANDAU as unverified; the three changed clocks are 17:00→17:30, 15:00→13:00 and 15:00→16:30 UTC respectively. The original freezes on December 16 precede both scheduled versions; that does **not** prove actual tipoff or final whistle. In particular, the LANDAU snapshot was captured after its revised scheduled start. Do not replace the immutable original kickoff or treat the changed schedule as a verified actual start.

On the complete ten-game **reported-final preview** (not the live or the strict series):

| Metric | Original | Fixed venue candidate |
|---|---:|---:|
| Correct | 6/10 | 6/10 |
| Brier | .288641 | .282396 |
| Log loss | .804245 | .785715 |

The candidate's probabilities are modestly better on this small sample, but winner accuracy does not improve. This preview is deliberately not appended to strict #204 (45/114, original 27 correct, candidate 26). Zero new terminal evidence and zero native settlements. The production scorecard still shows football 259/507 (51.08%), basketball 524/782 (67.01%). A clean regeneration confirmed all sport metrics (only three float CI endpoints differ below 1e-14); new second-list lines from merged #300 appear in the regenerated policy section, not the published card yet. No claim of prospective performance from that list.

Reproduce the read-only receipt:
```sh
PYTHONPATH=src:. python scripts/audit_fec_dec23_reported_finals.py . /path/to/original-20261218.json
```

Next: when the canonical source becomes available, compare these reports with exact final and settlement records, resolve all three moved clocks independently, and obtain actual terminal evidence before incrementing strict #204. No changing or refitting on the observed results.
