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
skorlar değerlendirmeye alınmaz. İlk kayıtta 1 bekleyen, 0 eşleşen final vardı.

Başarı incelemesi en az 100 eşleşen maç, 20 farklı gün ve mevcut
eşleştirilmiş karşılaştırma kapıları ister. Bu dal üretime geçiş
gerçekleştirmez. Sonuçlar tahminlerden ayrı dosyalara gelir.

## Hafta seçicisiyle kapsama (7 Aralık 2026)

Varsayılan beIN fikstürü yalnızca 10. haftayı gösterirken, sayfanın
kullandığı yayıncı uç noktası 9. ve 11. haftaları da sundu. 9. haftada
8 zaman damgalı final, 10. haftada 7 final ile önceki kayıtlı maç,
11. haftada 8 yeni maç bulundu. 11. haftanın sekiz eşleşmesi
[Beşiktaş fikstürü](https://bjk.com.tr/tr/fikstur/2/10/709/673?fromMobile=true)
ve [TBLStat](https://bsl.tblstat.net/games/2627) ile karşılaştırıldı.
[Ham 11. hafta yanıtı](beIN-round11-2026-12-07.json) sekiz yeni kayda
yazılan kaynak SHA-256 değeriyle eşleşir.

Araştırma çalıştırıcısı varsayılan sayfaya ek olarak aynı aşamadaki
önceki ve sonraki geçerli haftaları denetler. Daha eski bir haftayı
açıkça denetlemek için örneğin `--round 10` eklenebilir. Yanlış
hafta, geçersiz eşleşme veya eksik kaynak yanıtı raporlanır;
korunmuş tahminler tekrar oluşturulmaz. Kaynak değişikliği yeni bir
deney kimliğiyle kaydedildi. 10. haftanın eski tahmini ve yeni
sekizli, sonuçları gelene kadar ayrı kohortlarda takip ediliyor.

Her iki model için de deney dalında sabitlenmiş aynı 4.131 maçlık BSL arşivi
kullanıldı (76 maç 2026–27 sezonundan; en son arşiv günü 5 Aralık).
Bu PR yeni lig sonuçlarını arşive yazmaz. Karşılaştırmanın bu turda
henüz finali yok; 8/8, tahmin kapsamıdır, doğruluk değildir.

## İlk ileri dönem sonucu (7 Aralık 2026)

[beIN maç sonu](https://beinsports.com.tr/lig/basketbol-super-ligi/fikstur)
ve [Beşiktaş maç raporu](https://www.bjk.com.tr/tr/mac_merkezi/canli/26300):
**Bordo Bandırma 80–87 Beşiktaş.** [Ham 10. hafta
yanıtı](beIN-round10-final-2026-12-07.json) 1518187 kimliğini,
`matchEnded` durumunu, aynı 16:00 UTC başlangıcı ve skoru gösteriyor
(SHA-256 `c827508e9643adb068bf32eb620b8fe23d01518c4d78378bc76c526924044b79`).

Orijinal iki tahmin de Beşiktaş’ı seçti (%61,10 referans / %56,17
aday). Tek maçta sınıfların toplamı üzerinden Brier **0,302628 /
0,384257** ve Log Loss **0,492644 / 0,576831**; düşük daha iyi.
Her iki tahminin skoru 82,94–84,51: ev sahibi hata 2,94; deplasman
hata 2,49; toplam hata 0,45; fark hatası 5,43 sayı. Bu çifte maç
öncesi aralık veya alt/üst çizgisi kaydedilmedi, sonradan eklenmedi.

[İlk çiftin ayrı sonucu](latest.json): 1 maç / 1 gün, seçili alt
kümede 0 maç ve üretime geçiş yok. Bu örnek için yeniden örnekleme
aralığı anlamlı belirsizlik tahmini değildir. Ayrı 11. hafta deneyinde
sekiz çift hâlâ bekliyor. Tahmin dosyaları ve arşiv değiştirilmedi.

## Final doğrulama sırası

İlk gelen final zaman damgası, değiştirilemez sonuç dosyası
oluşturulmadan önce puanlama kurallarıyla denetlenir. Örneğin,
kaydedilen başlangıca göre 6 saati aşan bir sapma bu dosyayı
oluşturmaz; aynı maçın düzeltilmiş ve doğrulanmış sonucu daha sonra
kabul edilebilir. Geçersiz bir sonraki yanıt, daha önce doğrulanmış
bir sonucu da beklemeye almaz. Buna karşılık, geçerli görünen iki
farklı skor hâlâ incelemeye alınır; ilk dosyanın üzerine yazılmaz.
