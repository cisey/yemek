# Yayın ve veri kalite kapısı (26 Aralık 2026)

Bu belge teknik P1 düzeltmelerinin önizleme ve kontrollü yayın yoludur; mevcut verileri yeniden yayımlama izni değildir. Kaynak tesis verileri değişmedi. Bağımsız denetimde dağıtım izni/koşulları ayrıca açık bulgudur; gerçek yayından önce bakımcı karar vermelidir.

## Tek yayın kaynağı: kontrollü geçiş

- 49f5d828 ana dalında iki ayrı başarılı Pages dağıtımı görüldü: dal/Jekyll paketi ile tam Python paketi. Rehber/arama dosyaları Git ağacında üretilmiş halde bulunmadığından yalnız tam Python paketi geçerlidir.
- Yeni iş akışı PR'larda tüm paketi derler ve test eder; **PR'da Pages artifact veya deploy adımı çalışmaz**. Ana dalda da deploy öncesi Pages `build_type=workflow` koşulu zorunludur; eksik/legacy/erişim hatası durumunda kapanır. Ayar otomatik değiştirilmez. Çevrimdışı CI'da eksik OSRM cache, ağ isteği yerine hata üretir; üretici tanı çıktılarındaki tesis kayıtları CI günlüğüne aktarılmaz.
- Geçişten önce bakımcı PR'nin tam yerel/CI paket testlerini, lisans kapsamını ve önceki son başarılı tam dağıtımın commit/run kimliğini kontrol eder. Mevcut kaynak ayarı/çalışan site kaydedilir. Taslak PR hazır olmadan ve ayrı onay alınmadan yayın kaynağı değiştirilmemeli veya PR birleştirilmemelidir.
- **Onaylı yayın sırası:** Settings → Pages → Build and deployment → Source → **GitHub Actions**; ana dal dışı yayınları `github-pages` environment yetkilerinde kapalı tut. Eski dal dağıtımı çalışıyor/kuyruktaysa tamamlanmasını bekle. Ayar doğrulandıktan sonra onaylı PR'ı birleştir. Yalnız yeni SHA'nın `Siteyi Derle ve Yayinla` işi yayınlamalı. Manuel tekrar gerekirse yalnız `main` üzerinde workflow dispatch kullanılır. GitHub Pages sayfası ve Actions geçmişinde aynı SHA için tek başarılı deploy; ana sayfa, ilçe rehberi, `ara_veri.json`, 1 il parçası ve `sitemap.xml` HTTP 200 ve aynı tam paketle eşleşmeli. Sonucu doğrulayana kadar yeni data güncellemesi yok.
- Sorun olursa hatalı yayın/tekrar denemesi durdurulur; **son doğrulanmış tam pakete** yetkili tekrar yayın planıyla dönülür. Eski eksik Jekyll dal yayınına otomatik dönülmez; bu, aynı 404 riskini yeniden açar. Ayar değişikliği ve canlı doğrulama henüz yapılmadı.

Resmî kaynaklar: [Pages yayın kaynağı](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [Pages REST API](https://docs.github.com/en/rest/pages/pages).

## İlçe ve puan kalite kontrolü

`python veri_kalite.py --check` kaynak 81 il için toplu ozet ve imzalı olmayan SHA-256 sorun parmak izi üretir. `veri-kalite-taban.json` **bilinen çözülmemiş sorunların** referansıdır, onaylı doğru atama listesi değildir. Aynı sayı kalsa bile sorun kimlikleri/rehber/satır referansları veya geçersiz puanın türü/değeri değişirse CI hata verir. Yeni veya azalan sorunlarda dahi bakımcı önce yerel inceleme yapmalı; parmak izini otomatik yenileme yok. Ham üyelikler/kimlikler korunur, yanlış ilçeye taşındığı varsayılmaz. Kaynak olmadıkça doğru ilçe belirlenemez. 1.990 çelişkili üyelik ve diğer çakışma türleri örtüşebilir; toplam gerçek hatalı tesise eşit değildir.

Yerel inceleme için repo DIŞINDA yeni bir dosya: `python veri_kalite.py --local-review "C:/Users/USER/Downloads/yemek-inceleme.json"`. Dosyaya kaynağın SHA-256 değerleri, koleksiyon/satır referansı, kimlik/rehber, çelişen etiketler ve geçersiz puanın özel değer/tür özeti yazılır; ad, adres, koordinat, ham puan değeri, telefon/personal veri yok. İncelemeyi **özel tut**, repoya veya Pages'a ekleme. Her kaynak kayıt için elle karar ve kanıt olmadan silme/taşıma/birleştirme yapılmaz.

Puan sınırı: 0..5 sonlu gerçek sayı geçerli; eksik/puansız ve hatalı ayırt edilir. Hatalı puan güncel ham satırda aynen kalır, türetilmiş rehber kartında puansız gösterilir, puana bağımlı önerilerden ve skor ortalamalarından çıkar. Gerçek 0 bilinmeyen değildir: genel sayım, ortanca ve ortalama havuzlarında yer alır; tavsiye listelerinin mevcut açık alt puan ve yorum eşikleri korunur, düşük puanlı acil yedek seçimler sıfır puanı önermez. Üretilen arama parçalarının veri diziniyle eşitliği yayın öncesinde kontrol edilir. Bu düzeltme diğer depoların ham veri okuyucularını değiştirmez.
