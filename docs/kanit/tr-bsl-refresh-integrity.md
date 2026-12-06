# Türkiye BSL kaynak yenilemesi

Fikstür ve puan tablosu birlikte doğrulanır. HTTP 200 tek başına başarı
değildir: eksik sayfa verisi, boş fikstür, çelişkili takım listesi veya
eksik sonuç alanı geçerli bir yenilemeyi temsil etmez. Bu durumda son
geçerli arşiv, fikstür, takım kataloğu, puan tablosu ve fikstür kimlikleri
yerinde kalır. Günlük çalışmanın kaynak raporu başarısızlığı gösterir;
nakliye/HTTP sorunu ile yayıncının veri biçimindeki sorun ayrı işaretlenir.
Bozuk yerel kimlik dosyası kaynak kesintisi olarak gösterilmez.

Başarılı yenilemede `data/competitions/TR_BSL_standings.json` genel, ev
ve deplasman tablolarının normalleştirilmiş kopyasını, turu ve yakalama
zamanını taşır. Girdiler doğrulanmadan hiçbir güncel dosya yayımlanmaz.
Her dosya ayrı atomik olarak değiştirilir; bu işlem çok dosyalı bir
disk işlemi değildir. BeIN fikstürü o anda yayımlanan haftayı gösterir,
tüm sezonu değil. Puan tablosundaki eski sonuçlar gün hassasiyetindedir;
kesin başlangıç saati uydurulmaz.

Doğrulama, depo kökünde:
```sh
python -m pytest -q tests/test_turkey_refresh.py tests/test_domestic.py tests/test_archive_integrity.py tests/test_daily.py tests/test_daily_e2e.py
```

6 Aralık 2026 22:50 UTC, arşivin izole kopyasına canlı `daily.refresh`:
8 fikstür satırı (1 ileri tarihli), 10. hafta tablosunda 16 takım ve
4.131 arşiv maçı. Kaynak hatası yoktu. Kesin saatle eşleştirilmiş
final bulunmadı; bu, o hafta oynanmış maç yok anlamına gelmez.
