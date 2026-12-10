# Ajan 1 için basketbol araştırma teslimi

5 Aralık 2026. Her iki aday da önceden kaydedilen araştırma kabul koşullarını kaçırdı. Canlı karnedeki 306/441 sonuç ve 702 sonuçluk ortak teşhis örneği ileri dönem aday sınamasından ayrı tutuldu.

| Kazanan adayı | Aynı maç sayısı | Düzelen / bozulan | Referans → aday isabeti | Fark için gün bloklu %95 aralık | Log loss | Brier |
|---|---:|---:|---:|---:|---:|---:|
| EuroLeague | 1.541 | 3 / 9 | %64,37 → %63,98 | −0,83 ile 0,00 yüzde puanı | 0,61948 → 0,61979 | 0,21617 → 0,21635 |
| KBL | 1.161 | 0 / 0 | %63,31 → %63,31 | 0,00 ile 0,00 | 0,65123 → 0,65123 | 0,22957 → 0,22957 |

Kazanan adayı **team-margin-residual-logit-v1**. Önceki sezonun takım başına işaretli fark hatası 20 maçlık sıfır önseline doğru küçültüldü. Hedef sezonun başında takım düzeltmeleri ve lig katsayısı sabitlendi. EuroLeague tamamlanmış sezonlarının iki zaman yarısında da üçer net doğru kaybedildi. Bir takımı çıkarınca net fark −6 ile −4, bir takvim ayını çıkarınca −7 ile −4 arasındaydı. KBL’de tüm çıkarımlarda net fark sıfırdı. Başarısız örnek E2023_17 maçında PAM üç sayı farkla kazandı. Aday ev sahibinin olasılığını %51,41’den %48,97’ye indirdi.

5 Aralık donmuş karnesinde EuroLeague 48/82 ve KBL 26/45. EuroLeague %60–70 bandında 9/25 tuttu. Aynı bant arşivde 2022–23’ten başlayarak 65/108, 82/109, 71/110, 71/120 ve kısmi 2026–27’de 24/51 tuttu. Dolayısıyla 9/25’i tüm sezonların oranı olarak kullanamayız. 441 maçta olasılık ile skor yönünün ayrıştığı 13 örnekte doğru sayıları 7 ve 6 idi. Önceki skor yönü çalışmasında araştırma referansı ve eşitlik kuralı farklıydı. Günlük karne ev/deplasman sırasındaki en yüksek olasılığı alır, tam eşitlikte ev sahibini seçer. Önceki dinlenme, ev avantajı, logit harmanı ve sezonlar arası seçim çalışmaları depo içindeki docs/kanit/improvement altında bulunur. Bu deney tek takım düzeltmesini sınar.

Arjantin adayı **arg-lnb-asymmetric-signed-total-v1**. İlk koşudan önce asgari 100 geçmiş dış-örneklem maç ve en fazla 3 sayı ortalama genişleme belirlendi. Üretim merkezinin çevresindeki sınırlar önceki sezonun işaretli toplam hatalarının %10 ve %90 kantilleriyle hesaplandı.

| Arjantin LNB | Maç | Alt / üst taşma | Kapsama | Ortalama genişlik | Winkler |
|---|---:|---:|---:|---:|---:|
| Donmuş canlı referans | 52 | 11 / 8 | %63,46 | 39,74 | 81,28 |
| Arşiv referansı | 911 | 76 / 94 | %81,34 | 43,33 | 60,88 |
| Arşiv adayı | 911 | 86 / 88 | %80,90 | 43,13 | 61,58 |

Donmuş 52 maçta gerçekleşen toplam, tahminden ortalama 3,85 sayı düşüktü. Arşivde 429 maç ilk kalibrasyon sezonu olduğu için eski aralığı kullandı, 482 maç yeni sınırlarla ölçüldü. Ortalama genişlik 0,21 sayı azaldı. Kısmi 2026–27’de kapsama %67,82’den %65,52’ye indi. PR #105’in KBL’ye uyguladığı simetrik mutlak hata aralığından farklı olarak burada LNB toplamının iki kuyruğu ayrı ölçüldü.

## Kanıt ve yeniden üretim

Başlangıç ve son main kontrolü 6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7. Protokol 58d23f249d628f0e859dddd9aaf218cd2b77c2cf. Pakette scripts/ ve tests/ yollarını bu depo sürümünün köküne kopyalayın. Maç bazlı CSV dosyaları, denetim JSON dosyaları, sonuç tablosu, donmuş maçlar ve protokol pakette yer alır. Veri SHA-256 değerleri lig denetim dosyalarındadır. Kod ve veriler için toplu dosya özeti paketin manifestindedir.

PowerShell ile depo kökünde aşağıdaki komutları çalıştırın. Araştırma Python 3.11.9, NumPy 1.26.4, pandas 3.0.6, scikit-learn 1.9.1 ve SciPy 1.15.3 kullandı. Test komutu pytest ve depo bağımlılıklarını gerektirir.

~~~powershell
$env:PYTHONPATH='src;.'
python -m scripts.agent2_archive
python -m scripts.agent2_summary
python -m scripts.agent2_frozen
python -m pytest -q tests/test_agent2_basketball.py tests/test_live_scorecard.py tests/test_prediction_fingerprint.py
~~~

18 test geçti. Her ligde iki örnek maçta günlük tahmin ile arşiv tekrarı ev sahibi olasılığı, favori, fark, toplam ve her iki %80 aralığında 1e-8 toleransında eşleşti. EuroLeague günlük çekirdek modelini, KBL Asya modelini, Arjantin bölgesel modeli kullandı. İlk iki örneğin sayısal karşılaştırmaları lig denetim dosyalarındadır. Maç birimi basketbol, lig ve event_id birleşimidir. CSV’de p ve candidate_p aynı maç ve aynı arşiv kesimindeki ev sahibi olasılıklarıdır. Geçmiş aralık ve aday aralık sütunları lo/hi ve candidate_lo/candidate_hi. Hedef sezonların tüm 3.613 maçında eşleşme sağlandı. Eğitim için daha eski, model parametresi veya ön sezon sayısı yetersiz sezonların sayıları ve nedenleri skipped alanındadır.

Sonuçlar geriye dönük keşiftir. Arşiv tahmin anı maçın UTC gün başıdır. Maç özelliklerinde aynı günün sonuçları dışarıda bırakıldı. Geçmiş sonuçların özgün yayın saatleri eksik olduğundan bu arşiv, o gün gerçekten bilinen verilerin bağımsız kanıtı değildir. Donmuş maçların kesim öncesi gözlem sayıları da güncel arşivden geriye dönük sayılmıştır. İki aday için protokol sonrasında kaydedilmiş bağımsız ileri dönem çifti yoktur. KBL’nin 45 eski maçından ileri dönem kabul kararı çıkarılamaz. Gemini için bağlı Chrome bulunmadığından sonuçlar yerel Python koşusundan alınmıştır.
