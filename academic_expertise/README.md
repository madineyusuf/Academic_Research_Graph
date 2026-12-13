# Akademik Uzmanlık Veri Projesi (OpenAlex + Resmî Web Siteleri)

`universities.json` içindeki 33 üniversitenin (11 TR, 11 GB, 11 US) bilgisayar
bilimi/mühendisliği akademisyenlerini iki kaynaktan toplar ve birleştirir:

1. **OpenAlex**: ayrı `openalex_collector` klasöründeki `collect_openalex.py`
2. **Üniversitelerin resmî akademik kadro sayfaları**: `collect_website.py`

Sonra iki kaynağı eşleştirip normalize eder: `normalize_academics.py`.

## Klasör yapısı

```
academic_expertise/
├── universities.json            # üniversite listesi (OpenAlex klasöründe de aynısı olmalı)
├── collect_website.py           # web sitesi toplayıcısı (giriş noktası)
├── verify_website_coverage.py   # her üniversitenin gerçekten veri verdiğini doğrular
├── normalize_academics.py       # eşleştirme + normalizasyon (giriş noktası)
├── organize_data.py             # data klasörünü yeni düzene taşır, artık oluşmayan dosyaları _eski/'ye alır
├── config/website_sources.json  # üniversite başına resmî URL'ler ve ayrıştırma ayarları
├── common/                      # textutil.py (Türkçe karakter, unvan/isim), paths.py (dosya yolları)
├── website_collector/           # indirme (robots.txt, yeniden deneme, Playwright) ve ayrıştırıcılar
├── normalization/               # fields.py (eş anlamlılar), matching.py, normalize.py, quality.py
├── tests/                       # pytest testleri + gerçek sayfa kesitleri (fixtures)
└── data/
    ├── website/                 # website_academics.json/.csv, website_audit.json,
    │                            # website_checkpoint.json (+ website_partial_records.json
    │                            # yalnızca başarısız üniversite varsa)
    ├── openalex/                # academics.json/.csv, collection_audit.json
    │                            # (openalex_collector/data içinden kopyalanır)
    └── normalized/              # normalized_academics.json/.csv, normalization_report.json,
                                 # quality_report.md (okunabilir kalite raporu)
```

## Kurulum

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-website.txt
# JavaScript ile yüklenen sayfalar için:
python -m pip install -r requirements-optional.txt
python -m playwright install chromium
```

## Çalıştırma sırası

```bash
# 1) OpenAlex (openalex_collector klasöründe)
python collect_openalex.py
#    -> openalex_collector/data/academics.json, academics.csv, collection_audit.json
#       dosyalarını bu projenin data/openalex/ klasörüne kopyala (checkpoint.json hariç)

