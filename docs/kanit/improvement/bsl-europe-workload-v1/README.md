# BSL araştırması: Avrupa maç yükü

Yerel maç verisini kullanan iki eş lojistik model, yalnızca bir ek
özellikle karşılaştırıldı: ev ve deplasman ekibinin önceki yedi
gündeki tamamlanmış EuroLeague/EuroCup maç sayısı farkı. Mevcut üretim
modeli bu deneyin referansı değildir; karşılaştırma bu tek özelliği
yalıtmak için aynı basit model ve aynı maçlarla yapıldı.

| Test sezonu | Maç | Doğruluk | Brier (düşük iyi) | Log Loss (düşük iyi) |
|---|---:|---:|---:|---:|
| 2024–25 | 264 | %67,05 → %68,94 | 0,2091 → 0,2066 | 0,6038 → 0,6087 |
| 2025–26 | 261 | %73,56 → %73,18 | 0,1891 → 0,1870 | 0,5637 → 0,5615 |
| BSL toplam | 525 | %70,29 → %71,05 | 0,1991 → 0,1968 | 0,5839 → 0,5852 |

Dört ek doğru tahmin var; ancak Log Loss toplamda kötüleşti ve üç
toplam ölçütün de eşleştirilmiş %95 aralığı sıfırı içeriyor. Rakiplerin
yükünün farklı olduğu 187 maçta da Log Loss 0,5324 → 0,5356 oldu.
Sonuç canlı başarı değildir ve yayındaki modeli değiştirmek için yeterli değildir.

## Sınırlar ve tekrar

- İlk testte eğitim 2023–24, ikinci testte 2023–24 ve 2024–25 ile sınırlı.
  Her maçın yerel özellikleri o UTC gününden önceki sonuçlardan oluşur.
  Model/ölçekleme gelecekteki sezonu görmez. Aynı günün maçları aralık
  hesabında blok olarak örneklenir; ardışık gün bağımlılığı modellenmez.
- BSL arşivi gün hassasiyetindedir. Maç günü 00.00 UTC'den en az
  altı saat önce başlamış ve yedi günlük pencereye giren Avrupa maçları
  sayılır. Bu tampon, geçmiş yayın anının birebir kanıtı değildir.
  İleri tarihteki program, gerçek bitiş saati, seyahat ve kadro verisi kullanılmaz.
- FIBA BCL/FEC ve diğer turnuvalar dahil değil. Sıfır, bu iki yayında
  eşleşen maç gözlenmediği anlamına gelir; takımın dinlendiği anlamına gelmez.
- Brier, ev sahibi galibiyet olasılığı için ikili ortalama kare hatadır.
  Bu yüzden başka çalışmalardaki iki sınıf toplamıyla doğrudan kıyaslanmaz.
- [Kaynak ve eşleştirilmiş kayıtlar](europe-games.json),
  [ölçümler ve giriş özetleri](metrics.json). Hesaplama Python 3.12,
  numpy 2.2.6, pandas 2.2.3, scipy 1.15.3 ve scikit-learn 1.9.1 ile yapıldı.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.evaluate_bsl_europe_workload
PYTHONPATH=src python -m pytest -q tests/test_bsl_europe_workload.py tests/test_leakage.py tests/test_experiment_metrics.py
```
