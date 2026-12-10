# EuroLeague kulüplerinin yerel maçları ve dinlenme farkı

**Karar: ek takvim kanıtı gerekli.** Beş sezonda 1.541 EuroLeague maçı eşleştirildi. İki takımın da önceki son maçını doğrulayacak kapsam hiçbir maçta sağlanamadı. Bu nedenle katsayı öğrenilemedi. Protokolün geri dönüş kuralıyla referans ve aday aynı 992 maçı bildi (1.541 maç, log loss 0,61948 ve Brier 0,21617). Değişen ilk tercih, düzeltilen ve bozulan maç sayıları sıfır. %65 ve üzerindeki 769 maçta 564 doğru var. Takım veya ay çıkarıldığında net fark yine sıfır.

| Sezon | Maç | İki tarafta kısmi yerel kayıt | Dinlenme farkı değişti | Avantaj taraf değiştirdi | %60–70 bandında doğru / maç |
|---|---:|---:|---:|---:|---:|
| 2022-23 | 328 | 12 | 6 | 0 | 65/108 |
| 2023-24 | 331 | 12 | 2 | 1 | 82/109 |
| 2024-25 | 330 | 12 | 4 | 0 | 71/110 |
| 2025-26 | 402 | 19 | 6 | 2 | 71/120 |
| 2026-27 | 150 | 8 | 4 | 0 | 24/51 |

70 tarihli ABA ve Türkiye BSL veri sürümü, takım kimlik eşlemeleri ve Sırbistan kupası kayıtları incelendi. Yerel maç iki tarafta 63, tek tarafta 577 maçta gözlendi; 901 maçta iki tarafta da kayıt bulunmadı. İki tarafın da yerel kaydı olan 63 maçta kısmi takvim farkı 22 kez değiştirdi. Üç yön değişiminin yerel sonuçları sonradan kayda girdi. Bunlar geriye dönük tanıdır.

| Maç | Yalnız EuroLeague (ev eksi deplasman, gün) | Gözlenen yerel maçlarla gün aralığı |
|---|---:|---:|
| E2023_296 · ULK–IST | -1 | 3 … 4 |
| E2025_26 · PAR–IST | 1 | -2 … -1 |
| E2025_118 · PAR–ULK | -1 | 1 … 2 |

E2026_111 için Dubai'nin 9 Kasım ABA maçı 10 Kasım 15.10 UTC'de kayda geçmişti. Tahmin kesiminde bilinen bu maç, yalnız EuroLeague geçmişiyle 5 gün görünen süreyi en çok 2 güne indiriyordu. Her iki taraf için de daha yeni bir yerel maç biliniyordu. İki kulübün tam takvimi eksikti. Bu nedenle bu maçtan bir kazanan düzeltmesi türetilmedi.

## Donmuş ilk tercihlerin kontrolü

EuroLeague modeli 48/82, tahmin anında bilinen lig sıklığı 43/82. Modelin tek başına doğru bildiği 15, lig sıklığının tek başına bildiği 10 maç var. %60–70 bandı 9/25, %65 ve üstü 33/48. Arşiv tekrarı 82 maçın birinde ilk tercihi değiştirdi; en büyük ev sahibi olasılık sapması 9,29 yüzde puanı. Bu nedenle arşiv ölçümünü donmuş tahminler üzerinden elde edilen artış olarak yorumlamıyoruz.

KBL model ve lig sıklığı 26/45. İkisi de 18 maçı bildi, 11 maçı kaçırdı. Sekiz maçı yalnız model, sekizini yalnız lig sıklığı bildi. %65 ve üzerindeki seçimlerde model 4/10 yaptı.

Aşağıdaki donmuş kayıtlarda olasılık ve beklenen fark maç öncesine, son fark değerlendirmeye aittir. Ev/deplasman kimliği, tarafsız saha, uzatma, iki tarafın önceki maç tarihleri ve kaynak sorunları frozen-diagnostics dosyasında yer alır.

