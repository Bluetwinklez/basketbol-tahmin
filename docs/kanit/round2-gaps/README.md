## 01 · Veri eksikliği ve regresyon denetimi

5 Aralık 2026 tarihli depo kesitinde sonuç değerlendirmesini etkileyen 156 kayıt bulundu. 128 maçta doğrulanmış başlama saati eksik, 27 fikstür incelemede, bir maçta final sonuçları çelişiyor. Maç kimlikleri, tahmin dosyaları ve eldeki kaynaklar settlement-review.csv içinde bulunuyor.

Yeni özellikler için input-coverage.csv her donmuş tahmini ayrı gösterir. EuroLeague'de 92 tahminde iki takımın yarışmalar arası dinlenme farkını doğrulayacak maç öncesi kayıt bulunamadı. EN1'de 68, EN2'de 118 tahminde geçmiş isabetli şut verisi için aynı eksiklik var. Depodaki 34 futbol arşivinde taranan 14.967 satırda şut alanı bulunmadı. Bu sayılar incelenen dosyalarla sınırlı. Bu ilk envanter aday teslimlerinden önce çıkarıldı.

hata-tablosu.csv ve hata-ornekleri.csv önceki 702 maçlık keşif kümesine aittir. maclar.csv maç düzeyindeki dökümdür. tahmin-ciftleri.jsonl ve test-finalleri.jsonl iki sentetik maçın veri biçimini örnekler. Lig bazındaki ileri değerlendirme eşikleri kabul-olcutleri.md içinde yer alır.

### Yeniden üretim

Depo kökünde, proje bağımlılıklarının yüklü olduğu Python ortamında çalıştırın.

```powershell
$env:PYTHONPATH = 'src'
python -m scripts.audit_round2_gaps --output docs/kanit/round2-gaps
python -X utf8 -m pytest -q
python scripts/pin_improvement_baseline.py --verify-only
```

595 test geçti, 22 uyarı raporlandı. Beş yeni regresyon vakası, kesim anında ve sonrasında görülen veriyi, yarışmalar arası takım kimliği çakışmasını, iki modele verilen ek verinin farklı olmasını ve gece yarısı başlama anında üretilen tahmini kapsıyor. 329 sabitlenmiş dosya doğrulandı. Envanter iki çalıştırmada bayt düzeyinde aynı çıktı.

## Ajan 3 tesliminin bağımsız kontrolü

