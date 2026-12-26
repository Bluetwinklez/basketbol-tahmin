# Yol haritası (24 Aralık 2026)

Bütün proje yeniden incelendi: basketbol modeli, futbol hattı ve otomasyon. Bu belge bulguları ve iş sırasını tutar. Önceki plan (23 Aralık) geçerli; bu belge onu yeni bulgularla günceller.

## Durum

| Ölçüm | Sonuç |
|---|---|
| Basketbol, bütün canlı tahminler | 782 maçta %67,0 (hep ev sahibi: %57,5) |
| Futbol 1X2 | 507 maçta %51,1 (hep ev sahibi: %42,6) |
| Ana liste (%75 ve üstü) | 24 Aralık'ta başladı, henüz sonuç yok |
| İkinci liste (%70–75) | 8 Ocak 2027'de başlıyor |

Olasılıklar gerçeğe yakın: %70–80 denen maçların %75'i, %80–90 denenlerin %89'u tuttu.

## Bulgular

Koddan ya da veriden doğrulananlar. "İnceleme hesabı" denenler yeniden çalıştırılarak hesaplandı, ayrı bir protokolle doğrulanmadı.

1. **NBA tahminleri iki ay eski veriyle yapıldı.** 2026-27 NBA sonuçları arşive ilk kez 22 Aralık'ta girdi. O güne kadar dondurulan 149 NBA tahmininin 140'ı 21 Ekim'de biten geçmişi kullandı. Canlı NBA isabeti %57,3 (96 maç); inceleme hesabına göre aynı model güncel veriyle %62,5 verirdi. 22 Aralık'ta düzeltildi. Eski tahminler değiştirilmez, karnede kalır.
2. **Bahis oranı toplama iki ay bozuktu.** 23 Ekim–22 Aralık arasındaki anlık görüntülerde tek fiyat yok. Piyasayla kıyas 782 maçın 19'unda yapılabildi. 22 Aralık'ta onarıldı; eski veri geri gelmez.
3. **Favori maçların oranı yok.** İddaa ağır favorinin kazanan oranını göstermiyor. 24 Aralık'taki canlı veride 80 maçın 20'si böyle; bunlar listeye giren türden maçlar. Aynı maçların handikap çizgisi fiyatlı.
4. **Futbolda tek eksik skor bir takımın bütün tahminlerini durduruyor.** Kasımda Süper Lig'de 18 maçın hiçbirine tahmin çıkmadı. Eksik skorların bir kısmı kod kaynaklıydı: lisanslı kaynak skoru geç yazınca maç iki günlük pencereden çıkıyor ve bir daha okunmuyordu.
5. **27 futbol tahmini hiç puanlanmıyor.** Tarihi değişen maçlar "incelemede" kalıyor ve kodda çıkış yolu yok. Puanlansalar 13/27 tutardı; yayımlanan %53,2 (637 maç) %53,0 olurdu. Türkiye'de fark büyük: %62,9 (35) yerine %56,5 (46).
6. **Zamanlama güvenilmez.** Son 30 günde günlük güncelleme ortanca 9,4 saat geç başladı, 2 gün hiç başlamadı. 54 çalışmanın 16'sı kırmızı bitti ama hepsi veri yayımladı; kırmızı durum uyarı olarak kullanılamıyor. Oran toplama 60 planlı çalışmanın 32'sinde çalıştı.
7. **9 Ocak'ta bütün çalışmalar kırmızıya dönecek.** 17 "bilinen eksik kaynak" kaydının hepsi aynı gün doluyor.
8. **Basketbol tahminleri ortanca 6 gün önce donuyor.** Arada takımlar 1,5–3,6 maç oynuyor. Biliniyordu; NBA için bir gün önce tahmin denemesi sürüyor.
9. **Dinlenme günü hesabı UTC gününe göre.** NBA'de gerçek art arda maçların %17'si işaretlenmiyor. Arjantin'de katsayı tek bir maçtan öğrenilmiş; tahmin süresi kısalırsa yanlış sonuç verir.
10. **Japonya'da lig değiştiren kulüpler geçmişini kaybediyor.** B.ONE'da 25 kulübün 13'ü sıfırdan başlıyor.
11. **Brezilya ligi çalışmıyor.** 103 maçın skoru yok, fikstür doğrulaması bu ligi kapsamıyor, 10 eski tahmin sonsuza kadar bekliyor.

Sorun bulunmayan yerler: ev/deplasman eşleşmesi, takım kimlikleri, geriye dönük testte veri sızıntısı, kalibrasyon, model seçimi.

## İş sırası

### A. Bu değişiklikte yapılanlar
- Oran toplayıcı handikap çizgisini de kaydediyor. Toplanmayan gün geri gelmediği için ilk iş bu.
- Geç gelen futbol skorları, önceki kontrollerde saklanan maç sonu kanıtıyla içeri alınıyor. İlk çalışmada 2 Portekiz maçı girer ve Sporting'in tahminleri açılır.
- Oran toplama günde 2 yerine 5 kez deneniyor.

### B. Bu hafta
1. Dinlenme günü hesabını yerel güne çevirmek. Önce protokol, sonra geriye dönük ölçüm; iyileşme yoksa alınmaz.
2. 27 bekleyen futbol tahminine puanlama yolu açmak.
3. Futbolda "tek eksik skor" kuralını ölçmek: bir maç eksikken tahmin ne kadar bozuluyor? Bozulmuyorsa kural gevşetilir.
4. Liste bayatlayınca GitHub'da tek bir uyarı kaydı açılması.
5. 9 Ocak'tan önce "bilinen eksik kaynak" kayıtlarını gözden geçirmek.

### C. Ocak
- 4 Ocak: ilk hafta denetimi. 8 Ocak: ikinci liste başlar.
- Handikaptan kazanma olasılığı: 200 maç birikince piyasa kıyasına ayrı bir sütun olarak eklenir.
- Ana liste için ilk karar 200 sonuçta.

### D. Sonra
- Tahmini maça daha yakın dondurmak (NBA denemesi 650 maçta, nisan başı).
- Japonya'da lig değiştiren kulüplerin geçmişini taşımak.
- Brezilya: skor kaynağı bulunamazsa listeden çıkarmak.
- Bilgisayardaki zamanlanmış görev (en sona bırakıldı).

## Yapmayacaklarımız
23 Aralık planındaki liste aynen geçerli: lig bazında yüzde düzeltme, yorgunluk ve seyahat etkisi, yeni reyting yöntemleri, Kore ligi, futbol alt/üst ve karşılıklı gol, yeni futbol ligleri.
