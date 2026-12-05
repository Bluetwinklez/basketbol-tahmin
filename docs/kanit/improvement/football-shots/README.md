# Ajan 3 · EN1 ve EN2 futbol araştırma teslimi

5 Aralık 2026. İsabetli şut sinyali 1.127 maçta ilk tercihi 80 kez değiştirdi. 31 yanlış düzeldi, 31 doğru bozuldu, kalan 18 değişiklikte iki seçim de yanlış kaldı. 2,5 alt/üst düzeltmesi altı doğru kaybetti. İki aday için de üretime geçişi destekleyen sonuç bulunmadı.

## Kazanan yönü ve veri kapsamı

| Lig | Aynı maç | Opponent doğru | Aday doğru | Düzeltti | Bozdu |
|---|---:|---:|---:|---:|---:|
| Premier League | 466 | 220 | 221 | 19 | 18 |
| Championship | 661 | 301 | 300 | 12 | 13 |

2025–26’da 404 → 407, kısmi 2026–27’de 117 → 114. Eşit sayıda UTC gününden oluşan iki yarıda da net sıfır. Tek ay çıkarıldığında net −4 ile +4 arasında değişti. Premier League çıkarıldığında −1, Championship çıkarıldığında +1. Tek maçta asgari iki takım geçmişi sağlanamadı ve referans aynen kullanıldı.

18 Ekim 2025 Brighton–Newcastle maçında küçültülmüş şut farkı +0,8125 oldu. Ev sahibi olasılığı %36,32’den %40,79’a çıkınca aday Brighton’ı seçti ve doğru bildi. 17 Ağustos 2025 Nottingham Forest–Brentford maçında −0,50 sinyali ev sahibi olasılığını %39,60’tan %36,86’ya indirdi. Aday Brentford’a döndü, Forest kazandı. İki maçta da beraberlik olasılığı korundu.

PR #109’un seçtiği iki değerlendirme sezonunun iki liginde 1.304 hedef fikstür vardı. 20 doğrulanmamış kayıt ve geçmişi yetersiz veya eski takımlar içeren 157 maç referans üretiminde dışlandı. Her neden fixtures.jsonl içinde. Kalan 1.127 maç için aynı anahtarla bir tahmin ve bir final var. 2024–25 yalnız katsayı eğitimi için kullanıldı.

Football-Data.co.uk sezon dosyaları HST ve AST ile ev ve deplasman isabetli şutlarını bildiriyor. Doğrudan indirme zaman aşımına uğradığı için 5 Aralık 14.20 UTC tarihli sabit GitHub aynası kullanıldı. EN1’de dört sezonun 380, 380, 380 ve 130, EN2’de 552, 552, 552 ve 216 kaydı lig, tarih, iki takım ve final skoru ile eşleşti. Bu 3.142 maçta eksik şut çifti veya çözülemeyen takım kimliği yok. İlk şut yayınının zamanı bilinmiyor. Sonradan düzeltilmiş olabilecek bu kopyadan yapılan çalışma geriye dönüktür. İlk eşlemede AFC Bournemouth adındaki önek yüzünden maçlar düşüyordu. Kanonik ad eşleşmesi düzeltildi ve aynı protokol yeniden çalıştırıldı. Gelecek ölçümde ham kaynak, ilk gözlem zamanı ve hash birlikte saklanmalı, her tahmin yalnız kesimden önce yakalanmış sürümü kullanmalı.

Depo geçmişinde araştırma betikleri ve model kaynaklarında HST, isabetli şut ve shots on target araması önceki aynı deneyi göstermedi. #109 beraberlik düzeltmesi 3.716 maçta ilk tercih için net sıfır üretmişti. Önceki refit-cadence, opponent-half-life, promoted-prior ve data-ablation çalışmaları sırasıyla eğitim sıklığı, zaman ağırlığı, yükselen kulüp önseli ve veri kapsamını sınadı. Bu teslim #109’un günlük tahmin tarihi ve aylık Opponent eğitim kesimini kullandı.

## Donmuş ilk tercihler

Canlı ilk tercih 140/261. Ev favorisi 91/170, deplasman favorisi 49/91. 63 beraberlikte ilk tercih X olmadı. Kalan 58 hata ters takım yönüydü. Poisson dönemi 48/87, Opponent dönemi 92/174. EN1’de Poisson 4/9 ve Opponent 15/30; EN2’de 15/28 ve 18/37. İki ligdeki 104 donmuş maçın tamamı 2026–27 sezonunda ve 72–168 saat ufkunda. Bu örnekte ufuklar veya sezonlar arası fark ölçülemiyor. EN2’de Blackburn, Stoke ve West Ham maçlarında üçer ters yön hatası görüldü. Takım tabloları aynı maçı her iki takımın satırında içerir.

İki ligde Opponent ile verilen 67 donmuş kaydın 12’si ters yön hatasıydı. Ayrı geriye dönük hesap bunların ikisini düzeltti, doğru tercihlerden hiçbirini bozmadı. Diğer 46 ters yön hatası başka liglere veya Poisson sürümüne ait. İlk kayıtta şut adayı yoktu. counterfactual-diagnostic.jsonl dosyasındaki hesap ileri dönem doğrulaması sayılmıyor.

