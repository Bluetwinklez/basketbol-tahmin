# Yol haritası (1 Ocak 2027)

24 Aralık 2026 yol haritasının yerini alır. Eski bulgular bu dosyanın git geçmişindedir. Sayılar 31 Aralık 2026 karnesinden; "ek ölçüm" denenler 1 Ocak'ta aynı kayıtlardan bir kez hesaplandı, protokolü önceden yazılmadı ve karar kanıtı sayılmaz.

## Neredeyiz

| Ölçüm | Sonuç |
|---|---|
| Ana liste (%75 ve üstü) | 52/60, %86,7 (gerçek oran %76–93 arasında olabilir) |
| Bütün basketbol | 969 maçta %67,1 (hep ev sahibi: %56,7) |
| Bütün futbol 1X2 | 558 maçta %50,7 (hep ev sahibi: %41,6) |
| Oranı bilinen 122 basketbol maçı | piyasa %64,8, model %59,0 |
| NBA, 22 Aralık'tan önce dondurulan (ek ölçüm) | 140 maçta %57,1 |
| NBA, güncel veriyle dondurulan (ek ölçüm) | 15 maçta 12 doğru; karar için az |
| Toplam sayı, çizgisi bilinen 137 maç (ek ölçüm) | ortalama hata: model 15,2, bahisçi çizgisi 15,0 |
| Toplam sayıda doğru taraf, alt ya da üst (ek ölçüm) | %46,7; yazı turadan iyi değil |
| Bültendeki basketbol maçları, 24 Aralık–1 Ocak (ek ölçüm) | 806 maç: 276'sı modelin tanıdığı liglerde, 205'i ABD kolej ligi, 325'i diğer |

## Hedefler

1. Ana listede %75–80 isabeti 200 sonuçta doğrulamak.
2. Basketbolda piyasayla arayı kapatmak: log loss farkı şu an 0,669'a karşı 0,621.
3. Bültendeki maçların daha büyük bölümüne tahmin verebilmek.
4. Her gün aynı saatte çıkan, bozulunca haber veren bir liste.

Bütün maçlarda %75 hedef değildir; piyasa da oraya ulaşmıyor.

## 1. Bu hafta: bozulacak ve eksik olanlar

| İş | Neden | Bitti sayılması için |
|---|---|---|
| Japon takım adlarını bültenle eşlemek | Sonuçlanan 55 maçın 53'ü eşleşmiyor; liste Japonya'dan çok maç alıyor | Yeni maçların en az %90'ı eşleşir, yanlış eşleşme yok. Hazırlık: PR 330 |
| "Bilinen eksik kaynak" kayıtları | 18 kaydın 17'si 9 Ocak'ta doluyor, sonra her çalışma kırmızı biter | Tarihler kaynak kaynak yenilenir ya da kayıt silinir |
| Türkiye'nin 6 eksik skoru | 18 takımın 11'inin tahminini durduruyor, lig 17 Ocak'ta dönüyor | Skorlar içeride. Hazırlık: PR 324 |
| Liste bayatlayınca uyarı | Kesinti bugün ancak bakınca görülüyor | 28 saatte yeni liste yoksa GitHub'da tek kayıt açılır, düzelince kapanır |
| İlk hafta denetimi (4 Ocak) | Planlı | Kaybolan, değişen, geciken tahmin yok |

## 2. Ocak: modelin girdisi

Hepsi önce protokol, sonra tek geriye dönük ölçüm. Çıtayı geçmeyen alınmaz.

1. **Dinlenme gününü yerel güne çevirmek.** NBA'de art arda maçların %17'si işaretlenmiyor. Bu bir hata düzeltmesi; yeni bir yorgunluk etkisi aranmıyor.
2. **Arjantin'in art arda maç katsayısı.** Tek maçtan öğrenilmiş. Tahmin süresi kısalmadan önce düzeltilmeli.
3. **NBA oyuncu rotasyonu.** PR 308: 3.962 maçta log loss 0,6064'ten 0,6046'ya indi, doğru sayısı 2.660'tan 2.662'ye çıktı. Kazanç küçük; canlı eşli deneme olarak başlar, yayındaki tahmini değiştirmez.
4. **NBA sakatlık raporunda oyuncu eşleşmesi.** PR 313 hatayı düzeltiyor. Geçmiş denemede isabete katkısı görülmedi; veri doğruluğu için alınır.
5. **Futbolda "tek eksik skor" kuralı.** Bir skor eksikken tahmin ne kadar bozuluyor, ölçülür. Bozulmuyorsa kural gevşetilir.
6. **Japonya'da lig değiştiren kulüplerin geçmişi.** B.ONE'da 25 kulübün 13'ü sıfırdan başlıyor; listenin B.ONE isabeti 3/5.