| Lig / maç | Ev–deplasman | P(ev) | Beklenen fark | Maça kalan saat | Son fark |
|---|---|---:|---:|---:|---:|
| KBL_S49G01N48 | 고양 소노 스카이거너스–수원 KT 소닉붐 | 0.691 | 6.0 | 160.9 | -7 |
| KBL_S49G01N68 | 창원 LG 세이커스–울산 현대모비스 피버스 | 0.735 | 6.5 | 159.5 | -1 |
| E2026_141 | Hapoel IBI Tel Aviv–Armani Olimpia Milan | 0.724 | 6.9 | 168.0 | -9 |
| KBL_S49G01N83 | 창원 LG 세이커스–대구 한국가스공사 페가수스 | 0.682 | 1.7 | 157.2 | -15 |
| E2026_72 | Dubai Basketball–Paris Basketball | 0.765 | 8.4 | 26.8 | -6 |
| KBL_S49G01N53 | 서울 SK 나이츠–대구 한국가스공사 페가수스 | 0.708 | 7.5 | 164.6 | -6 |
| KBL_S49G01N46 | 안양 정관장 레드부스터스–수원 KT 소닉붐 | 0.720 | 5.5 | 136.9 | -2 |
| E2026_131 | Crvena Zvezda Meridianbet Belgrade–Virtus Bologna | 0.825 | 10.8 | 146.0 | -24 |
| E2026_100 | Olympiacos Piraeus–Crvena Zvezda Meridianbet Belgrade | 0.748 | 7.8 | 150.3 | -5 |
| E2026_70 | Olympiacos Piraeus–Fenerbahce Tarfin Istanbul | 0.782 | 9.1 | 20.7 | -3 |

## Ajan 1 için teslim ve yeniden üretim

Politika el-cross-calendar-rest-v1, main 6473e84, ön kayıt 28ed710, araştırma kodu c8c2152. #110 referansı 90d791a, #111 bağımsız değerlendiricisi 20fb848. İlk 702 sonuç keşif içindir. Orijinal kaynak yayın saati bilinmeyen arşiv girdilerine tahmini yayın saati atanmadı.

predictions ve finals dosyaları Ajan 1 için ayrı teslim edildi. missing-calendar dosyasında takım, sezon, sağlayıcı ve aranacak alanlar her maç ve taraf için kayıtlı. source-facts dosyasında maç zamanı hassasiyeti, kimlik, kaynak URL'si ve yakalama zamanı bulunur. history-files kaynak sürümlerini ve veri hash’lerini, summary model girdilerinin hash’lerini içerir. exchange-audit ve agent1-audit aynı 1.541 maç ile 1.541 finali kullandı; kullanılmayan final sayısı sıfır. İki ayrı koşunun dokuz çıktısı bayt düzeyinde aynıydı. 44 hedefli test geçti.

Repo kökünde kurulu proje bağımlılıklarıyla, girdileri yeniden toplamak için aşağıdaki PowerShell komutlarını çalıştırın. PR worktree klasörleri bu örnekte repo klasörüyle aynı üst dizindedir. GitHub CLI kaynak commit geçmişini okur.

~~~powershell
git fetch origin refs/pull/110/head refs/pull/111/head
git worktree add --detach ../input110 90d791aa01238c97519177dbcc66b54d6e33fd5e
git worktree add --detach ../input111 20fb848a46a7949a1d846692cc50dffb24d32b35
$env:PYTHONPATH='src'
python -m scripts.calendar_rest_sources ../b2-inputs
python -m scripts.euroleague_calendar_rest ../b2-inputs ../input110/docs/kanit/improvement/agent2-basketball ../b2-results
python -m pytest -q tests/test_euroleague_calendar_rest.py tests/test_live_scorecard.py tests/test_forecast_exchange.py
$env:PYTHONPATH=(Resolve-Path ../input111/src).Path
python -m scripts.verify_forecast_exchange --predictions ../b2-results/predictions.jsonl --finals ../b2-results/finals.jsonl --require-finals --output ../b2-results/exchange-audit.json
python ../input111/scripts/evaluate_forecast_delivery.py --predictions ../b2-results/predictions.jsonl --finals ../b2-results/finals.jsonl --as-of 2026-12-05T19:23:27Z --policy docs/kanit/improvement/euroleague-calendar/policy.json --baseline docs/kanit/live_scorecard/scorecard.json --output ../b2-results/agent1-audit.json
~~~
