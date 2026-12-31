# 🌐 Lezzet Atlası · Canlı Rehberler

**Dil / Language:** [Türkçe](#tr) | [English](#en)

---

<a id="tr"></a>

## Türkçe

**Kod lisansı:** [MIT](LICENSE), yalnızca `cisey` tarafından yazılan özgün kodu kapsar. Mekân kayıtları, puan ve yorum verileri, harita, sınır, görsel ve üçüncü taraf içerikler kendi kaynak koşullarına tabidir.

Türkiye'nin **81 ilinin tamamı ve 601 ilçesi** (toplam **682 rehber · 174.000+ kaynak kayıt**) için hazırlanmış, Google Haritalar verisine dayalı etkileşimli yeme-içme ve keşif rehberleri.

Bu depo, [Local Radar](https://github.com/cisey/local-radar) projesinin canlı çıktılarını, yapılandırılmış il veri katmanını (`data/iller/*.json`) ve Türkiye geneli keşif sayfalarını üreten betikleri barındırır; **GitHub Pages** üzerinden yayınlanır.

👉 **Canlı site:** [https://cisey.github.io/yemek/](https://cisey.github.io/yemek/)

Hedef yayın kaynağı **yalnız GitHub Actions**. İl ve ilçe rehberleri ile arama dizinleri yayın iş akışında oluşturulur; main kökü doğrudan yayınlanmamalıdır. [Yayın geçişi ve veri kalite kontrolü](YAYIN-KALITE.md) bakımcı onayı gerektirir.

**Kapsam:** 81 il · 601 ilçe · 682 rehber · 297 Neler Yenir? sayfası · 20 önbellekli güzergâh.

### ✨ Özellikler ve Keşif Sayfaları

- 📱 **Telefon öncelikli tasarım & Koyu/Açık tema:** Hızlı açılan arayüz, katlanır filtre çekmecesi ve tarayıcıda hatırlanan `☀️ Açık` / `🌙 Koyu` tema geçişi
- 🔎 **Türkiye Geneli Arama (`ara.html`):** 81 ilde yemek veya mekan adına göre arama, kategori/il filtresi ve konuma göre sıralama. İl seçildiğinde yalnızca o ilin arama verisi yüklenir.
- 📍 **Yakınımdakiler (`yakinimda.html`) & Harita (`harita.html`, `bolge.html`):** Bulunduğun konuma en yakın iyi mekanlar veya Türkiye haritasından il/ilçe seçimi
- 🏛️ **İl & Mahalle Sayfaları (`il.html`, `mahalle.html`):** Her ilin öne çıkan kategorisi, ilçeleri, mahalle bazlı en iyi yerleri, TÜRKPATENT coğrafi işaretli tescilli lezzetleri ve gurman seçkileri
- 🏆 **Özel Seçkiler (`kesfet.html`):**
  - **En Popülerler (`ulusal.html`):** Türkiye Seçkisi (ilk 100) + 81 İlin Zirvesi
  - **Gizli Cevherler (`gizli.html`):** Az-orta yorumlu ama kendi ilindeki benzerlerinin belirgin üstünde puan alan yerler
  - **Tek İşin Ustaları (`ustalar.html`):** 20 yemek dalında yalnızca tek bir işe odaklanan ustalar
  - **İmza Lezzetler (`imza.html`):** Her ilde Türkiye ortalamasının katbekat üstünde yoğunlaşan yöresel yemekler
  - **Yürünebilir Lezzet Kümeleri (`kumeler.html`):** 250 m çevrede farklı türlerde en az 5 kaliteli mekan bulunan gastronomi durakları
  - **Yol Üstü Lezzet Molası (`yol.html`):** 20 ana şehirlerarası güzergâhta anayoldan en fazla 3 km sapmayla ulaşılan en iyi mola yerleri
  - **İllerin Lezzet DNA'sı (`dna.html`) & Türkiye'nin En'leri (`enler.html`) & İlçesinin Yıldızları (`ilce.html`)**
- 🍴 **Neler Yenir? (`populer/`):** 81 il ve büyük/turistik ilçeler için tek bakışlık misafir lezzet rehberleri (297 sayfa)
- 🧭 **İlçe ataması:** Kaynak ilçe bilgisi ve rehber üyeliği farklı olabilir; tutarsızlıklar yerel inceleme listesine alınır. Henüz doğrulanmayan atamalar otomatik taşınmaz.

### ⭐ Sıralama Nasıl Yapılıyor?

Rehberler yalnızca puana ya da yalnızca yorum sayısına göre dizilmez. Az sayıda oyla alınmış 5,0 puanlar sıralamayı yanıltmasın diye her yerin puanı **yorum sayısıyla birlikte** Bayesçi ağırlıklı ortalamayla (**Güvenilir Skor**) değerlendirilir:

- Çok yorumu olan yerin puanına olduğu gibi güvenilir; az yorumlu yerin puanı ortalamaya doğru çekilir.
- Ölçek (`K`), rehberin ve kategorinin büyüklüğüne göre dinamik ayarlanır.
- İlçe rehberlerinin üstündeki **En iyi 10** kutusuna yalnızca puanı **4,3+** ve yeterli yorumu olan yerler girer; çeşitlilik için aynı türden en fazla 3 yer yer alır (il birleşik rehberlerinde bunun yerine o ilin **Neler Yenir?** misafir rehberi sunulur).
- Aynı mekan farklı taramalarda birden fazla kez bulunsa bile Google mekan kimliğine göre tek kayda indirilir.

Tüm formüller, özel seçki kuralları ve canlı hesap makinesi için: [Puanlama nasıl çalışıyor?](https://cisey.github.io/yemek/puanlama.html)

### 🛠️ Mimari ve Veri Akışı

Bu depo **tek doğruluk kaynağı (Single Source of Truth)** olarak yapılandırılmış JSON verilerini (`data/iller/*.json`) tutar; tüm HTML rehberler ve keşif sayfaları **GitHub Actions** tarafından otomatik derlenip yayınlanır:

1. **Tarama ve JSON Güncelleme ([cisey/local-radar](https://github.com/cisey/local-radar)):** Python tarama motoru ilçeleri tarar; `gece_tarama.py` yalnızca ilgili ilin `data/iller/<Il>.json` (Şema v2) ve `data/ilce_listesi.json` dosyalarını artımlı olarak güncelleyip tek commit'te bu depoya gönderir.
2. **Yapılandırılmış Veri Katmanı (`data/`):**
   - `data/iller/<Il>.json`: 81 ilin tekil mekan havuzu (il içindeki kaynak kimlikleri; iller arası üyelik uyuşmazlıkları incelemededir) + il ve 601 ilçe rehberinin tüm meta verileri ve mekan kimlik listeleri.
   - `data/ilce_listesi.json`: 682 rehberin özet, merkez ve sınır kutusu dizini.
   - `data/yol_cache/`: 20 şehirlerarası güzergâhın çevrimdışı OSRM rota geometrileri.
   - `ortak.py`: Tüm üretim betikleri için ortak JSON okuma, metin normalizasyonu, zincir/alkol/yemek-dışı filtreleme ve atomik dosya yazma katmanı.
3. **Otomatik Derleme ve Yayın (`.github/workflows/deploy-pages.yml`):**
   - `main` dalına her push'ta GitHub Actions `python3 site_derle.py --cikti _site` komutunu çalıştırır:
     - `rehber_uret.py` ile `templates/` şablonlarından **682 rehber HTML** ve **297 "Neler yenir?" (`populer/`)** sayfasını derler,
     - 14 Türkiye geneli keşif betiğini (`ara`, `ulusal`, `gizli`, `ustalar`, `imza`, `ilce`, `dna`, `kumeler`, `yol`, `mahalle`, `kesfet`, `indeks`, `enler`, `il`) çalıştırır,
     - `seo_ekle.py` ile canonical, Open Graph, `schema.org/ItemList`, `sitemap.xml` ve `robots.txt` üretir,
     - `_site/` paketini bütünlük ve kaynak kalite kontrolünden geçirir. Taslak PR yalnız derleme/test çalıştırır; ana dalda Pages kaynağı GitHub Actions ise `actions/deploy-pages` yayınlar. Ayarı kendiliğinden değiştirmez.
   - Türetilmiş HTML ve dizin dosyaları `.gitignore` ile repo geçmişinin dışında tutulur; böylece repo şişmez ve bot kaynaklı merge çakışması yaşanmaz.
   - Yerelde tam önizleme derlemek için `python veri_kalite.py --check` ve `python site_derle.py --cikti _site` komutlarını çalıştır (tek il için `python rehber_uret.py --il Gaziantep`). Eski derleyiciden kalma bir çıktı klasörü varsa ilk derlemede yeni bir klasör adı kullan. Derleyici, doğrulamadan sonra kendi işaretini taşıyan yayın paketini yeniler.

### 🗺️ Veri Kaynakları ve Lisanslar

- **Mekan verisi:** Herkese açık Google Haritalar verileri
- **Harita altlığı ve mahalle sınırları:** © [OpenStreetMap](https://www.openstreetmap.org/copyright) katkıcıları (ODbL) · güzergâh geometrileri: OSRM
- **İl ve ilçe sınırları:** [geoBoundaries](https://www.geoboundaries.org/) (William & Mary geoLab), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Coğrafi işaretler:** TÜRKPATENT Coğrafi İşaretler Veritabanı

### 🤝 İlgili Projeler

- [cisey/local-radar](https://github.com/cisey/local-radar): Modüler Python tarayıcı (`local_radar/`), masaüstü arayüzü, şablonlar ve gece tarama otomasyonu
- [Gizlilik ve Çerez Bilgilendirmesi](https://cisey.github.io/yemek/gizlilik.html)

### ⚠️ Uyarı

Bu rehberlerde gösterilen veriler, herkese açık Google Haritalar verilerinden kişisel ve eğitim amaçlı derlenmiştir. Puanlar, yorum sayıları ve çalışma durumları zamanla değişebilir; gitmeden önce güncel durumu kontrol edin. Google ile herhangi bir bağlantısı yoktur.

Gezginler ve yemek sevenler için ❤️ ile yapıldı.


#### 29 Aralık 2026 · Seçili filtreler

İlçe rehberleri, ulusal arama ve kart listesindeki seçili filtreler kaldırılabilir etiketlerle gösterilir; mevcut sıfırlama, puan/kategori, konum, kaynak URL ve favori davranışları korunur. Veriler değişmez.

---

<a id="en"></a>

## English

**Code license:** [MIT](LICENSE), covering only original code written by `cisey`. Place records, ratings and review data, maps, boundaries, images and third-party content remain subject to their respective source terms.

Interactive food, drink and discovery guides based on Google Maps data for **all 81 provinces and 601 districts** in Türkiye (a total of **682 guides · 174,000+ source records**).

This repository hosts the live outputs of the [Local Radar](https://github.com/cisey/local-radar) project, the structured province data layer (`data/iller/*.json`) and scripts that generate nationwide discovery pages; it is published on **GitHub Pages**.

👉 **Live site:** [https://cisey.github.io/yemek/](https://cisey.github.io/yemek/)

The intended deployment source is **GitHub Actions only**. Province and district guides and search indexes are generated in the deployment workflow; the main root should not be published directly. [Deployment transition and data quality control](YAYIN-KALITE.md) requires maintainer approval.

**Coverage:** 81 provinces · 601 districts · 682 guides · 297 What to Eat? pages · 20 cached routes.

### ✨ Features and discovery pages

- 📱 **Phone-first design & dark/light theme:** Fast-loading interface, collapsible filter drawer and `☀️ Light` / `🌙 Dark` theme switching remembered in the browser
- 🔎 **Nationwide search (`ara.html`):** Search across 81 provinces by dish or venue name, category/province filter and location-based sorting. When a province is selected, only that province's search data is loaded.
- 📍 **Near me (`yakinimda.html`) & map (`harita.html`, `bolge.html`):** Explore good venues closest to your location or select a province/district from the map of Türkiye
- 🏛️ **Province & neighborhood pages (`il.html`, `mahalle.html`):** Each province's standout category, districts, best places by neighborhood, registered geographical-indication specialties from TÜRKPATENT, and gourmet selections
- 🏆 **Special selections (`kesfet.html`):**
  - **Most popular (`ulusal.html`):** Türkiye selection (top 100) + the best of all 81 provinces
  - **Hidden gems (`gizli.html`):** Venues with few to moderate reviews but ratings significantly above comparable venues in their own province
  - **Masters of one specialty (`ustalar.html`):** Masters focusing on only one thing in 20 culinary fields
  - **Signature flavors (`imza.html`):** Regional dishes with concentrations many times the national average in each province
  - **Walkable food clusters (`kumeler.html`):** Gastronomy stops with at least 5 quality venues of different types within 250 m
  - **On-route food breaks (`yol.html`):** Best stops accessible by detouring at most 3 km from the main road on 20 primary intercity routes
  - **Food DNA of provinces (`dna.html`) & Türkiye's superlatives (`enler.html`) & district stars (`ilce.html`)**
- 🍴 **What to Eat? (`populer/`):** At-a-glance food guides for visitors to 81 provinces and large/tourist districts (297 pages)
- 🧭 **District assignment:** Source district information and guide membership may differ; inconsistencies are added to a local review list. Assignments not yet verified are not moved automatically.

### ⭐ How does ranking work?

Guides are sorted neither by rating alone nor by review count alone. To prevent 5.0 ratings with few votes from skewing rankings, a venue's rating is evaluated **together with the number of reviews** using a Bayesian weighted average (**Reliable Score**):

- Ratings of venues with many reviews are trusted as they are; ratings of venues with few reviews are pulled toward the mean.
- The scale (`K`) is dynamically adjusted according to the size of the guide and category.
- Only venues rated **4.3+** with sufficient reviews enter the **Top 10** box above district guides; for diversity, no more than 3 venues of the same type are included (combined province guides instead feature the province's **What to Eat?** visitor guide).
- Even if the same venue is found multiple times in different scans, it is reduced to one record according to its Google place ID.

For all formulas, special selection rules and the live calculator: [How does scoring work?](https://cisey.github.io/yemek/puanlama.html)

### 🛠️ Architecture and data flow

This repository holds structured JSON data (`data/iller/*.json`) as the **Single Source of Truth**; all HTML guides and discovery pages are automatically built and published by **GitHub Actions**:

1. **Scanning and JSON update ([cisey/local-radar](https://github.com/cisey/local-radar)):** The Python scanning engine scans districts; `gece_tarama.py` incrementally updates only the relevant province's `data/iller/<Il>.json` (Schema v2) and `data/ilce_listesi.json` files and pushes them to this repository in a single commit.
2. **Structured data layer (`data/`):**
   - `data/iller/<Il>.json`: unique venue pool for each of the 81 provinces (source IDs within each province; cross-province membership conflicts are under review) + all metadata and venue ID lists for the province and 601 district guides.
   - `data/ilce_listesi.json`: summary, center and bounding box index for 682 guides.
   - `data/yol_cache/`: offline OSRM route geometries for 20 intercity routes.
   - `ortak.py`: shared layer for JSON reading, text normalization, chain/alcohol/non-food filtering and atomic file writes across all generation scripts.
3. **Automated build and deployment (`.github/workflows/deploy-pages.yml`):**
   - On each push to `main`, GitHub Actions runs `python3 site_derle.py --cikti _site`:
     - Builds **682 guide HTML files** and **297 "What to Eat?" (`populer/`)** pages using `rehber_uret.py` and the `templates/` templates,
     - Runs the 14 nationwide discovery scripts (`ara`, `ulusal`, `gizli`, `ustalar`, `imza`, `ilce`, `dna`, `kumeler`, `yol`, `mahalle`, `kesfet`, `indeks`, `enler`, `il`),
     - Generates canonical tags, Open Graph, `schema.org/ItemList`, `sitemap.xml` and `robots.txt` using `seo_ekle.py`,
     - Performs integrity and source quality checks on the `_site/` package. A draft PR runs only build/tests; on the main branch, `actions/deploy-pages` publishes if GitHub Actions is the Pages source. It does not change the setting automatically.
   - Derived HTML and index files are kept out of repository history using `.gitignore`; this prevents repository bloat and bot-induced merge conflicts.
   - To build a complete preview locally, run `python veri_kalite.py --check` and `python site_derle.py --cikti _site` (for a single province, `python rehber_uret.py --il Gaziantep`). If an output directory remains from the old builder, use a new directory name for the first build. After validation, the builder updates the deployment package bearing its own marker.

### 🗺️ Data sources and licenses

- **Venue data:** Publicly accessible Google Maps data
- **Map background and neighborhood boundaries:** © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL) · route geometries: OSRM
- **Province and district boundaries:** [geoBoundaries](https://www.geoboundaries.org/) (William & Mary geoLab), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Geographical indications:** TÜRKPATENT Geographical Indications Database

### 🤝 Related projects

- [cisey/local-radar](https://github.com/cisey/local-radar): Modular Python scanner (`local_radar/`), desktop interface, templates and overnight scan automation
- [Privacy and cookie information](https://cisey.github.io/yemek/gizlilik.html)

### ⚠️ Notice

The data displayed in these guides was compiled from publicly accessible Google Maps data for personal and educational purposes. Ratings, review counts and operational status may change over time; check the current situation before visiting. There is no affiliation with Google.

Made with ❤️ for travelers and food lovers.

#### 29 December 2026 · Selected filters

Selected filters in district guides, nationwide search and card lists appear as removable tags; existing reset, rating/category, location, source URL and favorites behavior is preserved. Data does not change.
