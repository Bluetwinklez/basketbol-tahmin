## 01 · Veri eksikliği ve regresyon denetimi

5 Aralık 2026 tarihli depo kesitinde sonuç değerlendirmesini etkileyen 156 kayıt bulundu. 128 maçta doğrulanmış başlama saati eksik, 27 fikstür incelemede, bir maçta final sonuçları çelişiyor. Maç kimlikleri, tahmin dosyaları ve eldeki kaynaklar settlement-review.csv içinde bulunuyor.

Yeni özellikler için input-coverage.csv her donmuş tahmini ayrı gösterir. EuroLeague'de 92 tahminde iki takımın yarışmalar arası dinlenme farkını doğrulayacak maç öncesi kayıt bulunamadı. EN1'de 68, EN2'de 118 tahminde geçmiş isabetli şut verisi için aynı eksiklik var. Depodaki 34 futbol arşivinde taranan 14.967 satırda şut alanı bulunmadı. Bu sayılar incelenen dosyalarla sınırlı. Adayların isabet değişimi için 02 ve 03 teslimleri gerekiyor.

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
