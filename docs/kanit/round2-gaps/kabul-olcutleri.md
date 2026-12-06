# Ajan 1 · İkinci tur ölçüm protokolü v1 · 5 Aralık 2026

Bu sürüm yeni takvim ve isabetli şut adaylarının maç satırları teslim alınmadan hazırlandı. 702 eski maç hata keşfi içindir. Taban main 6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7, ölçüm kodu 20fb848a46a7949a1d846692cc50dffb24d32b35. Noesis’teki “EuroLeague takvimi ve futbolda şut farkı” görev ayrımı esas alındı.

## Veri kabulü

- Ajan 2 EuroLeague tüm yarışmalardaki dinlenme farkını, Ajan 3 EN1 ve EN2 için geçmiş isabetli şut farkını teslim eder. Her ajan hedef dönem, katsayı, asgari geçmiş, ayar seçimi ve kaynak kapsamını sonuçları açmadan kaydeder. EN1 ve EN2 için ayrı karar verilir.
- Birim spor + lig + kanonik maç kimliği. İlk geçerli donmuş tahmini say. Model çifti aynı maç, kesim, sürümlenmiş girdi ve başlama bilgisini kullanmalı. Her iki role aynı ek veri anlık görüntüsünü ver; referansın ek alanı kullanmaması beklenir. Sonucu ve ilk görüldüğü anı ayrı final dosyasında tut.
- Yeni özellikte kaynak, sağlayıcı takım ve maç kimliği, kanonik takım, yarışma, olay anı, ilk gözlem anı ve kaynak sürümü bulunmalı. Kaynak kesimden sonra görüldüyse dışla. Tarih düzeyinde eğitimde aynı UTC gününü dışla. Takma adı iki takıma giden satırı incelemeye al. Eksik fikstürü dinlenme, eksik şutu sıfır kabul etme. Veri veya aday yoksa nedenini ve referansa dönüş kararını yaz.
- Geçmiş yayın zamanı belirsizse arşiv kanıtı olarak etiketle. Karşılaştırmayı tüm hedef maçlar, iki tarafta veri olanlar ve eksikte referansa dönülen kapsam için göster. Yeni kaynak kapsamı bugün bilinmiyor; ajan tesliminde sayılacak.

## Kazanan adayının kararı

- Birincil ölçü aynı maçlarda net ek doğru = düzelen − bozulan. Her lig için dört hücre, tüm maçlar, %65 güven eşiği, iki modelin aynı sayıda maç seçtiği karşılaştırma ve seçkilerin kesişimi verilir. Seçim bağı maç kimliğiyle çözülür. Ham ve 5 Aralık lig ağırlıklı sonuçlar ayrı hesaplanır.
- Bu tur için önerilen arşiv elemesi: kronolojik sonraki değerlendirme döneminde net doğru pozitif, log loss ve Brier farkları sıfır veya negatif, referansa dönüş dahil tüm hedeflerde net kazanç pozitif olmalı. En etkili takım veya ay çıkarılınca net kazanç negatife dönüyorsa ek kanıt iste. Kaynak kapsaması iki farklı zaman dönemini değerlendirmeye yetmiyorsa veri topla. Arşiv elemesini geçen aday yalnızca ileri izlemeye önerilir.
- Mevcut genel ileri deney kuralı: lig başına en az 100 eşleşmiş final, 20 farklı UTC günü, aday seçkisinde 20 maç, referans seçki kapsamının en az %90’ı. Aday eksi referans isabet farkının gün bloklu %95 alt sınırı >0, log loss farkının üst sınırı <0, Brier farkı ≤0. Her iki zaman yarısında isabet farkı ≥0, log loss farkı ≤0. Etkin protokol, kod ve girdi kanıtı doğrulanır. Geçerse karar kullanıcı incelemesine sunulur.
- Tek model isabetinde Wilson %95; eşleşmiş farkta aynı günün maçlarını birlikte örnekleyen 2.000 tekrar ve 20261205 tohumu kullanılır. Her tablo maç kimliklerine geri bağlanır.

## Futbol yan ürünleri

- 2,5 alt/üst için önerilen ileri araştırma kararı: sabit hedef ligde en az 100 ortak final ve 20 gün sonrasında, adayın Brier farkının gün bloklu %95 üst sınırı hem üretime hem dondurulmuş, yumuşatılmış lig sıklığı referansına karşı <0 olmalı. Tüm maçlarda iki rakibe karşı net doğru pozitif ve log loss kötüleşmemiş olmalı. İlk/ikinci yarıda Brier yönünü, üst/alt seçimi ve paydaları yayımla. Eşik ve başlangıç kuralı ilk yeni maçtan önce kayda geçer.
- Çifte şans ayrı ikincil ileri deneydir. Eski +33 sonuç keşif bulgusudur. Önceden sabitlenmiş model ve hep 1X kuralına karşı aynı maçlarda isabeti ölç. Bu tur için öneri: en az 100 final ve 20 gün sonrası iki karşılaştırmada da eşleşmiş isabet farkının %95 alt sınırı >0 ise kullanıcı araştırma incelemesine sun. 1X/12/X2 dağılımını göster. Kazanan adayının kararı bu iki yan üründen bağımsızdır.