## 3. Ocak–şubat: toplam sayı (alt/üst)

Model her maç için toplam sayı üretiyor ama listede ve karnede bahis çizgisiyle kıyaslanmıyor.

1. Bültendeki toplam sayı çizgisi karneye eklenir: ortalama hata ve doğru taraf, lig lig.
2. Lig bazında kayma izlenir. Ek ölçümde Kore'de 5,8 sayı düşük, Arjantin'de 4,0, ABA'da 3,8 sayı yüksek tahmin edildi. Güncel sezon ortalamasına uyum geriye dönük ölçülür.
3. Sayfada her maç için beklenen skor ve %80 aralığı gösterilir. Aralık geniştir: ortalama 44 sayı.
4. **Alt/üst tavsiyesi verilmez.** Kapı: çizgisi bilinen en az 500 maçta doğru taraf %55'i geçmeli. Bugünkü değer %46,7.

## 4. Ocak–şubat: ABD kolej ligi

Bültendeki en büyük tek lig (806 maçın 205'i) ve modelde yok.

1. Kaynak: NBA için kullandığımız ESPN skor servisi geçmiş kolej maçlarını da veriyor (13 Aralık 2025 için 102 maç). Kullanım şartları toplamadan önce kontrol edilir.
2. En az beş sezon toplanır. Takım kimlikleri, tarafsız saha ve alt lig rakipleri ayrılır.
3. Mevcut model değiştirilmeden geriye dönük ölçülür: kazanan, fark, toplam sayı; hep ev sahibi tabanına karşı.
4. Geçerse günlük tahmin başlar, ayrı başlıkta ve ayrı sayılır. Ana listeye ancak kendi kaydıyla girer.

Risk: 360'tan fazla takım var ve kadrolar her yıl değişiyor; sezon başı zayıf olabilir.

Ardından bültende sık geçen ligler aynı yoldan değerlendirilir: Almanya, İspanya, Polonya, İtalya. Modelde olup verisi bayatlayan EuroCup, NBL, CBA ve VTB ya güncellenir ya da tahmini kapatılır.

## 5. Piyasa bilgisi

1. Handikaptan kazanma olasılığı: 200 maç birikince karneye ayrı sütun olarak eklenir.
2. %10 model + %90 piyasa karışımı: 500 oranlı maçta karar. Şu an 122.
3. Karışım geçerse sayfada modelin yanında gösterilir. Modelin piyasadan çok ayrıldığı maçlar işaretlenir.
4. Her maçta bahisçi payı gösterilir, böylece %80'lik bir tahminin oranının değip değmediği görülür.

## 6. Karar takvimi

| Karar | Gereken | Beklenen zaman |
|---|---|---|
| İkinci liste (%70–75) başlar | – | 8 Ocak |
| Ana liste | 200 sonuç | ocak ortası–sonu |
| Yeni futbol yöntemi | 500 maç | şubat sonu–mart |
| Oranla karışım | 500 oranlı maç | şubat |
| NBA'de bir gün önce tahmin | 650 maç | nisan başı |
| La Liga çifte şans | 200 sonuç | yaklaşık bir sezon |

Sayı dolmadan isabete bakıp kural değiştirilmez.

## 7. Depo düzeni

- 66 açık PR var. Dördü bu planda kullanılıyor (308, 313, 324, 330). Kalanlar tek maç doğrulamaları, biten araştırmalar ve iki bağımlılık güncellemesi; kapatma kararı depo sahibinin.
- Araştırma çıktıları günlük veri kaydından ayrılır, böylece birindeki hata ötekini durdurmaz.
- Brezilya ligi: skor kaynağı bulunamazsa listeden çıkarılır.

## En son

Bilgisayardaki zamanlanmış görev (`scripts/windows/install-daily-refresh.ps1`). Liste o zamana kadar GitHub'ın gecikmeli saatine bağlı.

## Yapmayacaklarımız

Lig bazında yüzde düzeltme, yeni yorgunluk ve seyahat etkileri, yeni reyting yöntemleri, Kore ligini listeye almak, futbol alt/üst ve karşılıklı gol, yeni futbol ligleri.
