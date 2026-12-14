# Akademik Uzmanlık Ağı ve Araştırma Analiz Platformu

Bu proje, Türkiye, Birleşik Krallık ve ABD'deki 33 üniversitenin farklı bölümlerde görev yapan akademisyenlerin uzmanlık alanlarını iki kaynaktan (OpenAlex ve resmî üniversite web siteleri) toplayan, normalize eden ve graf tabanlı algoritmalarla analiz eden uçtan uca bir veri bilimi ve ağ analizi uygulamasıdır.

1. Geliştirici - Vera Değerli
2. Geliştirici - Elif Nur Ceyhan
3. Geliştirici - Madina Yusupova

Proje Yapısı

```
Academic_Research_Graph/
├── academic_expertise/          # 1. Geliştirici: Veri toplama, eşleştirme ve normalizasyon
│   ├── universities.json            # İşlenecek üniversite listesi
│   ├── config/
│   │   └── website_sources.json     # Üniversite başına kadro sayfası adresi ve ayrıştırma ayarları
│   ├── collect_openalex.py          # OpenAlex toplayıcısı
│   ├── collect_website.py           # Resmî web sitesi toplayıcısı
│   ├── verify_website_coverage.py   # Üniversite bazında kapsam kontrolü
│   ├── normalize_academics.py       # Eşleştirme ve normalizasyon
│   ├── website_collector/           # İndirme, ayrıştırma, profil tamamlama, akış yönetimi
│   ├── normalization/               # Eşleştirme, alan normalizasyonu, birleştirme, kalite raporu
│   ├── common/                      # Ortak metin yardımcıları ve dosya yolları
│   ├── requirements.txt             # Veri katmanının Python kütüphaneleri
│   └── data/
│       ├── website/                 # Web sitesi ham verisi ve denetim kaydı
│       ├── openalex/                # OpenAlex ham verisi ve denetim kaydı
│       └── normalized/
│           └── normalized_academics.json
├── graph.py                     # 2. Geliştirici: Temel yönsüz ve ağırlıklı graf sınıfı
├── academic_algorithms.py       # 2. Geliştirici: Akademisyen/Alan grafları, BFS ve Jaccard benzerliği
├── field_normalizer.py          # 3. Geliştirici: TR/EN ve kısaltma alan normalizasyonu
├── university_graph.py          # 3. Geliştirici: Üniversite-Alan ağı ve veri yükleyici
├── university_analysis.py       # 3. Geliştirici: Üniversite analizleri, danışman önerisi ve topluluk tespiti
├── performance.py               # 3. Geliştirici: Brute Force vs. Inverted Index performans testi
├── visualization.py             # 3. Geliştirici: NetworkX & Matplotlib genel ağ ve alt graf çizimleri
├── main.py                      # 3. Geliştirici: Komut satırı (CLI) ana menüsü
├── app.py                       # 3. Geliştirici: Streamlit & PyVis etkileşimli web arayüzü
├── requirements.txt             # Gerekli Python kütüphaneleri
└── README.md



---
```

Kurulum

1. Depoyu klonlayın ve proje klasörüne girin:

```
git clone [https://github.com/madineyusuf/Academic_Research_Graph.git](https://github.com/madineyusuf/Academic_Research_Graph.git)
cd Academic_Research_Graph
```

2. Gerekli kütüphaneleri yükleyin:

```
pip install -r requirements.txt
```

Veri Katmanının Çalıştırılması (academic_expertise)

Veri setini yeniden üretmek için, aşağıdaki uygulamaları başlatmadan önce `academic_expertise` klasöründe sırayla çalıştırın:

1. Veri katmanının kütüphanelerini yükleyin:

```
cd academic_expertise
pip install -r requirements.txt
```

2. OpenAlex API anahtarını `academic_expertise/.env` dosyasına yazın:

```
OPENALEX_API_KEY=buraya_anahtarinizi_yazin
```

3. Veriyi toplayın, doğrulayın ve normalize edin:

```
python collect_openalex.py
python collect_website.py
python verify_website_coverage.py
python normalize_academics.py
cd ..
```

Çalıştırma
1. Komut Satırı Arayüzü (CLI)
Tüm temel sorgulara, üniversite analizlerine, performans karşılaştırmasına ve grafik oluşturma araçlarına erişmek için:

```
python3 main.py
```

2. Etkileşimli Web Arayüzü (Bonus — Streamlit & PyVis)
Tarayıcı üzerinden canlı ağ görselleştirmesi, filtreleme ve danışman önerisi ekranını açmak için:

```
streamlit run app.py
```

3. Performans Karşılaştırması
Tüm çiftler (`O(N²)`) ve Ters İndeks (`O(N · k)`) yaklaşımlarının çalışma süresi ve karşılaştırma sayısı analizini görmek için:

```
python3 performance.py
```

Veri Kaynağı ve Şeması
Uygulama varsayılan olarak `academic_expertise/data/normalized/normalized_academics.json` dosyasını okur. Eğer bu dosya bulunamazsa otomatik olarak `data/academics_sample.json` örnek veri setine geçer.
Ekip ve Görev Dağılımı

* 1. Geliştirici (Vera Değerli): Çok kaynaklı veri toplama (OpenAlex + resmî üniversite sayfaları), kayıt eşleştirme ve normalizasyon hattı (`academic_expertise/`).
* 2. Geliştirici (Elif Nur Ceyhan): Temel graf veri yapısı, Akademisyen-Alan / Benzerlik / Alan grafları, BFS en kısa yol ve bileşen analizleri (`graph.py`, `academic_algorithms.py`).
* 3. Geliştirici (Madina Yusupova): Üniversite-Alan grafı, üniversite bazlı analizler, danışman önerisi, topluluk tespiti, alan normalizasyonu, performans kıyaslaması, görselleştirme ve CLI/Web arayüzleri (`university_graph.py`, `university_analysis.py`, `field_normalizer.py`, `performance.py`, `visualization.py`, `main.py`, `app.py`).
