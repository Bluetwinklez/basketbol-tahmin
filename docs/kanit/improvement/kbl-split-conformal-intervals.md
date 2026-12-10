# KBL %80 Skor Aralığı Deneyi (Split-Conformal vs. Üretim Normal Aralığı)

## 1. Özet ve Karar

- **Karar:** **`bulgu_kararsiz`** — Önceden kaydedilmiş KBL araştırma geçiş eşiği geçilmedi; üretim aralığı değiştirilmedi.
- **Neden:**
  1. **Toplam sayı aralığı daralmadı (`narrower_total_width = False`):** Üretimdeki tek önceki sezon normal aralığı (`± Z80 × σ`) tamamlanmış 2024–26 sezonlarında `%75.8` ile eksik kapsama gösterdiği için split-conformal adayı nominal `%80` kapsamayı (`%80.3`) yakalamak adına toplam aralığını **daraltmak yerine `+3.47` sayı genişletti** (`40.83 → 44.30`).
  2. **Winkler aralık skoru farkı istatistiksel olarak anlamlı değil (`winkler_ci95_upper_lt_zero = False`):** Nokta tahminleri her sezonda hafif iyileşse de (`2024–26`: `Δ = −0.215`, %95 gün bloklu aralık `[−0.761, +0.335]`; `2024–27`: `Δ = −0.188`, `[−0.670, +0.276]`) tüm tam sezon güven aralıkları sıfırı kesmektedir.
  3. **Kısmi `2026–27` örneklem eşiği:** `77` maç / `48` UTC günü ile `min_matched_finals = 100` eşiğine henüz ulaşılmadı (**23 maç daha gerekli**).
  4. **Marj aralığı (ayrı bulgu):** Split-conformal, marj aralığını `−2.82` sayı daralttı (`33.88 → 31.06`, kapsama `%82.5 → %79.9`) ve Winkler skorunu hafifçe iyileştirdi (`Δ = −0.169`, `[−0.628, +0.288]`), ancak yine %95 gün bloklu aralık sıfırı kesmektedir.

---

## 2. Üretim Referansı, Protokol ve Veri Sınırları

- **Ortak başlangıç SHA'sı:** `2a9a11c906d5fb9d05876927de1b591f35f2aafe` (`origin/main` ile birebir aynı)
- **Görev dalı:** `gemini/kbl-interval-research`
- **Sabit protokol (sonuçlardan önce commit edildi):** `docs/kanit/improvement/kbl_interval_protocol.json` (commit `9924c99`)
- **Üretim yolu:** `bbtahmin.tahmin._tahmin_et` → `bbtahmin.asia_model.predict` → `bbtahmin.asia_model.fit_fold(..., select=True)`.
  - Model seçimi önceki sezonun ikinci yarısındaki en düşük log loss'a göre yapılır (`2024-25`: `score`, `2025-26`: `ensemble`, `2026-27`: `elo`).
  - Mevcut üretim aralığı: toplam için `[max(0, total - Z80*σ_t), total + Z80*σ_t]`, marj için `[margin - Z80*σ_m, margin + Z80*σ_m]`.
  - Canlı karne öncelik kesiti (`2a9a11c`, 38 KBL maçı): `%80` toplam aralığında `%81.6` kapsama, ortalama `43.85` sayı genişlik.
- **Tek değişken kuralı:** İki tarafta `probabilities` (`[home, away]`), `selected`, `expected_home`, `expected_away`, `margin` ve `total` birebir aynı tutuldu (`assert_centers_and_probs_identical` ile doğrulandı); yalnız `total_interval_80` ve `margin_interval_80` değişti.
- **Aday kalibrasyonu:** Hedef sezondan kesin önce tamamlanmış tüm OOS sezonlarından (`2019-20`’den itibaren genişleyen pencere, `event_id` tekilleştirilmiş, hedef UTC günü dışarıda) mutlak artıklar üzerinde 1-tabanlı `k = ceil((n + 1) * 0.8)` sıra istatistiği (`alpha = 0.20`, `min_calibration_games = 50`). Uç nokta eşitliği kapsanır (`lower <= y <= upper`).
- **Arşiv denetimi (`data/asia/KBL.parquet`):** `2.594` satır, `0` hükmen/pozitif olmayan/beraberlik/eksik satır; final skorları uzatma dahildir (`uzatma` sütunu arşivde ayrı yer almaz).
- **Kısıtlar (`exploratory_retrospective`):** `2024-25` ve `2025-26` daha önce depoda incelenmiş sezonlardır. Kesimler varsayımsal UTC gün başlangıcıdır (`cutoff_kind = hypothetical_archive`, `lead_days = 0`); gerçek tarihsel yayın saatleri doğrulanmamıştır.

---

## 3. Sonuçlar (`aday − referans`, `alpha = 0.20`)

Tüm hedef sezonlarda kalibrasyon havuzu yeterli olduğu için (`pool_n = 1.292 / 1.560 / 1.830`, `fallback = 0`) **birincil tablo (tüm çiftler, fallback dahil)** ile **ikincil tablo (yalnız aday aralığı üretilenler)** birebir aynıdır (`dışlanan = 0`).

### Toplam Sayı `%80` Aralığı (Birincil Metrik)

