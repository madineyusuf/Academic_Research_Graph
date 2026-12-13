# Final teslim veri seti özeti

| Ölçüt | Değer |
|---|---:|
| Final kayıt sayısı | 1250 |
| Üniversite sayısı | 32 |
| Eksik zorunlu alan içeren kayıt | 0 |
| E-posta/telefon içeren alan | 0 |

Final veri seti; `name`, `title`, `country`, `institution`, `department` ve en az bir `fields` değeri bulunan gerçek kaynak kayıtlarından oluşturulmuştur. Eksik unvan, bölüm veya çalışma alanı bulunan kayıtlar final veri setine alınmamıştır. Aşağıdaki toplama ayrıntıları, final filtrelemeden önceki 5206 kayıtlık ham/normalize aşamasına aittir.

---

# Önceki toplama ve normalizasyon kalite raporu

Oluşturulma: 2026-12-13T14:53:16+00:00

## 1. Genel özet

| Ölçüt | Değer |
|---|---:|
| Üniversite sayısı | 33 |
| Web sitesinden gelen kişi | 2408 |
| OpenAlex'ten gelen kişi | 3334 |
| Normalize edilmiş toplam kayıt | 5206 |
| Eşleşen (iki kaynakta da var) | 536 (resmî kadroya oran: %22) |
| Yalnız web sitesinde | 1872 |
| Yalnız OpenAlex'te | 2798 |
| Belirsiz, birleştirilmedi | 0 |
| Zayıf isim eşleşmesi, reddedildi | 1 |
| Kayıp kayıt kontrolü | Geçti |

Eşleşme oranı = eşleşen / resmî kadro. Yalnız OpenAlex'te olan kişiler çoğunlukla başka bölümlerden bilgisayar bilimi yayını yapanlar, doktora öğrencileri, postdoc'lar veya ayrılmış kişilerdir; OpenAlex'te bölüm/unvan bilgisi olmadığı için bunlar resmî listeyle ayıklanır.

## 2. Web sitesi toplama kapsamı

**33/33 üniversite doğrulamayı geçti.**

| Üniversite | Durum | Kişi | Beklenen en az | Unvanlı | Alanlı |
|---|---|---:|---:|---:|---:|
| Middle East Technical University | Geçti | 26 | 15 | %100 | %96 |
| Istanbul Technical University | Geçti | 33 | 15 | %0 | %82 |
| Izmir Institute of Technology | Geçti | 23 | 15 | %74 | %4 |
| Boğaziçi University | Geçti | 30 | 15 | %87 | %0 |
| Sabancı Üniversitesi | Geçti | 18 | 15 | %6 | %100 |
| Bilkent University | Geçti | 25 | 15 | %100 | %100 |
| Hacettepe University | Geçti | 29 | 15 | %100 | %97 |
| TOBB University of Economics and Technology | Geçti | 14 | 10 | %50 | %100 |
| Gebze Technical University | Geçti | 9 | 8 | %100 | %100 |
| Yıldız Technical University | Geçti | 41 | 15 | %44 | %95 |
| Dokuz Eylül University | Geçti | 16 | 12 | %56 | %100 |
| Imperial College London | Geçti | 72 | 50 | %100 | %96 |
| University of Oxford | Geçti | 78 | 50 | %100 | %68 |
| University of Cambridge | Geçti | 53 | 40 | %17 | %32 |
| University of Sheffield | Geçti | 71 | 50 | %96 | %94 |
| King's College London | Geçti | 238 | 60 | %48 | %58 |
| University of Nottingham | Geçti | 119 | 50 | %97 | %36 |
| University of Manchester | Geçti | 97 | 60 | %99 | %87 |
| University of Bath | Geçti | 64 | 40 | %100 | %0 |
| University of St Andrews | Geçti | 69 | 30 | %100 | %36 |
| University of Glasgow | Geçti | 113 | 40 | %100 | %73 |
| University of Exeter | Geçti | 73 | 55 | %97 | %7 |
| Princeton University | Geçti | 104 | 70 | %79 | %84 |
| Stanford University | Geçti | 93 | 50 | %92 | %0 |
| Harvard University | Geçti | 255 | 40 | %26 | %0 |
| California Institute of Technology | Geçti | 53 | 30 | %91 | %0 |
| University of Chicago | Geçti | 70 | 40 | %100 | %86 |
| University of Pennsylvania | Geçti | 104 | 60 | %100 | %0 |
| Cornell University | Geçti | 132 | 60 | %100 | %70 |
| University of California, Berkeley | Geçti | 112 | 80 | %100 | %84 |
| Yale University | Geçti | 39 | 25 | %100 | %0 |
| Johns Hopkins University | Geçti | 64 | 50 | %100 | %100 |
| Columbia University | Geçti | 71 | 60 | %100 | %85 |

