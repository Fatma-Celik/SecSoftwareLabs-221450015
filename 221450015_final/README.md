# DLP ve Güvenli Doküman Risk Analizörü

**Yazılım Laboratuvarı I · Final Projesi**

Dokümanları güvenli şekilde tarayıp hassas veri (e-posta, telefon, kart benzeri numara, gizlilik etiketi) arayan, 0–100 risk puanı hesaplayan ve **ALLOW / REVIEW / QUARANTINE** kararı veren eğitim amaçlı bir DLP sistemi. Kural tabanlı analiz ile makine öğrenmesi yan yana çalışır.

> Tüm veriler sentetiktir; gerçek kişi, kart veya kimlik bilgisi kullanılmamıştır.

## Takım

| Ad | Öğrenci No | GitHub | Branch |
| :-- | :-- | :-- | :-- |
| Tahir Ulusoy | 251482037 | [TahirUlusoy](https://github.com/TahirUlusoy) | `tahirBranch` |
| Fatma Çelik | 221450015 | [Fatma-Celik](https://github.com/Fatma-Celik) | `fatmaBranch` |
| Zuhal Güler | 221450053 | [ZuhalGuler](https://github.com/ZuhalGuler) | `zuhalBranch` |

## Görev Dağılımı

```mermaid
flowchart TD
    P(["DLP Risk Analizörü"])
    P --> T["<b>Tahir</b><br/>Tespit kuralları<br/>Yanlış pozitif analizi<br/>Risk skoru ve karar<br/>ML modeli<br/>Kural ve ML karşılaştırması<br/>Web arayüzü"]
    P --> F["<b>Fatma</b><br/>Proje ortamı<br/>Dosya güvenliği<br/>Karantina<br/>REST API<br/>n8n bildirimi"]
    P --> Z["<b>Zuhal</b><br/>Sentetik veri seti<br/>Doküman okuyucu<br/>Veri analizi<br/>Web arayüzü"]

    classDef root fill:#1d232b,stroke:#1d232b,color:#fff
    classDef tahir fill:#fdf0e4,stroke:#e07b1f,color:#1d232b
    classDef fatma fill:#e8f0fc,stroke:#2f6fd6,color:#1d232b
    classDef zuhal fill:#e6f5ec,stroke:#2e9d5b,color:#1d232b
    class P root
    class T tahir
    class F fatma
    class Z zuhal
```

## Mimari

```mermaid
flowchart LR
    A[Dosya] --> B[Güvenlik] --> C[Okuyucu]
    C --> D[Kurallar ve skor]
    C --> E[ML tahmini]
    D --> G{Karar}
    E --> G
    G -->|QUARANTINE| H[Karantina]
    G -->|REVIEW / QUARANTINE| I[n8n → Telegram]
    G --> J[API → Arayüz]
```

## Kurulum

```bash
git clone https://github.com/TahirUlusoy/FinalProjectSoftwareLabs-221450015-221450053-251482037.git
cd FinalProjectSoftwareLabs-221450015-221450053-251482037

python -m venv venv
venv\Scripts\activate            # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

Her program ayrı bir terminalde çalışır. Her yeni terminalde önce `venv\Scripts\activate`.

| Terminal | Komut | Adres |
| :-: | :-- | :-- |
| 1 | `uvicorn src.api:app --reload` | API: http://127.0.0.1:8000/docs |
| 2 | `streamlit run src/app.py` | Arayüz: http://127.0.0.1:8501 |
| 3 *(isteğe bağlı)* | `npx n8n` | n8n: http://localhost:5678 |

**Telegram bildirimi (isteğe bağlı):** n8n'de `n8n/dlp_bildirim_workflow.json` dosyasını içe aktarın, Telegram düğümüne kendi bot token'ınızı ve chat ID'nizi girip akışı aktif edin. Ardından `.env.example` dosyasını `.env` olarak kopyalayıp API'yi yeniden başlatın. `.env` yoksa sistem bildirimsiz çalışır.

> n8n `SQLite package has not been found installed` hatası verirse (npm 12 kurulum betiklerini engeller): `cd $env:LOCALAPPDATA\npm-cache\_npx\<klasör>` → `npm install-scripts approve sqlite3` → `npm rebuild sqlite3`

**Diğer komutlar:**

| Komut | Ne yapar |
| :-- | :-- |
| `python -m pytest` | Tüm testleri çalıştırır |
| `python -m src.ml_model` | Modeli yeniden eğitir |
| `python -m src.compare` | Kural ve ML'i karşılaştırır |
| `python -m src.analysis` | Analiz grafiklerini `output/` klasörüne üretir |
| `python -m src.generator` | Sentetik veri setini yeniden üretir |

**Denemeden sonra:** QUARANTINE kararı alan dosyalar karantinaya taşınır. Veri setini eski haline getirmek için:

```bash
git restore data/documents
del data\documents\yuklenen_*
```

## Veri Seti

- **650** sentetik doküman (`data/documents/`): **325 SAFE**, **325 SENSITIVE**; TXT, CSV ve JSON biçimlerinde, farklı uzunluklarda.
- **Üretim:** Python Faker (`tr_TR`) ve 23 şablon (`src/generator.py`). **Seed 42**; aynı seed ile aynı veri seti yeniden üretilir.
- **Etiketleme:** Etiketler üretim sırasında şablona göre yazıldı, kuralların çıktısından türetilmedi. `data/labels.csv` sütunları: `filename`, `label`, `template_id`, `scenario_type`, `false_positive`.

| Senaryo | İçerik | Etiket | Doküman |
| :-- | :-- | :-: | :-: |
| `normal` | Hassas veri yok | SAFE | 163 |
| `tek_tur` | Tek bir hassas veri türü | SENSITIVE | 109 |
| `coklu_tur` | Birden fazla hassas veri türü | SENSITIVE | 108 |
| `benzer` | Hassas veriye benzeyen ama hassas olmayan değerler | SAFE | 162 |
| `karisik` | Çoğu normal, arada hassas değer | SENSITIVE | 108 |

**Yanlış pozitif örnekleri:** `benzer` senaryosunda 50 doküman hassas değil ama kurallar yakalıyor: firmanın `info@` adresi ve santral numarası, "Internal Audit" birim adı, `4111 1111 1111 1111` gibi test kartları (`false_positive=1`).

## Risk Skoru ve Kararlar

**Puanlama:** Her veri türü için bulgu başına puan verilir; aynı türden en fazla 3 bulgu puana katılır. Birden fazla veri türü varsa +15 eklenir. Skor 100 ile sınırlıdır.

| Veri türü | Bulgu başına puan |
| :-- | :-: |
| E-posta | 10 |
| Telefon | 15 |
| Gizlilik kelimesi | 20 |
| Kart benzeri numara | 35 |

| Risk puanı | Seviye | Karar |
| :-- | :-- | :-- |
| 0–29 | LOW | ALLOW |
| 30–69 | MEDIUM | REVIEW |
| 70–100 | HIGH | QUARANTINE |

**Eşiklerin gerekçesi:**
- **Tek bir zayıf sinyal ALLOW kalır.** Bir e-posta (10) ya da yalnızca bir gizlilik kelimesi (20) inceleme gerektirmez. Proje tanımı da normal bir metinde e-posta geçmesinin veya yalnızca CONFIDENTIAL kelimesinin otomatik yüksek risk sayılmaması gerektiğini söyler.
- **Tek bir güçlü sinyal ya da iki zayıf sinyal REVIEW'a düşer.** Tek bir kart benzeri numara (35) ya da e-posta ile telefon birlikte (10 + 15 + 15 = 40) bir insanın bakması gereken durumlardır.
- **Güçlü sinyallerin birlikte bulunması QUARANTINE'e götürür.** Kart benzeri numara ile gizlilik kelimesi birlikte (35 + 20 + 15 = 70) ya da birden fazla kart numarası (2 × 35 = 70) yüksek risktir.
- Kart benzeri numara, sızması doğrudan maddi zarara yol açabileceği için en yüksek ağırlığı alır. E-posta, iş belgelerinde sık geçtiği için en düşük ağırlığı alır.
- Aynı türden en fazla 3 bulgunun sayılması, tek bir türün çok tekrar etmesinin skoru tek başına şişirmesini önler.

**Kural tabanlı sistemde SENSITIVE:** ALLOW kararı SAFE, REVIEW ve QUARANTINE kararları SENSITIVE olarak kabul edilir.

Ayrıntılar: [Risk Politikası](docs/risk_politikasi.md) · [Model Karşılaştırma Raporu](docs/model_karsilastirma_raporu.md)

## Testler

```bash
python -m pytest
```

| Proje tanımındaki test senaryosu | Testler |
| :-- | :-- |
| Normal dokümanın doğru analizi | `test_api.py`, `test_parser.py` |
| E-posta, telefon, kart ve gizlilik kuralları | `test_rules.py` |
| Birden fazla veri türünde skor hesaplama | `test_scoring.py` |
| LOW / MEDIUM / HIGH için doğru karar | `test_scoring.py` |
| QUARANTINE dosyasının karantinaya taşınması | `test_quarantine.py` |
| Path traversal ve mutlak yol engeli | `test_security.py`, `test_api.py` |
| İzinsiz uzantı (415), boyut aşımı (413), bozuk içerik (422) | `test_security.py`, `test_api.py`, `test_parser.py` |
| Yanlış pozitiflerin değerlendirilmesi | `test_rules.py` |
| Kural ve ML'in farklı sonuç verdiği durum | `test_compare.py` |
| API sonuçlarının incidents ve stats'ta görünmesi | `test_api.py` |

Testler yalnızca sentetik ve geçici dosyalarla çalışır; gerçek veri setini değiştirmez ve Telegram'a bildirim göndermez.

---

# Branch'ler

<details>
<summary><b>Tahir Ulusoy → tahirBranch</b></summary>
<br>

- **Tespit kuralları:** e-posta, telefon, kart benzeri numara, gizlilik kelimesi
- **Yanlış pozitif:** kart kuralına Luhn kontrolü
- **Risk skoru ve karar:** 0–100 puan ve karar eşikleri
- **ML modeli:** 16 özellik, Random Forest. Eğitim ve test ayrımı şablona göre (`template_id`); 508 eğitim, 142 test belgesi. Model: `models/dlp_random_forest.joblib`
- **Sonuçlar (142 test belgesi):**

  | Yöntem | Accuracy | Precision | Recall | F1 |
  | :-- | :-: | :-: | :-: | :-: |
  | Kural tabanlı | %100 | %100 | %100 | %100 |
  | Random Forest | %92,96 | %100 | %88,64 | %93,98 |

- **Farklı karar verilen örnekler:** test kümesinde 10 belge (model hassas belgeleri SAFE saydı). Ek örnek: `Toplantı notları. İletişim: ali@ornek.com` → kural ALLOW, model SENSITIVE.
- **Web arayüzü** (Zuhal ile)

<!-- Görseller: docs/images/tahir/
![Karışıklık matrisi](docs/images/tahir/karisiklik_matrisi.png)
![Özellik önemleri](docs/images/tahir/ozellik_onemi.png)
-->

</details>

<details>
<summary><b>Fatma Çelik → fatmaBranch</b></summary>
<br>

- **Proje ortamı:** klasör yapısı, ortak veri modelleri
- **Dosya güvenliği:** path traversal, symlink, izinli uzantılar (`.txt`, `.csv`, `.json`), 2 MB sınırı
- **Karantina:** riskli dosyalar üzerine yazılmadan `data/quarantine/` klasörüne taşınır; kural kimlikleri ve skor loglanır
- **REST API:**

  | Uç nokta | İş |
  | :-- | :-- |
  | `POST /api/scan` | Dosyayı tarar |
  | `POST /api/upload` | Dosya yükleyip tarar |
  | `GET /api/documents` | Taranabilir dosyalar |
  | `GET /api/results/{dosya}` | Bir dosyanın son sonucu |
  | `GET /api/incidents` | REVIEW ve QUARANTINE kayıtları |
  | `GET /api/stats` | İstatistikler |

  Hata kodları: klasör dışı / symlink **403**, dosya yok **404**, boyut aşımı **413**, izinsiz uzantı **415**, bozuk içerik **422**.

- **n8n bildirimi:** REVIEW ve QUARANTINE kararlarında Telegram'a uyarı; uyarıdaki link arayüzde dosyanın sonucunu açar

![API](docs/images/fatma/swagger.png)
![n8n akışı](docs/images/fatma/n8n_akis.png)
![Telegram bildirimi](docs/images/fatma/telegram_bildirim.png)

</details>

<details>
<summary><b>Zuhal Güler → zuhalBranch</b></summary>
<br>

- **Sentetik veri:** 650 doküman, 23 şablon, 5 senaryo (ayrıntılar: [Veri Seti](#veri-seti))
- **Doküman okuyucu:** TXT, CSV, JSON ortak `Document` biçimine çevrilir; bozuk dosyalar kontrollü reddedilir (`INVALID_JSON`, `INVALID_CSV`, `ENCODING_ERROR`, `CONTENT_MISMATCH`, `EMPTY_FILE`, `UNSUPPORTED_TYPE`). Örnekler: `data/bozuk/`
- **Veri analizi:** risk dağılımı, veri türleri, dosya türleri, en sık tetiklenen kurallar (`output/`). 650 dokümanda LOW %57,1, MEDIUM %18,2, HIGH %24,8; en sık tetiklenen kural e-posta (155 doküman)
- **Web arayüzü** (Tahir ile): Streamlit, yalnızca API'yi çağırır; dosya seçme veya yükleme, sonuç, istatistik grafikleri, olaylar tablosu, `?file=` ile doğrudan sonuç

![Risk dağılımı](docs/images/zuhal/1_risk_seviyesi_dagilimi.png)
![Veri türü dağılımı](docs/images/zuhal/2_hassas_veri_turu_dagilimi.png)
![Dosya türüne göre risk](docs/images/zuhal/3_dosya_turune_gore_risk.png)
![En sık tetiklenen kurallar](docs/images/zuhal/4_en_sik_tetiklenen_kurallar.png)

</details>

---

## Bilinen Sınırlılıklar

- Sonuçlar sentetik veriye dayanır; gerçek dünya başarısını göstermez.
- Luhn kontrolü bir numaranın gerçek kart olduğunu kanıtlamaz.
- Kurallar bağlamı bilmez: herkese açık kurumsal adresler, çağrı merkezi numaraları ve test kartları da hassas sayılır.
- Gizlilik kuralı yalnızca İngilizce kelimeleri tanır; Türkçe "GİZLİ" yakalanmaz.
- Gizlenmiş biçimler yakalanmaz (ör. `ali [at] posta.com`).
- Tarama geçmişi bellekte tutulur; API yeniden başlayınca sıfırlanır.
- Model scikit-learn 1.8.0 ile kaydedildi; farklı sürümde uyarı verebilir.

## LLM / AI Kullanımı

| Ekip üyesi | Ne için | Nasıl doğrulandı |
| :-- | :-- | :-- |
| Tahir | Hassas veri tespit kurallarını, risk puanlama sistemini ve makine öğrenmesi modelini geliştirirken öneriler almak | Öneriler incelenerek örnek belgeler üzerinde denendi |
| Fatma | Modülleri adım adım öğrenerek yazmak, hataları anlamak, test senaryoları | Her fonksiyon önce elle denendi, ardından pytest ile doğrulandı |
| Zuhal | Veri üreticisi, okuyucu, analiz ve arayüz modüllerini adım adım öğrenerek yazmak; hataların sebeplerini anlamak | Her modül kendi bilgisayarında denendi, pytest ile doğrulandı; etiketlerin kurallarla uyuştuğu testle kontrol edildi |