# Ajan 3 futbol deneyinin sonuçları

5 Aralık 2026. Dokuz ligde mevcut Opponent modeliyle karşılaştırılan beraberlik adayı, 3.716 farklı arşiv maçında net ek doğru üretmedi. İki dönemin araştırma ölçütlerini geçen lig sayısı sıfır. Üretimde mevcut modelin sürdürülmesi önerilir.

| Arşiv dönemi | Maç | Opponent doğru | Aday doğru | Düzeltti / bozdu | Log loss farkı ve gün bloklu %95 aralık |
|---|---:|---:|---:|---:|---:|
| 2025–26 | 2.832 | 1.443 | 1.443 | 1 / 1 | −0,001112 [−0,002518; +0,000194] |
| 2026–27, kısmi | 884 | 479 | 479 | 0 / 0 | −0,000057 [−0,003346; +0,002830] |

Bu tablo, sonuçların geçmişte hangi anlarda yayımlandığı bilinmeyen bir arşiv tekrarına dayanır. Ayrı canlı tanı örnekleminde 261 yayınlanmış tahmin bulunur. Poisson 48/87 ve Opponent 92/174 ilk tercih bildi. Çifte şans 203/261, tam skor 36/261, 2,5 alt/üst 135/261 ve karşılıklı gol 145/261 olarak ölçüldü.

## Tekrar üretim

Veri tabanı `6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7`, protokol commit’i `c651414`, araştırma kodu `43cb296`. Kurulu repo bağımlılıkları ve Python 3.12 ile bu veri sürümünü içeren dalda, repo kökünden çalıştırın. `RUN` yeni bir çıktı klasörü olmalı.

```sh
python -m scripts.pooled_draw_inputs RUN
python -m scripts.evaluate_pooled_goal_gap RUN
python -m scripts.audit_pooled_draw_ledger RUN
python -m scripts.verify_forecast_exchange --predictions RUN/predictions.jsonl --finals RUN/finals.jsonl --require-finals --output RUN/exchange-audit.json
```

Maç bazlı tahminler ve finaller ayrı gzip dosyalarındadır. Bunları açarak son komutu bağımsız çalıştırabilirsiniz. Doğrulayıcı açılmış iki JSONL dosyasının SHA-256 değerlerini raporlar. [Sabit protokol](../pooled-draw-goals-protocol.md) · [Eşleşme ve hash sonuçları](exchange-audit.json) · [Lig ve dönem ölçümleri](archive-summary.json) · [Canlı kayıtların denetimi](live-audit.json)