## 3. OpenAlex toplama

| Üniversite | OpenAlex kurumu | Taranan yazar | Toplanan (bilgisayar bilimi) | Durum |
|---|---|---:|---:|---|
| Middle East Technical University | Middle East Technical University | 1000 | 160 | completed |
| Istanbul Technical University | Istanbul Technical University | 1000 | 167 | completed |
| Izmir Institute of Technology | Izmir Institute of Technology | 1000 | 139 | completed |
| Boğaziçi University | Boğaziçi University | 1000 | 187 | completed |
| Sabancı Üniversitesi | Sabancı Üniversitesi | 1000 | 199 | completed |
| Bilkent University | Bilkent University | 1000 | 202 | completed |
| Hacettepe University | Hacettepe University | 1000 | 40 | completed |
| TOBB University of Economics and Technology | TOBB University of Economics and Technology | 1000 | 286 | completed |
| Gebze Technical University | Gebze Technical University | 1000 | 131 | completed |
| Yıldız Technical University | Yıldız Technical University | 1000 | 104 | completed |
| Dokuz Eylül University | Dokuz Eylül University | 1000 | 35 | completed |
| Imperial College London | Imperial College London | 1000 | 60 | completed |
| University of Oxford | University of Oxford | 1000 | 63 | completed |
| University of Cambridge | University of Cambridge | 1000 | 73 | completed |
| University of Sheffield | University of Sheffield | 1000 | 90 | completed |
| King's College London | King's College London | 1000 | 85 | completed |
| University of Nottingham | University of Nottingham | 1000 | 88 | completed |
| University of Manchester | University of Manchester | 1000 | 68 | completed |
| University of Bath | University of Bath | 1000 | 94 | completed |
| University of St Andrews | University of St Andrews | 1000 | 65 | completed |
| University of Glasgow | University of Glasgow | 1000 | 76 | completed |
| University of Exeter | University of Exeter | 1000 | 67 | completed |
| Princeton University | Princeton University | 1000 | 133 | completed |
| Stanford University | Stanford University | 1000 | 117 | completed |
| Harvard University | Harvard University | 1000 | 36 | completed |
| California Institute of Technology | California Institute of Technology | 1000 | 74 | completed |
| University of Chicago | University of Chicago | 1000 | 64 | completed |
| University of Pennsylvania | University of Pennsylvania | 1000 | 65 | completed |
| Cornell University | Cornell University | 1000 | 82 | completed |
| University of California, Berkeley | University of California, Berkeley | 1000 | 120 | completed |
| Yale University | Yale University | 1000 | 47 | completed |
| Johns Hopkins University | Johns Hopkins University | 1000 | 54 | completed |
| Columbia University | Columbia University | 1000 | 63 | completed |

## 4. Üniversite bazında eşleşme

