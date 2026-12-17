# DLP ve Güvenli Doküman Risk Analizörü

**Yazılım Laboratuvarı I · Final Projesi**

Sentetik doküman üretimi, kural tabanlı hassas veri tespiti, risk skoru, karantina ve makine öğrenmesi sınıflandırmasını bir araya getiren, eğitim amaçlı bir Data Loss Prevention (DLP) analizörü.

> Bu proje gerçek bir kurumsal DLP ürünü değildir. Tüm veriler sentetiktir; gerçek kişi, kart veya kimlik bilgisi kullanılmamıştır.

## Takım

| Ad | Öğrenci No | Sorumluluk alanı | GitHub |
| :-- | :-- | :-- | :-- |
| Tahir Ulusoy | 251482037 | Tespit kuralları, risk skoru, makine öğrenmesi, web arayüzü | [TahirUlusoy](https://github.com/TahirUlusoy) |
| Fatma Çelik | 221450015 | Altyapı, dosya güvenliği, karantina, REST API, n8n bildirimi | [Fatma-Celik](https://github.com/Fatma-Celik) |
| Zuhal Güler | 221450053 | Sentetik veri, doküman okuyucu, veri analizi, web arayüzü | [ZuhalGuler](https://github.com/ZuhalGuler) |

## Proje Hakkında

Kurumlarda hassas verilerin (e-posta adresleri, telefon numaraları, kart benzeri numaralar, gizlilik etiketli belgeler) yanlış yerlerde tutulması veri sızıntısı riski oluşturur. Bu proje, bir klasördeki dokümanları güvenli şekilde tarayan, hassas veri içerip içermediğini tespit eden, risk puanı hesaplayan ve dokümanı izin verme, inceleme veya karantinaya alma kararını veren bir sistemdir.

Sistem iki yaklaşımı yan yana kullanır ve karşılaştırır:

- **Kural tabanlı analiz:** Regex kurallarıyla hassas veriyi bulur, 0–100 risk puanı ve karar üretir.
- **Makine öğrenmesi:** Dokümandan sayısal özellikler çıkarır ve SAFE / SENSITIVE sınıflandırması yapar.

## Özellikler

- 🛡️ **Güvenli dosya erişimi:** Path traversal, sembolik bağlantı, izinsiz uzantı ve boyut kontrolü
- 📄 **Çoklu format okuma:** TXT, CSV ve JSON dosyalarının ortak bir analiz formatına dönüştürülmesi
- 🔍 **Hassas veri tespiti:** E-posta, telefon, kart benzeri numara ve gizlilik anahtar kelimesi kuralları
- 📊 **Risk puanı ve karar:** 0–100 skor, LOW / MEDIUM / HIGH seviye, ALLOW / REVIEW / QUARANTINE kararı
- 🔒 **Karantina:** Riskli dosyaların üzerine yazmadan ayrı klasöre taşınması ve loglanması
- 🤖 **Makine öğrenmesi:** Random Forest ile SAFE / SENSITIVE sınıflandırması ve kurallarla karşılaştırma
- 📈 **Veri analizi:** Pandas ile risk dağılımı, veri türleri, dosya türleri ve kural istatistikleri
- 🌐 **REST API:** Tarama, olay listesi ve istatistik uç noktaları
- 🖥️ **Web arayüzü (ek):** Doküman tarama, kural kararı ve ML tahmininin yan yana gösterildiği sonuç ekranı, istatistikler ve geçmiş taramalar
- 🔔 **Bildirim (ek):** REVIEW ve QUARANTINE kararlarında n8n ile Telegram bildirimi

## Mimari

```mermaid
flowchart LR
    A[Dosya isteği] --> B[Dosya güvenliği<br/>security.py]
    B --> C[Doküman okuyucu<br/>parser.py]
    C --> D[Tespit kuralları<br/>rules.py]
    D --> E[Risk skoru ve karar<br/>scoring.py]
    C --> F[Özellik çıkarımı<br/>features.py]
    F --> G[ML tahmini<br/>ml_model.py]
    E --> H{Karar}
    G --> H
    H -->|QUARANTINE| I[Karantina<br/>quarantine.py]
    H --> J[Sonuç ve kayıt<br/>api.py]
    I --> J
```

| Modül | Görevi | Sahibi |
| :-- | :-- | :-- |
| `src/models.py` | Ortak veri yapıları (Document, Finding, ScanResult) | Fatma |
| `src/security.py` | Dosya güvenliği kontrolleri | Fatma |
| `src/quarantine.py` | Karantina işlemi ve loglama | Fatma |
| `src/api.py` | REST API | Fatma |
| `src/generator.py` | Sentetik veri üretimi | Zuhal |
| `src/parser.py` | TXT / CSV / JSON okuyucu | Zuhal |
| `src/analysis.py` | Pandas analizleri ve grafikler | Zuhal |
| `src/rules.py` | Hassas veri tespit kuralları | Tahir |
| `src/scoring.py` | Risk skoru ve karar motoru | Tahir |
| `src/features.py` | ML için özellik çıkarımı | Tahir |
| `src/ml_model.py` | Model eğitimi ve tahmin | Tahir |
| `src/compare.py` | Kural ve ML karşılaştırması | Tahir |

## Kullanılan Teknolojiler

| Alan | Teknoloji |
| :-- | :-- |
| Dil | Python 3 |
| Sentetik veri | Faker |
| Veri analizi | Pandas, Matplotlib |
| Makine öğrenmesi | scikit-learn (Random Forest) |
| REST API | FastAPI, Uvicorn |
| Test | pytest |
| Web arayüzü (ek) | Streamlit |
| Otomasyon (ek) | n8n, Telegram |
| Versiyon kontrolü | Git, GitHub (feature branch + Pull Request) |

## Kurulum ve Çalıştırma

```bash
git clone https://github.com/TahirUlusoy/FinalProjectSoftwareLabs-221450015-221450053-251482037.git
cd FinalProjectSoftwareLabs-221450015-221450053-251482037

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

| Komut | Ne yapar |
| :-- | :-- |
| `python -m pytest` | Tüm testleri çalıştırır |
| `python -m src.generator` | <!-- Zuhal: sentetik veri setini üretir --> |
| `python -m src.ml_model` | Modeli eğitir; `models/dlp_random_forest.joblib` ve `output/ml_egitim_sonuclari.json` dosyalarını üretir |
| `python -m src.compare` | İki yöntemi aynı test belgelerinde karşılaştırır; `output/karsilastirma_sonuclari.json` dosyasını üretir |
| `python -m src.analysis` | <!-- Zuhal: analizleri çalıştırır, grafikleri output/ klasörüne kaydeder --> |
| `uvicorn src.api:app --reload` | <!-- Fatma: API'yi başlatır, http://127.0.0.1:8000/docs --> |

## Veri Seti

<!-- Zuhal: üretim yöntemi, şablonlar, seed değeri, beş senaryo tipi, labels.csv sütunları -->

- Toplam **650** sentetik doküman (`data/documents/`), etiketler `data/labels.csv` dosyasında.
- Etiketler (SAFE / SENSITIVE) dokümanlar üretilirken yazılmıştır; DLP kurallarının çıktısından türetilmemiştir.

| Senaryo tipi | Açıklama | Doküman sayısı |
| :-- | :-- | :-- |
| Normal | Hassas veri içermeyen belgeler | <!-- --> |
| Tek tür | Tek bir hassas veri türü içeren belgeler | <!-- --> |
| Çoklu tür | Birden fazla hassas veri türü içeren belgeler | <!-- --> |
| Yanıltıcı | Hassas veriye benzeyen ama eşleşmemesi gereken belgeler | <!-- --> |
| Karışık | Normal ve hassas verinin birlikte bulunduğu belgeler | <!-- --> |

## Dosya Güvenliği

Her dosya okunmadan önce `validate_path()` fonksiyonundan geçer. Kontroller şu sırayla yapılır:

| Sıra | Kontrol | Başarısız olursa |
| :-: | :-- | :-- |
| 1 | Çözümlenmiş yol izin verilen klasörün (`data/documents`) içinde mi? (path traversal, mutlak yol) | `SecurityError` |
| 2 | Dosya sembolik bağlantı mı? | `SecurityError` |
| 3 | Dosya var mı? | `FileNotFoundError` |
| 4 | Uzantı `.txt`, `.csv` veya `.json` mı? | `SecurityError` |
| 5 | Boyut 2 MB'ın altında mı? | `SecurityError` |

**Tasarım kararları:**
- Klasör kontrolü metin karşılaştırmasıyla (`startswith`) değil, `Path.resolve()` ve `is_relative_to()` ile yapılır. Böylece `../` dizileri, mutlak yollar ve `documents_baska` gibi benzer adlı klasörler de yakalanır.
- Klasör kontrolü, dosyanın var olup olmadığına bakılmadan önce yapılır. Böylece izin verilen klasörün dışındaki dosyalar hakkında bilgi sızmaz.
- Hata mesajları sistem yollarını içermez.

## Tespit Kuralları ve Risk Skoru

<!-- Tahir: kural tablosu (Rule ID, ad, tür, severity), skor formülü, eşikler ve gerekçeleri, yanlış pozitif iyileştirmesi (Luhn) öncesi ve sonrası -->

| Risk puanı | Seviye | Karar |
| :-- | :-- | :-- |
| <!-- 0–? --> | LOW | ALLOW |
| <!-- ?–? --> | MEDIUM | REVIEW |
| <!-- ?–100 --> | HIGH | QUARANTINE |

## Karantina

QUARANTINE kararı alan dosyalar `quarantine_file()` ile `data/quarantine/` klasörüne taşınır.

- Karantina klasörü tarama klasöründen ayrıdır; karantinadaki dosyalar yeniden taranmaz.
- Aynı adlı bir dosya zaten varsa üzerine yazılmaz, sonuna sayı eklenir (`rapor_1.txt`).
- Her işlem dosya adı, risk puanı ve gerekçesiyle `output/quarantine.log` dosyasına yazılır. Hassas verinin kendisi loglanmaz.
- Taşıma başarısız olursa program çökmez; hata loglanır ve `None` döndürülür.

## Makine Öğrenmesi ve Yöntem Karşılaştırması

- **Kural tabanlı analiz:** `src/rules.py` ile hassas veri türlerini tespit eder ve `src/scoring.py` ile 0–100 risk puanı ve `ALLOW`, `REVIEW` veya `QUARANTINE` kararı üretir.
- **Makine öğrenmesi:** `src/features.py` ile belgelerden 16 sayısal özellik çıkarır ve `src/ml_model.py` içindeki Random Forest sınıflandırıcısı ile `SAFE` / `SENSITIVE` tahmini üretir.

Eğitim/test ayrımında `template_id` gruplaması kullanılır; aynı şablondan üretilen benzer belgeler iki kümeye birden düşmez. Karşılaştırmada kural tabanlı `ALLOW` kararı `SAFE`, `REVIEW` ve `QUARANTINE` kararları `SENSITIVE` olarak eşlenir.

### Sentetik veri setindeki sonuçlar

- Güncel veri seti: toplam **650** sentetik doküman (325 SAFE, 325 SENSITIVE); **23 şablon**. `template_id` bazlı ayrımla eğitimde **508**, testte **142** doküman kullanıldı (seed=42, 100 ağaç).
- **Rule-Based:** Accuracy, Precision, Recall, F1-score **%100** (142 sentetik test belgesi).
- **Random Forest:** Accuracy **%92,96**, Precision **%100**, Recall **%88,64**, F1-score **%93,98**. Model 88 hassas test belgesinin 10'unu `SAFE` olarak sınıflandırdı.
- Yöntemler arasında farklı tahmin sayısı: **10** (142 test belgesinde). Bu 10 fark, bu değerlendirmede modelin hassas belgeleri kaçırmasından kaynaklanıyor.
- **Farklı karar verilen ek örnek (test kümesinin dışında):** `toplanti_notlari_ornegi.txt` — `Toplantı notları. İletişim: ali@ornek.com`. **Kural:** 10 puan, LOW, ALLOW → SAFE. **Random Forest:** SENSITIVE. `email_count=1` ve `finding_type_count=1`; yeni modelde genel önem değerleri sırasıyla yaklaşık **%7,87** ve **%38,27**. E-posta çıkarılan alternatif cümlede tahmin SAFE'dir. Bu, olası bir açıklamadır; tek örneğin kesin nedeni değildir. Bu örnek 142 test belgesinin metriklerine dahil değildir.
- **Model dosyası:** `models/dlp_random_forest.joblib` Git'e eklenmiştir; API varsayılan olarak buradan yükler. `python -m src.ml_model` komutu modeli yeniden eğitir. Güvenilmeyen `.joblib` dosyaları yüklenmemelidir. Modellerin uyumluluğu için aynı scikit-learn sürümü kullanılmalıdır.

Bu sonuçlar yalnızca mevcut sentetik veri seti için geçerlidir; gerçek dünya performansını kanıtlamaz.

Detaylı yöntem, karışıklık matrisleri, sınırlılıklar ve yorumlar: [Model Karşılaştırma Raporu](docs/model_karsilastirma_raporu.md).

## Veri Analizi

<!-- Zuhal: dört analiz ve grafikleri -->

| Analiz | Grafik |
| :-- | :-- |
| Risk seviyesi dağılımı | <!-- ![](output/...png) --> |
| Hassas veri türü dağılımı | <!-- --> |
| Dosya türüne göre dağılım ve ortalama risk | <!-- --> |
| En sık tetiklenen kurallar | <!-- --> |

## REST API

<!-- Fatma: örnek istek ve yanıtlar, Swagger ekran görüntüleri -->

| Uç nokta | Açıklama |
| :-- | :-- |
| `POST /api/scan` | Belirtilen dosyayı tarar, risk puanı ve karar döndürür |
| `GET /api/incidents` | REVIEW ve QUARANTINE kararı alan kayıtları listeler |
| `GET /api/stats` | Toplam tarama, risk dağılımı, veri türleri, dosya türleri ve karar sayıları |

## Ek Özellikler

Aşağıdaki iki özellik proje tanımında zorunlu değildir; zorunlu kısım tamamlandıktan sonra eklenmiştir.

### Web Arayüzü

<!-- Zuhal ve Tahir: ekran görüntüleri, nasıl açılır -->

Streamlit ile geliştirilen arayüzde kullanıcı bir doküman seçer; kural tabanlı sistemin risk puanı ve kararı ile makine öğrenmesi modelinin tahmini yan yana gösterilir. Arayüz yalnızca REST API uç noktalarını kullanır; analiz motoruna ve modele ayrıca bağlanmaz.

### n8n Bildirimi

<!-- Fatma: n8n akışının ekran görüntüsü, Telegram mesaj örneği -->

REVIEW veya QUARANTINE kararı verildiğinde API bir n8n webhook'unu çağırır, n8n akışı da Telegram'a bildirim gönderir.

- Webhook adresi `.env` dosyasında tutulur, repoya eklenmez.
- Bildirimde yalnızca dosya adı, risk puanı ve karar bulunur; hassas verinin kendisi gönderilmez.
- Webhook çağrısı başarısız olursa tarama yine tamamlanır.

## Testler

```bash
python -m pytest
```

| Test dosyası | Kapsam | Sahibi |
| :-- | :-- | :-- |
| `test_models.py` | Ortak veri yapıları | Fatma |
| `test_security.py` | Path traversal, mutlak yol, uzantı, boyut, olmayan dosya | Fatma |
| `test_quarantine.py` | Taşıma, üzerine yazmama, hata durumunda çökmeme | Fatma |
| `test_generator.py` | Sentetik veri üretimi | Zuhal |
| `test_parser.py` | TXT / CSV / JSON okuma, bozuk dosyalar | Zuhal |
| `test_rules.py` | Tespit kuralları | Tahir |
| `test_scoring.py` | Risk puanı ve karar | Tahir |
| `test_features.py` | Özellik çıkarımı | Tahir |
| `test_ml_model.py` | Model eğitimi ve tahmin | Tahir |
| `test_compare.py` | Kural ve ML karşılaştırması | Tahir |

## Bilinen Sınırlılıklar

<!-- Zuhal toplar, herkes kendi alanını ekler -->

- Sonuçlar sentetik veri setine dayanır; gerçek dünya performansını göstermez.
- Luhn kontrolü bir numaranın gerçek bir kart olduğunu kanıtlamaz, yalnızca biçimsel geçerliliğini gösterir.
- <!-- -->

---

# Branch'ler ve Katkılar

Her ekip üyesi kendi branch'inde, kendi modül dosyaları üzerinde çalıştı. Değişiklikler Pull Request ile, bir ekip arkadaşının onayından sonra `main`'e alındı; `main`'e doğrudan push yapılmadı. Dosya sahipliği net olduğu için merge sırasında conflict çıkmadı.

📅 [Proje planı, Gantt şeması ve görev dağılımı](docs/PROJE_PLANI.md)

<!-- GitHub → Insights → Network grafiğinin ekran görüntüsü -->

<details>
<summary><b>Tahir Ulusoy → tahirBranch</b></summary>
<br>

**Alan:** Tespit kuralları, risk skoru, makine öğrenmesi, web arayüzü

| İş paketi | Yapılanlar | Dosyalar |
| :-- | :-- | :-- |
| Hassas veri tespit motoru | E-posta, telefon, kart benzeri numara ve gizlilik anahtar kelimesi kuralları | `src/rules.py` |
| Yanlış pozitif analizi | <!-- Luhn kontrolü, öncesi ve sonrası karşılaştırması --> | `src/rules.py` |
| Risk puanı ve karar motoru | 0–100 risk puanı, karar eşikleri ve gerekçeleri | `src/scoring.py` |
| Makine öğrenmesi modeli | 16 sayısal özellik, Random Forest sınıflandırıcısı | `src/features.py`, `src/ml_model.py` |
| Model ve kural karşılaştırması | Metrikler, karışıklık matrisi, `template_id` gruplu eğitim/test ayrımı | `src/compare.py` |
| Web arayüzü (ek, Zuhal ile) | <!-- ML tahmininin ve kural kararının arayüzde gösterilmesi --> | <!-- --> |

**Testler:** `test_rules.py`, `test_scoring.py`, `test_features.py`, `test_ml_model.py`, `test_compare.py`

<!-- Görseller: karışıklık matrisi, özellik önem grafiği, arayüzde ML tahmini -->

</details>

<details>
<summary><b>Fatma Çelik → fatmaBranch</b></summary>
<br>

**Alan:** Altyapı, dosya güvenliği, karantina, REST API, n8n bildirimi

| İş paketi | Yapılanlar | Dosyalar |
| :-- | :-- | :-- |
| Proje ortamı | Klasör yapısı, `.gitignore`, `requirements.txt`, pytest ayarları, ortak veri modelleri | `src/models.py`, `pytest.ini` |
| Dosya güvenliği | Path traversal, mutlak yol, sembolik bağlantı, uzantı ve boyut kontrolü | `src/security.py` |
| Karantina | Üzerine yazmadan taşıma, loglama, hata durumunda çökmeme | `src/quarantine.py` |
| REST API | <!-- /api/scan, /api/incidents, /api/stats --> | `src/api.py` |
| n8n bildirimi (ek) | <!-- REVIEW ve QUARANTINE kararlarında Telegram bildirimi --> | <!-- --> |

**Testler:** `test_models.py`, `test_security.py`, `test_quarantine.py` <!-- , test_api.py -->

<!-- Görseller: Swagger ekranı, n8n akışı, Telegram bildirimi -->

</details>

<details>
<summary><b>Zuhal Güler → zuhalBranch</b></summary>
<br>

**Alan:** Sentetik veri, doküman okuyucu, veri analizi, web arayüzü

| İş paketi | Yapılanlar | Dosyalar |
| :-- | :-- | :-- |
| Sentetik veri seti | 650 doküman, beş senaryo tipi, `labels.csv` | `src/generator.py`, `data/` |
| Doküman okuyucu | TXT, CSV ve JSON okuma, bozuk dosya kontrolü | `src/parser.py` |
| Veri analizi | <!-- Pandas ile dört analiz ve grafikler --> | `src/analysis.py` |
| Web arayüzü (ek, Tahir ile) | <!-- Streamlit ile tarama, sonuç, istatistik ve geçmiş ekranları --> | <!-- --> |

**Testler:** `test_generator.py`, `test_parser.py`

<!-- Görseller: analiz grafikleri, web arayüzü ekranları -->

</details>

---

## LLM / AI Kullanımı

<!-- Herkes kendi satırını doldurur -->

| Ekip üyesi | Ne için kullanıldı | Çıktı nasıl doğrulandı |
| :-- | :-- | :-- |
| Fatma | <!-- örn. modül tasarımını adım adım öğrenme, test senaryoları --> | <!-- örn. her fonksiyon elle denendi, pytest ile doğrulandı --> |
| Tahir | <!-- --> | <!-- --> |
| Zuhal | <!-- --> | <!-- --> |

---

## Proje Değerlendirmesi

### Ne iyi gitti? ✅

- Ortak veri yapıları (`models.py`) ilk gün belirlendi; herkes aynı sözleşmeye göre paralel çalıştı, kimse kimseyi beklemedi.
- Herkes kendi branch'inde ve kendi dosyalarında çalıştığı için merge sırasında conflict çıkmadı.
- Her modül testleriyle birlikte yazıldı; birleştirmelerden sonra tüm testlerin geçtiği doğrulandı.
- <!-- -->

### Ne kötü gitti? ❌

- <!-- -->

### Bir dahaki sefere ne yapardık? 🔧

- <!-- -->