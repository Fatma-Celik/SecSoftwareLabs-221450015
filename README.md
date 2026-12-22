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

## Risk Kararları

## Risk Kararları

| Risk puanı | Seviye | Karar |
| :-- | :-- | :-- |
| 0–29 | LOW | ALLOW |
| 30–69 | MEDIUM | REVIEW |
| 70–100 | HIGH | QUARANTINE |

Eşiklerin gerekçesi ve model sonuçları: [Model Karşılaştırma Raporu](docs/model_karsilastirma_raporu.md)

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
- **Karantina:** riskli dosyalar üzerine yazılmadan `data/quarantine/` klasörüne taşınır ve loglanır
- **REST API:**

  | Uç nokta | İş |
  | :-- | :-- |
  | `POST /api/scan` | Dosyayı tarar |
  | `POST /api/upload` | Dosya yükleyip tarar |
  | `GET /api/documents` | Taranabilir dosyalar |
  | `GET /api/results/{dosya}` | Bir dosyanın son sonucu |
  | `GET /api/incidents` | REVIEW ve QUARANTINE kayıtları |
  | `GET /api/stats` | İstatistikler |

- **n8n bildirimi:** REVIEW ve QUARANTINE kararlarında Telegram'a uyarı; uyarıdaki link arayüzde dosyanın sonucunu açar

![API](docs/images/fatma/swagger.png)
![n8n akışı](docs/images/fatma/n8n_akis.png)
![Telegram bildirimi](docs/images/fatma/telegram_bildirim.png)

</details>

<details>
<summary><b>Zuhal Güler → zuhalBranch</b></summary>
<br>

- **Sentetik veri:** 650 doküman (325 SAFE, 325 SENSITIVE), TXT / CSV / JSON. Faker (`tr_TR`), seed 42. 23 şablon, 5 senaryo:
 
  | Senaryo | İçerik | Etiket | Doküman |
  | :-- | :-- | :-: | :-: |
  | `normal` | Hassas veri yok | SAFE | 163 |
  | `tek_tur` | Tek bir hassas veri türü | SENSITIVE | 109 |
  | `coklu_tur` | Birden fazla hassas veri türü | SENSITIVE | 108 |
  | `benzer` | Hassas veriye benzeyen ama hassas olmayan değerler | SAFE | 162 |
  | `karisik` | Çoğu normal, arada hassas değer | SENSITIVE | 108 |
 
- **Etiketleme:** etiketler üretim sırasında şablona göre yazıldı, kuralların çıktısından türetilmedi (`data/labels.csv`: `filename`, `label`, `template_id`, `scenario_type`, `false_positive`)
- **Yanlış pozitif örnekleri:** `benzer` senaryosunda 50 doküman hassas değil ama kurallar yakalıyor: firmanın `info@` adresi ve santral numarası, "Internal Audit" birim adı, `4111 1111 1111 1111` gibi test kartları (`false_positive=1`)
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
- Tarama geçmişi bellekte tutulur; API yeniden başlayınca sıfırlanır.
- Kurallar bağlamı bilmez: herkese açık kurumsal adresler, çağrı merkezi numaraları ve test   kartları da hassas sayılır.
- Gizlilik kuralı yalnızca İngilizce kelimeleri tanır; Türkçe "GİZLİ" yakalanmaz.
- Gizlenmiş biçimler yakalanmaz (ör.`ali [at] posta.com`).

## LLM / AI Kullanımı

| Ekip üyesi | Ne için | Nasıl doğrulandı |
| :-- | :-- | :-- |
| Tahir | Hassas veri tespit kurallarını, risk puanlama sistemini ve makine öğrenmesi modelini geliştirirken öneriler almak için kullanıldı. | Öneriler incelenerek örnek belgeler üzerinde denendi . |
| Fatma | Modülleri adım adım öğrenerek yazmak, hataları anlamak, test senaryoları | Her fonksiyon önce elle denendi, ardından pytest ile doğrulandı |
| Zuhal | Veri üreticisi, okuyucu, analiz ve arayüz modüllerini adım adım öğrenerek yazmak;  hataların sebeplerini anlamak| Her modül kendi bilgisayarımda denendi, pytest ile doğrulandı; etiketlerin kurallarla uyuştuğu testle kontrol edildi |