| Üniversite | Resmî kadro | OpenAlex | Eşleşen | Eşleşme oranı |
|---|---:|---:|---:|---:|
| Middle East Technical University | 26 | 160 | 20 | %77 |
| Istanbul Technical University | 33 | 167 | 18 | %55 |
| Izmir Institute of Technology | 23 | 139 | 19 | %83 |
| Boğaziçi University | 30 | 187 | 20 | %67 |
| Sabancı Üniversitesi | 18 | 199 | 17 | %94 |
| Bilkent University | 25 | 202 | 15 | %60 |
| Hacettepe University | 29 | 40 | 5 | %17 |
| TOBB University of Economics and Technology | 14 | 286 | 9 | %64 |
| Gebze Technical University | 9 | 131 | 6 | %67 |
| Yıldız Technical University | 41 | 104 | 12 | %29 |
| Dokuz Eylül University | 16 | 35 | 5 | %31 |
| Imperial College London | 72 | 60 | 15 | %21 |
| University of Oxford | 78 | 63 | 8 | %10 |
| University of Cambridge | 53 | 73 | 8 | %15 |
| University of Sheffield | 71 | 90 | 13 | %18 |
| King's College London | 238 | 85 | 12 | %5 |
| University of Nottingham | 119 | 88 | 21 | %18 |
| University of Manchester | 97 | 68 | 24 | %25 |
| University of Bath | 64 | 94 | 22 | %34 |
| University of St Andrews | 69 | 65 | 26 | %38 |
| University of Glasgow | 113 | 76 | 22 | %19 |
| University of Exeter | 73 | 67 | 22 | %30 |
| Princeton University | 104 | 133 | 35 | %34 |
| Stanford University | 93 | 117 | 25 | %27 |
| Harvard University | 255 | 36 | 3 | %1 |
| California Institute of Technology | 53 | 74 | 15 | %28 |
| University of Chicago | 70 | 64 | 11 | %16 |
| University of Pennsylvania | 104 | 65 | 16 | %15 |
| Cornell University | 132 | 82 | 29 | %22 |
| University of California, Berkeley | 112 | 120 | 36 | %32 |
| Yale University | 39 | 47 | 5 | %13 |
| Johns Hopkins University | 64 | 54 | 6 | %9 |
| Columbia University | 71 | 63 | 16 | %23 |

Eşleşme oranı %15'in altında kalanlar:

- **Harvard University**: 3/255 (%1). OpenAlex'te yalnızca 1000 yazar tarandı; büyük üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır; OpenAlex'ten gelen kişi sayısı resmî kadrodan az
- **King's College London**: 12/238 (%5). OpenAlex'te yalnızca 1000 yazar tarandı; büyük üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır; OpenAlex'ten gelen kişi sayısı resmî kadrodan az
- **Johns Hopkins University**: 6/64 (%9). OpenAlex'te yalnızca 1000 yazar tarandı; büyük üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır; OpenAlex'ten gelen kişi sayısı resmî kadrodan az
- **University of Oxford**: 8/78 (%10). OpenAlex'te yalnızca 1000 yazar tarandı; büyük üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır; OpenAlex'ten gelen kişi sayısı resmî kadrodan az
- **Yale University**: 5/39 (%13). OpenAlex'te yalnızca 1000 yazar tarandı; büyük üniversitelerde bu yazarların küçük bir kısmı bölüm kadrosundandır

## 5. Alan, unvan ve profil doluluğu

| Ölçüt | Eşleşen | Yalnız web | Yalnız OpenAlex |
|---|---:|---:|---:|
| Kayıt sayısı | 536 | 1872 | 2798 |
| Resmî sitede alan var | 338 (%63) | 905 (%48) | - |
| OpenAlex alanı var | 536 (%100) | - | 2798 (%100) |
| Birleşik alan (combined_fields) var | 536 (%100) | 905 (%48) | 2798 (%100) |
| Hiç alanı yok | 0 (%0) | 967 (%52) | 0 (%0) |
| Unvan var | 473 (%88) | 1439 (%77) | - |
| Resmî profil linki var | 536 (%100) | 1872 (%100) | - |

Eşleşme sayesinde resmî sitede alanı olmayan 198 akademisyene OpenAlex'ten alan eklendi.
Eş anlamlı/yazım farkı nedeniyle tek alana indirilen alan çifti: 7 (7 kişide).
Alanı olmayan resmî kadronun en çok olduğu üniversiteler: Harvard University (252), King's College London (98), University of Pennsylvania (88), Stanford University (68), University of Nottingham (61).

## 6. Elle doğrulama için örnek eşleşmeler

Her üniversiteden en fazla 3 eşleşme. Kanıt sütunu eşleşmenin neden kabul edildiğini gösterir.