## Gol beklentisi ve 2,5 alt/üst

Canlı model 135/261, o anda bilinen lig çoğunluğu 147/261. Model 179 üst seçti ve 149 maç üst bitti. Gol beklentisi bantları, modelin neden her ligde aynı yönde düzeltilmemesi gerektiğini gösteriyor.

| Beklenen gol bandı | Maç | Beklenen / gerçek ortalama | Gerçek varyans | Beklenen / gerçek üst |
|---|---:|---:|---:|---:|
| 2 altı | 1 | 1,98 / 9,00 | 0,00 | %31,8 / %100 |
| 2–2,5 | 44 | 2,38 / 2,50 | 1,66 | %42,4 / %50,0 |
| 2,5–3 | 111 | 2,74 / 2,74 | 2,63 | %51,6 / %53,2 |
| 3 ve üstü | 105 | 3,39 / 3,42 | 3,50 | %65,4 / %63,8 |

En yüksek bantta EN1’in 10 maçında %61,7 beklenirken %70 üst gerçekleşti. EN2’nin 17 maçında %63,0 beklenirken %35,3 üst gerçekleşti. Bu iki grupta gözlenen toplam gol varyansı sırasıyla 1,00 ve 4,41. Bant içindeki beklentiler de değiştiği için varyans karşılaştırması tek başına bir dağılım kusuru kanıtlamıyor.

| Arşivde 1.127 maç | Doğru | İsabet | Brier | Log loss | Üst / alt seçimi | İlk / ikinci yarı doğru |
|---|---:|---:|---:|---:|---:|---:|
| Opponent | 591 | %52,44 | 0,25447 | 0,70248 | 558 / 569 | 322 / 269 |
| Lig düzeltmesi | 585 | %51,91 | 0,25495 | 0,70346 | 530 / 597 | 318 / 267 |
| Geçmiş lig çoğunluğu | 571 | %50,67 | 0,25009 | 0,69332 | 466 / 661 | 308 / 263 |

İlk yarı 604, ikinci yarı 523 maç. Lig düzeltmesi EN1’de 8 doğru kaybetti, EN2’de 2 doğru kazandı. Çoğunluk kuralı en düşük Brier ve log loss’u verdi. Tüm eşikler ve her iki yarının olasılık ölçümleri summary.json içinde.

## Çifte şans

#109 arşivindeki eşleşmiş 3.716 maçta referans 2.852, aday 2.885, hep 1X kuralı 2.540 doğru verdi. Aday 144 yanlışı düzeltti ve 111 doğruyu bozdu. 1X / 12 / X2 için referansın seçim adetleri 1.053 / 2.362 / 301, doğru adetleri 888 / 1.706 / 258. Adayda seçim adetleri 1.410 / 1.879 / 427, doğru adetleri 1.163 / 1.367 / 355. Yeni kayıt protokolü dc109-forward-v1, katsayıları ve dönüşümü double-chance.json içinde. Henüz bağımsız ileri dönem çifti yok. İlk rapor 100 yeni eşleşmiş finalde.

## Yeniden üretim ve dosyalar

Başlangıç main 6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7, protokol 171f5fc, ölçüm kodu ve veri çıktıları b645dfcfd713d2758bbf1437349f630b3fe5dfca. Yerel dal codex/agent3-football-shots. Paket içindeki kodu ve docs klasörünü başlangıç sürümündeki depoya açın. Komutlar depo kökünde, Python ve repo bağımlılıklarıyla çalışır.

~~~powershell
git fetch origin refs/pull/109/head
git worktree add --detach ../agent3-pr109 5355dcc65ff0027f7ff44f95d0c40c6b6a2d6d3b
$env:PYTHONPATH='src;.'
python -m scripts.agent3_shots
python -m scripts.agent3_report
python -m scripts.agent3_dc
python -m pytest -q tests/test_agent3_shots.py tests/test_live_scorecard.py
~~~

11 test geçti. fixtures.jsonl hedef ve dışlamaları, predictions.jsonl aynı kesimdeki olasılıkları ve politika kimliklerini, finals.jsonl sonradan bağlanan sonuç ve kaynağı içerir. Arşivde ilk tercih 1,X,2 sırasındaki ilk maksimumdur. Canlı kayıtlarda o günkü seçim ayrıca saklandı. live-diagnostic.jsonl içinde prior takım başına geçmiş sayısı, gap ilk iki olasılık farkı, model ve code o günkü model ve kod sürümü, post_h/post_a/post_y sonuçtan sonra öğrenilen alanlardır. inputs.json girdi dosyalarının SHA-256 değerlerini; source-coverage.jsonl sezon bazında kaynak tanımını, sabit indirme adresini, hash ve eksikleri verir. İki adayın ayrı kimlikleri sot-direction-v1 ve over25-league-shrink-v1.
