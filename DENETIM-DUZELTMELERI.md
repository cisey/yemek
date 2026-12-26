# Lezzet Atlası — Bağımsız denetim düzeltmeleri
Kaynak veriler, kimlikler, kullanıcı favorileri ve yayın ayarları değiştirilmedi. Gerçek koordinat/GPS, Google sorgusu veya yeni dış veri kullanılmadı.

| Bulgu | Durum |
|---|---|
| Y01 | Önceki P1 PR #2: tek Pages iş akışı, ana dal dışında yayın yok. |
| Y02 | Açık kaynak incelemesi: 1.990 üyelik çelişkisi, bunlar 1.990 ayrı hatalı veya mükerrer işletme demek değildir. 1.343 çok ilçeli ve 7 çok illi grup çakışabilir. Doğru atamalar kanıtlanmadığı için hiçbir veri taşınmadı veya silinmedi. |
| Y03 | Önceki P1 PR #2 geçersiz puanları maskeledi; filtre yenilemesinde de geçersiz puanlar ağırlık hesabına katılmaz. |
| Y04 | Dış içeriklerin yeniden yayımlama izinleri doğrulanmadı; MIT yalnız özgün kodu kapsar. Yeni Google verisi eklenmedi. |
| Y05 | Metin araması kategori filtresini atlamaz; sonuç ve etkin sekme sayısı aynı filtrelerden oluşur. |
| Y06 | Yakınlık sıralamasında yalnız bir GPS isteği; reddedilme/zaman aşımında önceki sıralama. |
| Y07 | Yakınımda → ilçe haritası doğrudan gider; harita GPS konumunu URL bağlantısına yazmaz. Eski koordinat bağlantısı okunur ve adres temizlenir. |
| Y08 | Başarısız rehber isteği önbellekte tutulmaz, eksik liste uyarısı ve yeniden dene seçeneği; gecikmiş yanıt yeni konumu değiştirmez. |
| Y09 | Haritalar dosya adını tahmin etmek yerine kaynak rehber kimlik dizinini kullanır; Şarkikaraağaç yazım varyantı normalize edilir. |
| Y10 | Kaynaktaki 180 Gurman satırından iki yurt dışı, beş açık il takma adlı yer kaynak bağlantısı olarak sunulur; yeni puan/yorum/koordinat/CID yok. Aynı CID'ye bağlı iki farklı kaynak satırının Google eşleşmesi gizlenir, kaynak bağlantıları korunur. 23 mevcut yorum sayısı farkının nedeni doğrulanmadı; yeni güncelleme yapılmadı. Hazırlayıcı başka ilde eşleşme aramaz ve birden fazla aday varsa otomatik seçim yapmaz. |
| Y11 | Harita bağımlılığı yüklenmezse rehber ve yakın liste erişilebilir. |
| Y12 | Filtre sıfırlama favorileri veya diğer tarayıcı verilerini silmez; yerel depolama hatası filtre sıfırlamayı engellemez. |
| Y13 | Hakkâri tek seçim, eski yazım kanonik seçime taşınır; sorgu varyantları sitemap'e ayrı sayfa olarak girmez. |
| Y14 | Kapsam: 81 il, 601 ilçe, 682 rehber, 297 Neler Yenir? sayfası, 20 önbellekli rota. Bunlar benzersiz doğrulanmış işletme sayısı değildir. |

Testler: tam yerel üretim, kaynak kalite kontrolü, Python ve gerçek Chromium regresyonları. Harici ağ kapalı; GPS ve geçici HTTP 503 yalnız sentetik. Kaynak dosyaları veya özel inceleme kimlikleri bu belgeye eklenmedi.
