# BSL ileri dönem eşleşmiş kalibrasyon deneyi

Bu çalışma #117'deki geriye dönük kalibrasyon adayını araştırma için
ayrı kaydeder; üretim varsayılanı ve mevcut tahmin defteri değişmez.
İlk çift 7 Aralık 01:46 UTC'de, Pizzabulls Bordo Bandırma–Beşiktaş
maçının planlanan 16:00 UTC başlangıcından önce kaydedildi.
Maç saati [TBF programı](https://tbf.org.tr/ligler/bsl-2012-2013/haber/turkiye-sigorta-basketbol-super-ligi-nde-10-hafta-karsilasmalari-oynanacak-2026-12-03)
ve [beIN fikstürü](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur)
ile eşleşiyor. Beşiktaş olasılığı: referans %61,10, aday %56,17.
Bu iki sayı maç öncesi olasılıktır, başarı oranı değildir.

```sh
PYTHONPATH=src python -m scripts.run_bsl_calibration_shadow
PYTHONPATH=src python -m pytest -q tests/test_bsl_calibration_shadow.py tests/test_regional_calibration.py tests/test_leakage.py tests/test_experiment_metrics.py tests/test_shadow.py
```

Her çift aynı arşiv ve bilgi kesiminden hesaplanır. Tahmin saati veya
maç gününden daha erken olan UTC gün sınırından itibaren sonuçlar
girdiden dışlanır. İlk tahmin dosyası daha sonra aynı karşılaşma için
değiştirilemez. Skor yalnız aynı yayıncı kimliğine, doğru takım
kimliklerine, maç bitti durumuna ve zaman damgasına sahip ayrı
kayıttan eşleşir. Yayıncının bildirdiği başlama saati, fiziksel hava
atışının bağımsız ölçümü değildir. Eksik veya sonradan çelişen
skorlar değerlendirmeye alınmaz. Fikstür yalnızca yayımlanan haftayı
kapsar; ilk kayıtta 1 bekleyen, 0 eşleşen final vardı.

Başarı incelemesi en az 100 eşleşen maç, 20 farklı gün ve mevcut
eşleştirilmiş karşılaştırma kapıları ister. Bu dal üretime geçiş
gerçekleştirmez. Sonuçlar tahminlerden ayrı dosyalara gelir.