# 2) Resmî web siteleri                     -> data/website/
python collect_website.py
# 3) Kapsam doğrulaması (yalnızca ekrana yazar)
python verify_website_coverage.py
# 4) Eşleştirme + normalizasyon + kalite raporu -> data/normalized/
python normalize_academics.py
```

Faydalı seçenekler:

```bash
python collect_website.py --only "Bilkent University"   # tek üniversite
python collect_website.py --fresh                       # checkpoint'i sil, baştan
python collect_website.py --no-enrich                   # profil sayfalarını ziyaret etme (hızlı)
python collect_website.py --render never                # Playwright kullanma
```

Tekrar çalıştırıldığında başarılı üniversiteler atlanır, başarısızlar yeniden denenir.

## Website veri yapısı (`data/website/website_academics.json`)

```json
{
  "name": "A. Aydın Alatan",
  "title": "Professor",
  "country": "Turkey",
  "institution": "Middle East Technical University",
  "department": "Computer Engineering",
  "fields": ["Computer Vision", "Image Processing"],
  "source_url": "https://example.edu.tr/profile"
}
```

* `title`: ham unvan karşılaştırılabilir İngilizce unvana çevrilir (Prof. Dr. → Professor,
  Doç. Dr. → Associate Professor, Dr. Öğr. Üyesi → Assistant Professor). Tanınmayan unvan
  olduğu gibi kalır, unvan yoksa `null`.
* `source_url`: kişinin profil sayfası; yoksa dizin sayfası.
* `fields`: dizinde ya da (dizinde yoksa) aynı üniversitenin profil sayfasında yazanlar.
  Bulunamazsa boş liste — alan uydurulmaz.
* E-posta, telefon, fotoğraf toplanmaz.

Ek çıktılar: `website_audit.json` (üniversite başına durum, hata kodu, tüm denemeler),
`website_partial_records.json` (başarısız sayılan üniversitelerde bulunan kısmi kayıtlar –
ana veri setine **girmez**), `website_academics.csv`.

## Her üniversiteye uygun yöntem

Her üniversitenin URL'si ve ayarları `config/website_sources.json` içinde. Kaynaklar
2026-12-05'te tek tek kontrol edildi; sayfa yapıları farklı olduğu için toplayıcı şu
stratejileri kullanır:

| Yapı | Örnek | Nasıl ele alınır |
|---|---|---|
| Başlık blokları | ODTÜ | ZIP'teki pilot ayrıştırıcı |
| Tablo | Bilkent katalog, Edinburgh, UCL | satır = kayıt; Bilkent'te derece/yıl öneki silinir |
| A-Z liste | Oxford, Cambridge, Manchester | liste öğesi = kayıt; "Former/Emeritus" bölümü kesilir |
| Kart ızgarası | MIT, Imperial, Cornell, JHU, Koç | kart = kayıt; "Research interests/areas" etiketi |
| Etiketli bloklar | Hacettepe ("Research Areas :") | etiket sonrası metin |
| Sayfalı | KCL, Cornell, Harvard, Stanford, Birmingham | "Next/Load more" bağlantısı izlenir |
| JavaScript ile yüklenen | Sabancı, İstanbul Üni., YTÜ, Yale (+ İTÜ) | Playwright ile render |
| Tüm personel listesi | KCL, Harvard, İTÜ, Bristol | öğrenci/idari/araştırma görevlisi unvanları elenir |

Otomatik ayrıştırıcı (`website_collector/generic.py`) sayfadaki **tekrarlayan kayıt**
yapısını bulur: kişi adına benzeyen öğelerden, içinde başka isim olmayan en büyük kapsayıcıya
çıkar; kapsayıcıları HTML imzasına göre gruplayıp en kalabalık grubu asıl dizin kabul eder.
Böylece menü ve kenar çubuklarındaki isimler veriye karışmaz.

Toplayıcı `robots.txt`'ye uyar (engellenirse `blocked_by_robots_txt`), istekler arasında
bekler ve profil ziyaretini üniversite başına 150 ile sınırlar.

## Canlı doğrulama (30 üniversite testi)

```bash
python verify_website_coverage.py --run
```

Bir üniversite ancak **hepsi** sağlanırsa BAŞARILI sayılır: kaynağı tanımlı, toplayıcı durumu
`success`, kayıt sayısı ≥ `expected_min` (sayfada gözlenen kadronun yaklaşık %50-60'ı), şema
geçerli, ülke doğru, tekrar yok. Rapor iki ayrı bölüm içerir: **Sonuçlar** (başarılılar ve
kapsam uyarıları) ve **Hatalar** (hata kodu + açıklama + denenen URL). 30/30 değilse çıkış
kodu 1'dir.

Hata kodları: `network_blocked`, `network_error`, `timeout`, `http_error`,
`blocked_by_robots_txt`, `js_rendering_unavailable`, `js_render_failed`,
`directory_link_not_found`, `below_expected_minimum`, `no_records_parsed`, `parser_exception`.

Başarısız bir üniversite için: hata `http_error`/`no_records_parsed` ise sitenin adresi veya
yapısı değişmiş olabilir; `config/website_sources.json` içinde URL'yi güncelleyin veya
`stop_at_heading`, `fields_mode`, `require_text`, `title_filter` ayarlarını kullanın.

## 2026-12-12 güncellemesi

11 Aralık canlı çalıştırmasında 12 üniversite başarısız oldu. Eski sürümün üzerine yalnızca
küçük değişiklikler yapıldı; başarılı 18 üniversitenin akışı değişmedi.

**Kodla düzeltilenler (4):**
- Imperial: eşik hatalıydı, sayfada gerçekten 73 kişi var (`expected_min` 50).
- Ankara: adres `/akademik-personel/` oldu.
- YTÜ: doğrudan "Akademik Personel" sayfası; "(Bölüm Başkanı)" isimden ayrılır.
- Manchester: `tabrowwhite`/`tabrowgrey` satırları tek grup sayılır; "Name:" etiketi okunur.

**Yerine başka üniversite konanlar (8)** (site güvenlik duvarı, robots.txt kısıtı veya büyük kod
değişikliği gerektirdiği için):

| Çıkan | Neden | Giren |
|---|---|---|
| Koç University | cs.ku.edu.tr güvenlik duvarı 403 | Izmir Institute of Technology |
| Istanbul University | JS (Angular), bölümde ~3 öğretim üyesi | TOBB University of Economics and Technology |
| University College London | Güvenlik duvarı 403 | University of Sheffield |
| University of Edinburgh | Cloudflare doğrulaması | Durham University |
| University of Bristol | Pure portalı Cloudflare, arama sayfası JS | University of Bath |
| University of Warwick | Liste robots.txt'nin yasakladığı JSON'dan geliyor | University of St Andrews |
| University of Birmingham | JS düğmeli sayfalama | University of Glasgow |
| Massachusetts Institute of Technology | robots.txt isteğine 403 (site güvenlik duvarı) | Princeton University |

Yeni üniversitelerin hepsi statik HTML, robots.txt izin veriyor ve OpenAlex'te adları birebir
eşleşiyor (2026-12-12'de kontrol edildi). `universities.json` güncellendi; `collect_openalex.py`
kodu değişmedi. Normalizasyon yalnızca `universities.json`'daki 30 üniversiteyi işler; çıkarılan
üniversitelerin `data/openalex/academics.json`'da kalan eski kayıtları sonuca girmez.

**Küçük kod değişiklikleri:**
- robots.txt'ye dönen 4xx artık "her şey yasak" sayılmaz (RFC 9309).
- "Soyad, Dr Ad" (Glasgow) ve "Ad Soyad, Prof. Dr." (TOBB) biçimleri ayrıştırılır.
- Yeni ayarlar: `require_title` (unvansız kayıtları ele), `name_selector` (isim öğesini CSS ile belirt).
- Onursal/teknik unvanlar akademik filtrede elenir.

## Normalizasyon (`data/normalized/normalized_academics.json`)

```json
{
  "name": "Jane Doe",
  "title": "Professor",
  "country": "United Kingdom",
  "university": "Example University",
  "department": "Computer Science",
  "official_profile": {"url": "https://example.edu/profile", "fields": ["Machine Learning", "Computer Vision"]},
  "openalex": {"author_id": "A123456789", "fields": ["Deep Learning", "Machine Learning"]},
  "combined_fields": ["Machine Learning", "Computer Vision", "Deep Learning"]
}
```

**Eşleştirme kuralları** (`normalization/matching.py`):

* Üniversite aynı olmalı **ve** bölüm bilgisayar bilimi ailesinden olmalı (zorunlu).
* İsimler unvanlar, büyük/küçük harf, Türkçe karakter ve noktalama temizlenerek karşılaştırılır:
  * `exact`: tüm isim parçaları aynı (sıra farkı dahil: "SEZER Ebru" = "Ebru Sezer").
  * `variant`: soyadı aynı + ad parçaları uyumlu ("A. Aydın Alatan" ~ "Abdullah Aydın Alatan").
    Yalnız baş harf uyumu varsa ek kanıt (ortak araştırma alanı) şarttır.
* Yalnız soyadı benzerliği asla yeterli değildir. Birden fazla aday varsa hiçbiri
  birleştirilmez; `normalization_report.json` içinde `ambiguous` olarak listelenir.
* Her eşleşmenin kanıtı (`name_match`, ortak alanlar) rapora yazılır.

**Alanlar** (`normalization/fields.py`): `official_profile.fields` ve `openalex.fields`
kaynaktaki haliyle (yalnız boşluk/birebir tekrar temizliği) korunur. `combined_fields`
için büyük/küçük harf, boşluk, Türkçe karakter, parantez içi kısaltmalar ("(AI)"),
İngiliz/Amerikan yazımı ve tekil/çoğul farkları giderilir; İngilizce-Türkçe eş anlamlı
sözlüğü (ör. "ML" = "Machine Learning" = "Makine Öğrenmesi") ve yazım hatası toleransı
("Paralel Computing" = "Parallel Computing") ile tekrarlar birleştirilir.

**Eksik bilgi uydurulmaz:** Yalnız OpenAlex'te olan kişide `title`, `department` ve
`official_profile.url` `null`, `official_profile.fields` boş listedir (OpenAlex betiğinin
yazdığı sabit "Computer Engineering-Computer Science" bölümü gerçek bölüm bilgisi olmadığı
için aktarılmaz). Yalnız web sitesinde olan kişide `openalex.author_id` `null`,
`openalex.fields` boş listedir. Eşleşmeyen kayıtların hepsi çıktıda yer alır
(`integrity.no_record_lost`).

`openalex.author_id`: OpenAlex betiği yazar kimliği kaydetmediği için bu alan `null` kalır.

## Testler

```bash
python -m pip install pytest
python -m pytest -q
```

Testler şunları kapsar:

* her üniversitenin kaynak tanımı olduğu ve `universities.json` ile aynı sırada olduğu,
* farklı HTML düzenleri için ayrıştırıcılar; `tests/fixtures/real_*.html` dosyaları resmî
  sayfalardan alınmış kısaltılmış kesitlerdir,
* ağ hatası, JS gerektiren sayfa, eşik altı kayıt durumlarında doğru hata kodu ve
  başarısızların başarılı gösterilmemesi,
* eşleştirme (yanlış eşleşme önleme, belirsizlik), alan normalizasyonu, kayıp kayıt olmaması,
* toplama → doğrulama → normalizasyon zincirinin uçtan uca testi,
* `organize_data.py` ile eski data düzeninin yenisine taşınması.

Gerçek sitelere karşı test birim testlerin parçası değildir (ağ gerektirir); bunun için
`python verify_website_coverage.py --run` kullanılır.