| Üniversite | Resmî isim | OpenAlex ismi | Kanıt |
|---|---|---|---|
| Middle East Technical University | Ahmet Oğuz Akyüz | Ahmet Oğuz Akyüz | isim: exact / isim belirteçleri birebir aynı |
| Middle East Technical University | Ferda Nur Alpaslan | Ferda Nur Alpaslan | isim: exact / isim belirteçleri birebir aynı |
| Middle East Technical University | İsmail Sengör Altıngövde | İsmail Sengör Altıngövde | isim: exact / isim belirteçleri birebir aynı |
| Istanbul Technical University | Abdül Halim Zaim | Abdül Halim Zaim | isim: exact / isim belirteçleri birebir aynı |
| Istanbul Technical University | Deniz Turgay Altılar | D. Turgay Altılar | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Istanbul Technical University | Hazım Kemal Ekenel | Hazım Kemal Ekenel | isim: exact / isim belirteçleri birebir aynı |
| Izmir Institute of Technology | Altuğ Yiğit | Altuğ Yiğit | isim: exact / isim belirteçleri birebir aynı |
| Izmir Institute of Technology | Aytuğ Onan | Aytuğ Onan | isim: exact / isim belirteçleri birebir aynı |
| Izmir Institute of Technology | Belgin Ergenç Bostanoğlu | Belgin Ergenç Bostanoğlu | isim: exact / isim belirteçleri birebir aynı |
| Boğaziçi University | Lale Akarun | Lale Akarun | isim: exact / isim belirteçleri birebir aynı |
| Boğaziçi University | Fatih Alagöz | Fatih Alagöz | isim: exact / isim belirteçleri birebir aynı |
| Boğaziçi University | İnci Baytaş | İnci M. Baytaş | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Sabancı Üniversitesi | Hüsnü Yenigün | Hüsnü Yenigün | isim: exact / isim belirteçleri birebir aynı |
| Sabancı Üniversitesi | Albert Levi | Albert William Levi | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Sabancı Üniversitesi | Berrin Yanıkoğlu | Berrin A. Yanikoglu | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Bilkent University | Selim Aksoy | Selim Aksoy | isim: exact / isim belirteçleri birebir aynı |
| Bilkent University | Cevdet Aykanat | Cevdet Aykanat | isim: exact / isim belirteçleri birebir aynı |
| Bilkent University | Fazlı Can | Fazlı Can | isim: exact / isim belirteçleri birebir aynı |
| Hacettepe University | Ebru AKÇAPINAR SEZER | Ebru Akçapınar Sezer | isim: exact / isim belirteçleri birebir aynı |
| Hacettepe University | İlyas ÇİÇEKLİ | Ilyas Cicekli | isim: exact / isim belirteçleri birebir aynı |
| Hacettepe University | Suat ÖZDEMİR | Suat Özdemir | isim: exact / isim belirteçleri birebir aynı |
| TOBB University of Economics and Technology | Ali Aydın Selçuk | Ali Aydın Selçuk | isim: exact / isim belirteçleri birebir aynı |
| TOBB University of Economics and Technology | Ayşe Mutlu Derya | Ayşe Mutlu Derya | isim: exact / isim belirteçleri birebir aynı |
| TOBB University of Economics and Technology | Bahaeddin ERAVCI | Bahaeddin Eravcı | isim: exact / isim belirteçleri birebir aynı |
| Gebze Technical University | MEHMET GÖKTÜRK | Mehmet Göktürk | isim: exact / isim belirteçleri birebir aynı |
| Gebze Technical University | HASARİ ÇELEBİ | Hasari Çelebi | isim: exact / isim belirteçleri birebir aynı |
| Gebze Technical University | YUSUF SİNAN AKGÜL | Yusuf Sinan Akgül | isim: exact / isim belirteçleri birebir aynı |
| Yıldız Technical University | M. Elif KARSLIGİL | Mine Elif Karsligil | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Yıldız Technical University | Songül Varlı | Songül Varlı | isim: exact / isim belirteçleri birebir aynı |
| Yıldız Technical University | Banu DİRİ | Banu Diri | isim: exact / isim belirteçleri birebir aynı |
| Dokuz Eylül University | Yalçın ÇEBİ | Yalçın Çebi | isim: exact / isim belirteçleri birebir aynı |
| Dokuz Eylül University | Derya BİRANT | Derya Birant | isim: exact / isim belirteçleri birebir aynı |
| Dokuz Eylül University | Gökhan DALKILIÇ | Gökhan Dalkılıç | isim: exact / isim belirteçleri birebir aynı |
| Imperial College London | Giuliano Casale | Giuliano Casale | isim: exact / isim belirteçleri birebir aynı |
| Imperial College London | Aldo Faisal | A. Aldo Faisal | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Imperial College London | Ben Glocker | Ben Glocker | isim: exact / isim belirteçleri birebir aynı |
| University of Oxford | Alessandro Abate | Alessandro Abate | isim: exact / isim belirteçleri birebir aynı |
| University of Oxford | Michael Bronstein | Michael M. Bronstein | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Oxford | Graham Cormode | Graham Cormode | isim: exact / isim belirteçleri birebir aynı |
| University of Cambridge | Crowcroft, Jon | Jon Crowcroft | isim: exact / isim belirteçleri aynı (sıra farklı) |
| University of Cambridge | Gunes, Hatice | Hatice Güneş | isim: exact / isim belirteçleri aynı (sıra farklı) |
| University of Cambridge | Keshav, Srinivasan | Srinivasan Keshav | isim: exact / isim belirteçleri aynı (sıra farklı) |
| University of Sheffield | Jon Barker | Jon Barker | isim: exact / isim belirteçleri birebir aynı |
| University of Sheffield | Guy Brown | Guy J. Brown | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Sheffield | Heidi Christensen | Heidi Christensen | isim: exact / isim belirteçleri birebir aynı |
| King's College London | Maxime Crochemore | Maxime Crochemore | isim: exact / isim belirteçleri birebir aynı |
| King's College London | Maribel Fernández | Maribel Fernández | isim: exact / isim belirteçleri birebir aynı |
| King's College London | Dov Gabbay | Dov M. Gabbay | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Nottingham | Christian Wagner | Christian Wagner | isim: exact / isim belirteçleri birebir aynı |
| University of Nottingham | Thorsten Altenkirch | Thorsten Altenkirch | isim: exact / isim belirteçleri birebir aynı |
| University of Nottingham | Steve Benford | Steve Benford | isim: exact / isim belirteçleri birebir aynı |
| University of Manchester | Sophia Ananiadou | Sophia Ananiadou | isim: exact / isim belirteçleri birebir aynı |
| University of Manchester | Riza Theresa Batista-Navarro | Riza Batista-Navarro | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Manchester | Davide Bertozzi | Davide Bertozzi | isim: exact / isim belirteçleri birebir aynı |
| University of Bath | Eamonn O’Neill | Eamonn J. O'Neill | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Bath | Guy McCusker | Guy McCusker | isim: exact / isim belirteçleri birebir aynı |
| University of Bath | Jason Alexander | Jason Alexander | isim: exact / isim belirteçleri birebir aynı |
| University of St Andrews | Ozgur Akgun | Özgür Akgün | isim: exact / isim belirteçleri birebir aynı |
| University of St Andrews | Dharini Balasubramaniam | Dharini Balasubramaniam | isim: exact / isim belirteçleri birebir aynı |
| University of St Andrews | Saleem Bhatti | Saleem Noel Bhatti | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Glasgow | Christos Anagnostopoulos | Christos B. Anagnostopoulos | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Glasgow | Stephen Brewster | Stephen Anthony Brewster | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Glasgow | Matthew Chalmers | Matthew Chalmers | isim: exact / isim belirteçleri birebir aynı |
| University of Exeter | Achim D. Brucker | Achim D. Brucker | isim: exact / isim belirteçleri birebir aynı |
| University of Exeter | Abhijit Chatterjee | Abhijit Chatterjee | isim: exact / isim belirteçleri birebir aynı |
| University of Exeter | Hang Dong | Hang Dong | isim: exact / isim belirteçleri birebir aynı |
| Princeton University | Ryan Adams | Ryan Prescott Adams | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Princeton University | Andrew Appel | Andrew W. Appel | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Princeton University | David August | David I. August | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Stanford University | Maneesh Agrawala | Maneesh Agrawala | isim: exact / isim belirteçleri birebir aynı |
| Stanford University | Alex Aiken | Alex Aiken | isim: exact / isim belirteçleri birebir aynı |
| Stanford University | Dan Boneh | Dan Boneh | isim: exact / isim belirteçleri birebir aynı |
| Harvard University | Hanspeter Pfister | Hanspeter Pfister | isim: exact / isim belirteçleri birebir aynı |
| Harvard University | Madhu Sudan | Madhu Sudan | isim: exact / isim belirteçleri birebir aynı |
| Harvard University | Milind Tambe | Milind Tambe | isim: exact / isim belirteçleri birebir aynı |
| California Institute of Technology | Aaron Ames | Aaron D. Ames | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| California Institute of Technology | Animashree (Anima) Anandkumar | Animashree Anandkumar | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| California Institute of Technology | Joel W. Burdick | Joel W. Burdick | isim: exact / isim belirteçleri birebir aynı |
| University of Chicago | László Babai | László Babai | isim: exact / isim belirteçleri birebir aynı |
| University of Chicago | Kyle Chard | Kyle Chard | isim: exact / isim belirteçleri birebir aynı |
| University of Chicago | Andrew A. Chien | Andrew A. Chien | isim: exact / isim belirteçleri birebir aynı |
| University of Pennsylvania | Chris Callison-Burch | Chris Callison-Burch | isim: exact / isim belirteçleri birebir aynı |
| University of Pennsylvania | Michael Kearns | Michael J. Kearns | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of Pennsylvania | Oleg Sokolsky | Oleg V. Sokolsky | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Cornell University | Kavita Bala | Kavita Bala | isim: exact / isim belirteçleri birebir aynı |
| Cornell University | Ken Birman | Ken Birman | isim: exact / isim belirteçleri birebir aynı |
| Cornell University | Mark Campbell | Mark Campbell | isim: exact / isim belirteçleri birebir aynı |
| University of California, Berkeley | Pieter Abbeel | Pieter Abbeel | isim: exact / isim belirteçleri birebir aynı |
| University of California, Berkeley | Ruzena Bajcsy | Ruzena K. Bajcsy | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| University of California, Berkeley | Peter Bartlett | Peter L. Bartlett | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Yale University | James Aspnes | James Aspnes | isim: exact / isim belirteçleri birebir aynı |
| Yale University | Joan Feigenbaum | Joan Feigenbaum | isim: exact / isim belirteçleri birebir aynı |
| Yale University | Holly Rushmeier | Holly Rushmeier | isim: exact / isim belirteçleri birebir aynı |
| Johns Hopkins University | Randal Burns | Randal C. Burns | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Johns Hopkins University | Mark Dredze | Mark H. Dredze | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Johns Hopkins University | Peter Kazanzides | Peter Kazanzides | isim: exact / isim belirteçleri birebir aynı |
| Columbia University | David Blei | David M. Blei | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Columbia University | Luca Carloni | Luca P. Carloni | isim: variant / soyadı aynı, ad belirteçleri uyumlu (baş harf/orta ad farkı) |
| Columbia University | Shih-Fu Chang | Shih‐Fu Chang | isim: exact / isim belirteçleri birebir aynı |

### Birleştirilmeyen şüpheli durumlar

- Reddedildi: `{"website_name": "William Dally", "openalex_name": "W.J. Dally", "university": "Stanford University", "reason": "yalnız baş harf/soyadı uyumu; destekleyici kanıt (ortak alan) yok"}`

## 7. Bilinen sınırlamalar

- OpenAlex'te unvan ve bölüm bilgisi yoktur; kimin bölüm kadrosunda olduğunu resmî web sitesi belirler.
- OpenAlex toplayıcısı her üniversitede sınırlı sayıda yazar tarar; çok büyük üniversitelerde bölüm hocalarının bir kısmı bu taramaya girmeyebilir.
- Bazı resmî sayfalarda araştırma alanı yazmaz; bu kişilerin alanı yalnızca eşleşirlerse OpenAlex'ten gelir.
- Eşleştirme yalnızca isimle yapılmaz: üniversite ve bölüm uyumu da aranır; birden fazla aday varsa birleştirme yapılmaz.
