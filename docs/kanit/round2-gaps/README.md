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
