# Süper Lig: preview of the before-cutoff coverage gap

Read-only replay on `ed652dc4017a5f98bd2113f306bb0d5827fdf225`, pinned football cutoff Dec 20 12:52:17 UTC. This is not a proposal to automatically trust absent or ambiguous finals.

Across all leagues, exactly three pending rows had an independently captured final before that cutoff and an exact match on event ID, ordered publisher team IDs and scheduled kickoff. All were TR1. The archived forecast checksums were revalidated; fresh ESPN full-time responses and the TFF match scores later corroborated all three. The later corroboration is retrospective and was not known at the saved cutoff.

| Fixture | TFF result | Frozen pick | Add only in preview |
| --- | --- | --- | --- |
| [Başakşehir–Erzurumspor](https://www.tff.org/Default.aspx?macID=317921&pageID=29) | 1–1 | Home | Miss |
| [Gençlerbirliği–Çorum](https://www.tff.org/Default.aspx?macID=317923&pageID=29) | 2–1 | Home | Hit |
| [Çorum–Amed](https://www.tff.org/Default.aspx?macID=317915&pageID=29) | 0–4 | Away | Hit |

The first two were reported in #239; Çorum–Amed is the newly corroborated older pending row. They are counted exactly once in this preview, never added to the published card. Later finals from #239 that had not yet been observed at the pinned cutoff do not enter this slice.

| Scope | Published → coverage preview | Brier | Log loss |
| --- | --- | --- | --- |
| TR1 | 18/30 (60.00%) → 20/33 (60.61%) | .533574 → .548852 | .909975 → .928800 |
| Football | 243/482 (50.41%) → 245/485 (50.52%) | .609787 → .610355 | 1.018270 → 1.018881 |

The probabilities are unchanged. Added coverage alone raises the displayed fraction slightly while probability scores worsen; this is not a model improvement. Any production source-policy change should have independent approval, explicit treatment of conflicts, and isolated validation. The live data, code paths and scorecard remain unchanged.

```bash
PYTHONPATH=src:. python scripts/audit_tr1_confirmed_gap.py . captures ed652dc4017a5f98bd2113f306bb0d5827fdf225
```
