# Round 11 Sunday settlement: first final

At 13:43 UTC on December 13, the [beIN round board](https://beinsports.com.tr/api/fixture?a=l&o=393&s=3986&r=11&st=0) and [fixture page](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur) agreed on all eight ordered IDs and both start fields; both representations agreed on the six final rows. The board recorded game 1518200, Türk Telekom–Trabzonspor, as `matchEnded` at **99–82**, with the published 10:00 UTC start in both fields. The [standings](https://beinsports.com.tr/lig/basketbol-super-ligi/puan-durumu) repeated the ordered team IDs, Istanbul date and score four times. [A separate Anadolu Ajansı game report](https://www.sozcu.com.tr/trabzonspor-ankara-da-maglup-oldu-p389259) also reported 99–82. The [federation's Saturday recap](https://www.tbf.org.tr/ligler/tbsl-2026-2027/haber/turkiye-sigorta-basketbol-super-ligi-nde-11-hafta-heyecani-yasaniyor-2026-12-12) confirms the fixture time, not this Sunday's final. Source capture time is not final-whistle time.

Both frozen predictions selected the home winner (reference **69.47%**, candidate **88.33%**). Bursaspor–Esenler Erokspor was in its second half, so the live 43–36 was not used. Beşiktaş–Denizli had not started. Neither fixture was removed from the frozen eight-game cohort.

| Same six resolved games | Reference | Candidate |
| --- | ---: | ---: |
| Winner accuracy | 5/6 (83.33%) | 4/6 (66.67%) |
| One-probability Brier | 0.154656 | 0.161690 |
| Log loss | 0.488523 | 0.474490 |

The JSON reports the two-class Brier sum. Three day blocks give a wide paired log-loss range that crosses zero. The candidate's improved log loss does not offset the worse accuracy and Brier, and the sample is well below the review minimum. No promotion. Only one final and a separate report were appended; forecasts, the protocol, the input snapshot, prior settlements, the training archive and the production scorecard were not changed.
