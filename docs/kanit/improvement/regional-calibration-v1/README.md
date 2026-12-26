# Bölgesel basketbol kalibrasyon deneyi

Mevcut lig politikasını yeni, düzenlileştirilmiş sigmoid kalibrasyonla
2024–25 ve 2025–26 sezonlarının aynı 2.115 maçında karşılaştırdık.
Modeller hedef sezondan önceki maçlarla eğitildi. Adayın sigmoid katsayıları
önceki doğrulama sezonunun ilk UTC-gün yarısında öğrenildi. O günün veya
daha sonraki günlerin skorları maç öncesi özelliklerde kullanılmadı.
Gözlem anında yayımlanmış verinin tam arşivi olmadığından, bu geriye dönük
bir testtir; ileri dönem performansı değildir.

| Lig | Maç | İsabet: mevcut → aday | Brier: mevcut → aday | Log Loss: mevcut → aday |
|---|---:|---:|---:|---:|
| ABA | 507 | %77,51 → %74,95 | 0,3097 → 0,3280 | 0,4697 → 0,4964 |
| Ukrayna | 259 | %69,50 → %69,11 | 0,3682 → 0,3571 | 0,5327 → 0,5248 |
| Türkiye BSL | 525 | %70,86 → %72,57 | 0,3808 → 0,3784 | 0,5646 → 0,5607 |
| Arjantin LNB | 824 | %65,17 → %63,59 | 0,4460 → 0,4450 | 0,6368 → 0,6362 |
| **Birleşik** | **2.115** | **%70,07 → %69,22** | **0,3876 → 0,3897** | **0,5661 → 0,5703** |

Brier iki sınıfın kare hata toplamıdır; ikili tek olasılık Brier'ının iki
katıdır. Her iki kayıp için düşük değer iyidir. BSL'de +9 doğru, ancak
gün kümesi bootstrap isabet farkı aralığı yaklaşık −0,37 ile +3,84
yüzde puan ve sıfırı içeriyor. ABA'da iki olasılık kaybı da kötüleşti.
Sonuç: üretime alınmadı. BSL için önceden kaydedilmiş, eşleşmiş yeni
maçlarla ikinci bir ölçüm gerekli. Kalibrasyonsuz ensemble sonuçları,
sezon, arşiv hash'leri ve aralıklar özet dosyasında.

Depo kökünden:
```sh
python -m scripts.evaluate_regional_calibration --output /tmp/regional-calibration
python -m pytest -q tests/test_regional_calibration.py tests/test_leakage.py tests/test_experiment_metrics.py tests/test_domestic.py
```