[Maç bazlı teslim #114](https://github.com/Bluetwinklez/basketbol-tahmin/pull/114) içindeki 1.304 hedef fikstürün 177’si dışlandı. Kalan 1.127 benzersiz maçın tahminleri ve ayrı final kayıtları spor, lig ve maç kimliğiyle bire bir eşleşti. ZIP ve PR’daki üç dosyanın kayıtları eşitti. İlk tercihler olasılıklardan, kazanan ve gol sınıfı final skorundan yeniden hesaplandı.

| Lig | İkisi doğru | Yalnız Opponent | Yalnız aday | İkisi yanlış | Net |
|---|---:|---:|---:|---:|---:|
| Premier League | 202 | 18 | 19 | 227 | +1 |
| Championship | 288 | 13 | 12 | 348 | −1 |
| Toplam | 490 | 31 | 31 | 575 | 0 |

İki model de 521 doğru buldu. Ortak doğru sayısı 490. 80 değişikliğin 18’inde her iki tercih de yanlıştı. 2,5 alt/üst doğrusu 591’den 585’e indi. Brier 0,25447’den 0,25495’e, log loss 0,70248’den 0,70346’ya yükseldi. İlk şut yayın zamanı doğrulanamadığı için bu iki hesap geriye dönük. Üretime geçiş desteklenmiyor. Çifte şans protokolünde yeni eşleşmiş final sayısı sıfır.

Ajan 3 protokolü 171f5fc, ölçümü b645dfc. PR #114 dalının 1b63430 sürümünde ilgili 11 test yeniden çalıştırıldı ve geçti. [Ajan 2 teslimi #113](https://github.com/Bluetwinklez/basketbol-tahmin/pull/113) ayrı taslakta bulunuyor.

## Ajan 2 tesliminin bağımsız kontrolü

[#113](https://github.com/Bluetwinklez/basketbol-tahmin/pull/113) sürümü f4ef414 incelendi. agent2-verified.csv arşivde referans ile adayı, donmuş kayıtlarda model ile maç öncesi lig sıklığını karşılaştırır. Her satır skor, ev sahibi olasılıkları ve iki tercihin isabetini içerir. Aynı EuroLeague maçı iki örneklemde yer alabilir.

| Örneklem | Maç | İkisi doğru | Yalnız model / referans | Yalnız karşılaştırılan | İkisi yanlış |
|---|---:|---:|---:|---:|---:|
| EuroLeague arşivi | 1.541 | 992 | 0 | 0 | 549 |
| EuroLeague donmuş tahminler | 82 | 33 | 15 | 10 | 24 |
| KBL donmuş tahminler | 45 | 18 | 8 | 8 | 11 |

Parquet kaynaklarındaki ev ve deplasman kimlikleri ile skorlar her satırda doğrulandı. Donmuş tahminler 01'in maç dökümündeki olasılık, kesim ve kayıt özetiyle karşılaştırıldı. Lig sıklığı, tahminin dondurulduğu anda sonucu kayda geçmiş aynı lig maçlarından yeniden hesaplandı.

EuroLeague arşivinde iki taraf için de tam takvimi kanıtlanan maç yoktu. Aday tüm maçlarda referansa döndü. İkisinde de 992/1.541 doğru (%64,37), Brier 0,21617 ve log loss 0,61948. En az %65 güven verilen 769 tahminde 564 doğru var. Kısmi yerel kayıt iki tarafta 63, tek tarafta 577, hiçbir tarafta 901 maç. İki tarafın kısmi kaydında dinlenme farkı 22 kez değişti. E2023_296, E2025_26 ve E2025_118 maçlarında yön tersine döndü. Üçünde de iki yerel kaydın yakalanma zamanı tahmin kesiminden sonraydı.

Donmuş EuroLeague tahminlerinde model 48/82, lig sıklığı 43/82. %60–70 güven bandında model 9/25, ≥%65 grubunda 33/48. KBL'de iki yöntem de 26/45, ≥%65 grubunda model 4/10. Noesis'teki “KBL teslimi — PR #105 bağımsız denetimi” farklı bir toplam sayı aralığı deneyidir.

Yeniden üretim için #113'ün f4ef414 sürümünü komşu verify-agent2 klasörüne alın. #112 kökünde şu komutu çalıştırın.

~~~sh
python scripts/verify_agent2_round2.py ../verify-agent2 docs/kanit/round2-gaps/maclar.csv docs/kanit/round2-gaps/agent2-verified.csv
~~~

#113 sürümünde takvim, canlı skor kartı ve tahmin değişimi testlerinin 44'ü geçti.

## Üç ajanın ortak kararı ve sonraki ölçüm

01'in eşleşmiş ölçümü, 02'nin takvim ve 03'ün şut adaylarından üretime alınacak bir iyileşme göstermedi. Futbol kazananında 521/1.127 her iki modelde aynı, 2,5 alt/üstte altı doğru kayıp var. Donmuş EuroLeague modelinin lig sıklığı üzerindeki beş doğruluk farkı mevcut modelin sonucudur.

1. Ajan 2 yerel lig ve kupa maçlarını iki kulüp için kaynak, ilk görülme zamanı ve takvim kapsamıyla kaydeder. İki takımın son maçı kesimden önce doğrulanabiliyorsa dinlenme adayını üretir, eksik tarafta referansa dönüşü kaydeder.
2. Ajan 3 EN1 ve EN2 şut kayıtlarının ilk gözlem zamanını ve sürümünü saklar. Sabit çifte şans protokolüyle aday, referans ve hep 1X tahminlerini maçtan önce birlikte dondurur. İlk rapor 100 yeni eşleşmiş finalde hazırlanır.
3. Ajan 1 her ligde aynı maçlarda düzelen ve bozulan seçimleri, kapsama oranını, Brier ve log loss farklarını ölçer. KBL ve EuroLeague güven bantlarını yeni maçlarda izler. Önceden kaydedilmiş kazanan kabul ölçütlerinde lig başına en az 100 eşleşmiş final ve 20 farklı UTC günü gerekir. Bu asgari örneklemden sonra belirsizlik ve kapsama eşikleri de incelenir.
