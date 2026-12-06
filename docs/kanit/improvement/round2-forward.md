# İleri dönem ölçüm defteri

İlk koşu 5 Aralık 2026 tarihinde kaynak main 6473e84 ile yapıldı. Referans futbol modelinin yayımlanmış ilk olasılıkları ve doğrulanmış başlama saati kullanıldı. dc109-forward-v1 katsayıları PR #109 ve #114 ile sabit. Her yeni maç için üç çifte şans seçimi (Opponent, aday, hep 1X) aynı kayıt içinde, başlama saatinden önce dondurulur. Seçim eşitliğinde sınıf sırası 1, X, 2. Maç sonucu sonradan ayrı dosyaya yazılır. Spor, lig ve sağlayıcı eşleşmesi çelişkiliyse maç değerlendirme dışına çıkarılır.

İlk kontrolde dokuz futbol liginde 46, EuroLeague’de 10 ve KBL’de 11 maç donduruldu. 67 kaydın tamamının zaman damgası başlama saatinden önceydi. Ölçülebilir final sayısı sıfır. EN1 ve EN2’de ilk dosya görüntülerinden 130 ve 216 finalin iki takımı ve skorları eşleşti. Bu liglerdeki 3 ve 13 ileri dönem maçın tamamında iki taraf için de şut geçmişi mevcut. Şutlar ilk görüldükleri zaman, kaynak ve içerik özetiyle saklanır. Şut adayı önceki geriye dönük deneyde net sıfır üretmişti; bu defter şut girdilerini toplar.

Basketbolda yayımlanmış model ev sahibi olasılığı, özgün tahmin anından önce sonucu bilinen maçlardan hesaplanan lig sıklığıyla karşılaştırılır. İlk EuroLeague takvim görüntüsünde ABA ve Türkiye BSL’den 21 yerel maç var. On EuroLeague fikstürünün hiçbirinde iki takımın da son maç günü kesinleşmedi. Kulüp kupaları ve diğer ülke ligleri için kapsam hâlâ eksik. Eksik takvimde katsayı sıfıra döner. İlk fırsatta dondurulan seçimler korunur. Sonradan görülen takvim kanıtları ayrı, tarihli maç gözlemlerine gider.

## Tekrar çalıştırma

Girdi, güncel main’in ayrı ve temiz bir checkout’u olmalıdır. Araştırma dalının kökünde aşağıdaki komutları çalıştırın.

~~~powershell
$env:PYTHONPATH='src;.'
$env:PYTHONUTF8='1'
python -m scripts.round2_forward ../round2-live-input data/round2_forward ../round2-cache
python -m pytest -q
~~~

data/round2_forward/predictions maç öncesi kayıtları, finals doğrulanmış sonuçları, sources kaynak görüntülerini, calendar-observations ek takvim gözlemlerini içerir. summary.json liglere göre dondurulan ve sonuçlanan maçları, maç günü sayısını, düzelen/bozulan seçimleri ve inceleme durumlarını verir. Futbol çifte şansında eşleşmiş UTC günlerini birlikte yeniden örnekleyen aralıklar hesaplanır. Futbol 1/X/2 olasılıklarının Brier ve log loss farkları ayrıca raporlanır. Çifte şans incelemesi için lig başına en az 100 final, 20 gün ve her iki karşılaştırmada sıfırın üzerinde alt güven sınırı aranır. Basketbolda 100 final ve 20 gün ilk inceleme noktasıdır. Bu noktaya ulaşılması üretime geçiş kararı değildir.
