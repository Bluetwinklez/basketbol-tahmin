# Türkiye BSL: Kalibrasyonun tek başına katkısı

#117'nin aynı 525 maçını ve 243 UTC gününü yeniden ürettim. Maç bazlı
dosya ve #117'deki kayıtlı SHA-256 birebir aynı; yeni maç eklenmedi.
Bu geriye dönük bir ayrıştırma, yeni canlı test değildir.

| 525 maç | Doğru | Accuracy | Log Loss | Brier |
|---|---:|---:|---:|---:|
| Seçilen mevcut model | 372 | %70,86 | 0,564586 | 0,380774 |
| Ham ensemble | 376 | %71,62 | 0,560958 | 0,378955 |
| Kalibre ensemble | 381 | %72,57 | 0,560724 | 0,378392 |

Ham ensemble, referanstan kalibre ensemble'a toplam log loss
iyileşmesinin %93,95'ini açıklıyor. Kalibrasyonun ham ensemble'a
göre log loss farkı −0,000234 (UTC gün bloklu %95 aralığı:
−0,007034 ile +0,006136). İsabet farkı +0,95 yüzde puan
(−1,16 ile +3,03) ve iki sınıflı Brier farkı −0,000563
(−0,006483 ile +0,005404); üçü de sıfırı kapsıyor.

Kalibrasyonun +5 doğru seçiminin tamamı 2024–25'te geldi; o sezonda
log loss az da olsa kötüleşti. 2025–26'da doğru sayısı değişmedi
ve log loss hamdan biraz iyi, mevcut referanstan biraz kötüydü.
Güvene göre en üst %25 ve %50 kapsamda ise ham ensemble iki
olasılık kaybında da daha iyi. Eşit kapsama sütunları model başına
ayrı sıralanır ve farklı maçlardan oluşabilir; eşleşmiş belirsizlik
aralığı aynı 525 maç üzerinden hesaplandı. Sezon ve kapsam tabloları
özet JSON'da.

**Karar:** İyileşme kanıtı yok. Üretim modeli değişmedi ve #121'in ilk
maç öncesi çifti aynen duruyor. Ham ensemble ile sigmoid farkını
ayrı ileri dönem deneyine ancak yeterli, tutarlı sinyal varsa taşı.

```sh
PYTHONPATH=src python -m scripts.evaluate_regional_calibration --leagues TR_BSL --output /tmp/bsl-isolated
PYTHONPATH=src python -m scripts.compare_regional_calibration /tmp/bsl-isolated/TR_BSL.jsonl --output /tmp/bsl-isolated/calibration-only.json
PYTHONPATH=src python -m pytest -q tests/test_calibration_isolation.py tests/test_regional_calibration.py tests/test_experiment_metrics.py tests/test_leakage.py
```