| Dönem | Maç / Gün | MAE | Kapsama (Ref → Aday) | Alt / Üst Kaçırma (Ref → Aday) | Genişlik (Ref → Aday, Δ) | Winkler (Ref → Aday) | Winkler Δ (%95 Gün Bloklu CI) |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| **2024–25** (tümü) | 268 / 139 | 13.52 | %76.1 → %78.4 | %22.8/%1.1 → %20.5/%1.1 | 42.27 → 44.17 (+1.90) | 62.219 → 61.958 | −0.261 [−0.733, +0.179] |
| ↳ erken / geç yarı | 130 / 138 | 13.83 / 13.23 | %74.6→%76.9 / %77.5→%79.7 | — | +1.90 / +1.90 | — | −0.471 / −0.064 |
| **2025–26** (tümü) | 270 / 154 | 13.59 | %75.6 → %82.2 | %10.0/%14.4 → %7.0/%10.7 | 39.40 → 44.44 (+5.04) | 59.409 → 59.241 | −0.168 [−1.165, +0.884] |
| ↳ erken / geç yarı | 134 / 136 | 13.58 / 13.60 | %74.6→%82.1 / %76.5→%82.4 | — | +5.04 / +5.04 | — | −0.258 / −0.080 |
| **2024–26 tamamlanan** | **538 / 293** | **13.56** | **%75.8 → %80.3** | %16.4/%7.8 → %13.8/%5.9 | **40.83 → 44.30 (+3.47)** | **60.809 → 60.594** | **−0.215 [−0.761, +0.335]** |
| **2026–27 kısmi** | 77 / 48 | 13.25 | %79.2 → %79.2 | %2.6/%18.2 → %2.6/%18.2 | 43.99 → 44.13 (+0.14) | 60.597 → 60.592 | −0.005 [−0.067, +0.054] |
| **2024–27 toplam** | 615 / 341 | 13.52 | %76.3 → %80.2 | %14.6/%9.1 → %12.4/%7.5 | 41.22 → 44.28 (+3.06) | 60.782 → 60.594 | −0.188 [−0.670, +0.276] |

### Skor Farkı (Marj) `%80` Aralığı (Ayrı Rapor)

| Dönem | Maç / Gün | MAE | Kapsama (Ref → Aday) | Alt / Üst Kaçırma (Ref → Aday) | Genişlik (Ref → Aday, Δ) | Winkler (Ref → Aday) | Winkler Δ (%95 Gün Bloklu CI) |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| **2024–25** (tümü) | 268 / 139 | 9.97 | %81.3 → %78.4 | %10.8/%7.8 → %11.9/%9.7 | 34.27 → 30.93 (−3.34) | 48.676 → 48.684 | +0.007 [−0.758, +0.753] |
| **2025–26** (tümü) | 270 / 154 | 9.51 | %83.7 → %81.5 | %7.4/%8.9 → %8.1/%10.4 | 33.49 → 31.19 (−2.30) | 45.197 → 44.853 | −0.345 [−0.827, +0.175] |
| **2024–26 tamamlanan** | **538 / 293** | **9.74** | **%82.5 → %79.9** | %9.1/%8.4 → %10.0/%10.0 | **33.88 → 31.06 (−2.82)** | **46.930 → 46.761** | **−0.169 [−0.628, +0.288]** |
| **2026–27 kısmi** | 77 / 48 | 8.55 | %87.0 → %87.0 | %3.9/%9.1 → %3.9/%9.1 | 31.80 → 30.93 (−0.87) | 42.747 → 42.441 | −0.306 [−0.615, +0.012] |
| **2024–27 toplam** | 615 / 341 | 9.59 | %83.1 → %80.8 | %8.5/%8.5 → %9.3/%9.9 | 33.62 → 31.04 (−2.58) | 46.407 → 46.220 | −0.186 [−0.578, +0.223] |

---

## 4. Tekrarlama ve Ortak Doğrulayıcı Komutları

```bash
python -m scripts.evaluate_kbl_intervals \
  --output .runtime/kbl_intervals/summary.json \
  --predictions .runtime/kbl_intervals/predictions.jsonl \
  --finals .runtime/kbl_intervals/finals.jsonl

python -m scripts.verify_forecast_exchange \
  --predictions .runtime/kbl_intervals/predictions.jsonl \
  --finals .runtime/kbl_intervals/finals.jsonl \
  --require-finals \
  --output .runtime/kbl_intervals/exchange_audit.json
```

Yerel JSONL çıktıları (commit'e eklenmedi, yeniden çalıştırmada birebir aynı SHA-256 doğrulandı):
- `.runtime/kbl_intervals/predictions.jsonl` — `1.230` satır, SHA-256 `e456228be1b25b0ccda10b748478f1627b30aabdd688dd58b7249fcd7ea77a57`
- `.runtime/kbl_intervals/finals.jsonl` — `615` satır, SHA-256 `b041c14d8b84178aeece12f9531ff2f7bcc2493a4e3d5e60aa2e89e50c44e8dd`
- Ortak doğrulayıcı sonucu: `forecast-exchange-audit-v1`, `paired_fixtures = 615`, `matched_finals = 615`, `unused_finals = 0`.
