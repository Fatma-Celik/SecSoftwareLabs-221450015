# İş Paketi 11 — Kural Tabanlı Sistem ve Makine Öğrenmesi Karşılaştırma Raporu

## 1. Amaç ve kapsam

Bu rapor, DLP (Data Loss Prevention) doküman risk analizöründeki **kural tabanlı (Rule-Based)** yöntem ile **Random Forest** sınıflandırıcısının aynı test belgeleri üzerindeki performansını karşılaştırır. Karşılaştırma, Zuhal tarafından oluşturulan **650 sentetik doküman** ve `data/labels.csv` etiketleri üzerinden yapılmıştır. Kullanılan sınıflar `SAFE` ve `SENSITIVE` olarak tanımlanmıştır.

Bu çalışma bir **sentetik veri değerlendirmesidir**. Bulgular, gerçek belgelerde veya farklı veri kaynaklarında aynı başarının sağlanacağını göstermez.

## 2. Kullanılan modüller

| Dosya | Görevi |
|---|---|
| `src/parser.py` | TXT, CSV ve JSON dosyalarını ortak `Document` yapısında okur. |
| `src/rules.py` | E-posta, telefon, kart benzeri numara ve gizlilik anahtar sözcükleri için kural tabanlı bulgular üretir. |
| `src/scoring.py` | Bulguları risk puanına ve `ALLOW`, `REVIEW`, `QUARANTINE` kararlarına dönüştürür. |
| `src/features.py` | Belgelerden ML için 16 sayısal özellik çıkarır. |
| `src/ml_model.py` | Random Forest modelini eğitir; test metriklerini ve model dosyasını üretir. |
| `src/compare.py` | İki yöntemi aynı test belgelerinde değerlendirip sonuçları JSON olarak kaydeder. |

## 3. Veri seti ve eğitim/test ayrımı

| Açıklama | Değer |
|---|---:|
| Toplam doküman | 650 |
| Eğitim dokümanı | 510 |
| Ortak test dokümanı | 140 |
| Test kümesindeki `SAFE` | 114 |
| Test kümesindeki `SENSITIVE` | 26 |
| Bölme yöntemi | `GroupShuffleSplit` |
| Gruplama alanı | `template_id` |
| Rastgelelik tohumu | `42` |
| Random Forest ağaç sayısı | 100 |

`GroupShuffleSplit` ile aynı `template_id` değerine sahip dokümanlar eğitim ve test kümelerine birlikte dağıtılmaz. Çalıştırma çıktısında eğitim ve test şablonlarının ortak olmadığı doğrulanmıştır (`False`). Model girdileri, `src/features.py` tarafından üretilen sayısal özelliklerdir; `label`, `template_id`, `scenario_type` ve dosya adı doğrudan model özelliği olarak verilmez.

**Sınırlama:** Şablon bazlı ayrım, aynı şablonun iki kümede bulunmasını önlese de sentetik veri üretim yönteminden kaynaklanan tüm benzerlikleri veya yanlılıkları ortadan kaldırdığı anlamına gelmez. Ayrıca tek bir bölmeyle alınan sonuçlar farklı bölmelerdeki değişkenliği göstermeyebilir.

## 4. Değerlendirme yöntemi

**Random Forest:** Test belgelerinin her biri `SAFE` veya `SENSITIVE` olarak tahmin edilir.

**Rule-Based:** `src.scoring.assess_document()` ile hesaplanan DLP kararları, ikili sınıflandırmayla karşılaştırılabilmesi için aşağıdaki şekilde eşlenir:

| DLP kararı | Değerlendirme etiketi |
|---|---|
| `ALLOW` | `SAFE` |
| `REVIEW` | `SENSITIVE` |
| `QUARANTINE` | `SENSITIVE` |

Bu eşleme **karşılaştırma için belirlenmiş bir politikadır**. `REVIEW`, kesin olarak hassas içerik olduğu anlamına gelmez; insan incelemesi gerektiren bir aksiyondur. Karar türlerinin üçlü ayrımı, ikili metriklerde korunmaz.

Her iki yöntem **aynı 140 test dokümanında** değerlendirilmiştir. Pozitif sınıf `SENSITIVE` seçilmiştir. Hesaplanan metrikler:

- **Accuracy:** Tüm test örnekleri içinde doğru sınıflandırılanların oranı.
- **Precision:** `SENSITIVE` tahmin edilenlerin gerçekten `SENSITIVE` olan oranı.
- **Recall:** Gerçek `SENSITIVE` dokümanların tespit edilen oranı.
- **F1-score:** Precision ve Recall değerlerinin harmonik ortalaması.

## 5. Deney sonuçları

Çalıştırılan komutlar:

```bash
python -m pytest
python -m src.ml_model
python -m src.compare
```

**Otomatik test durumu:** Güncel `main` sürümünde kullanıcı Windows üzerinde `167 passed` sonucunu doğrulamıştır. Bu değişiklikte **7 yeni regresyon testi** eklenmiştir; güncel sürümde **174 test** bulunur. Tam test sonucunun Windows ortamında yeniden doğrulanması gerekir.

### 5.1. Metrik karşılaştırması

| Metrik | Rule-Based | Random Forest |
|---|---:|---:|
| Accuracy | 1.0000 (%100) | 1.0000 (%100) |
| Precision (`SENSITIVE`) | 1.0000 (%100) | 1.0000 (%100) |
| Recall (`SENSITIVE`) | 1.0000 (%100) | 1.0000 (%100) |
| F1-score (`SENSITIVE`) | 1.0000 (%100) | 1.0000 (%100) |

**İki yöntem arasında farklı tahmin sayısı (140 test dokümanı):** `0`. Test kümesinden bağımsız olarak aşağıdaki ek sentetik örnekte **1 farklı karar** gösterilmiştir. Bu ek örnek, standart metriklerin paydasına katılmamıştır.

### 5.2. Karışıklık matrisleri

Etiket sırası: `[SAFE, SENSITIVE]`. Satırlar **gerçek**, sütunlar **tahmin edilen** etiketleri gösterir.

**Rule-Based:**

| Gerçek \ Tahmin | SAFE | SENSITIVE |
|---|---:|---:|
| SAFE | 114 | 0 |
| SENSITIVE | 0 | 26 |

**Random Forest:**

| Gerçek \ Tahmin | SAFE | SENSITIVE |
|---|---:|---:|
| SAFE | 114 | 0 |
| SENSITIVE | 0 | 26 |

Bu test kümesinde iki yöntem için de **0 yanlış pozitif** ve **0 yanlış negatif** gözlemlenmiştir.

### 5.3. Rule-Based karar dağılımı

| Karar | Doküman sayısı |
|---|---:|
| `ALLOW` | 114 |
| `REVIEW` | 17 |
| `QUARANTINE` | 9 |
| **Toplam** | **140** |

Bu kararlar, yukarıdaki ikili sınıflandırma eşlemesinde sırasıyla `SAFE`, `SENSITIVE`, `SENSITIVE` olarak değerlendirilmiştir. Bu nedenle `17 + 9 = 26` hassas doküman tahmini vardır.

## 6. Farklı karar verilen ek örnek ve özellik önemleri

**Ek belge (`toplanti_notlari_ornegi.txt`):**

```text
Toplantı notları. İletişim: ali@ornek.com
```

| Yöntem | Sonuç |
|---|---|
| Rule-Based | E-posta tespit sayısı 1 → **10/100**, **LOW**, **ALLOW** → **SAFE** |
| Random Forest | **SENSITIVE** |
| Değerlendirme | **Farklı karar**; standart 140 test dokümanının dışında gösterim örneği |

Random Forest'ın `feature_importances_` değerlerinde, **`finding_type_count` yaklaşık %50,97**, **`email_count` yaklaşık %10,23** genel öneme sahiptir (100 ağaç, seed=42 ile yapılan eğitim). Örnekte `finding_type_count=1` ve `email_count=1` olduğu için, modelin hassas sınıfa yönelmesinde e-posta ile ilişkili özellikler makul bir açıklamadır. E-posta bilgisi bulunmayan benzer cümlede model **SAFE** tahmini vermiştir.

**Bilimsel yorum:** `feature_importances_` değerleri **genel model önemidir**, tek belge için kesin açıklama veya nedensellik ispatı değildir. E-postasız cümlede metin uzunluğu gibi başka özellikler de değiştiğinden bu kontrol tek bir özelliğin etkisini izole etmez. Modelin `email_count` ve `finding_type_count` gibi kural motoruna dayanan özellikleri kullanması iki yöntem arasındaki ilişkiyi açıklar.

**Biçim uyarısı:** Verilen cümle Markdown bağlantısı olarak **harfiyen** `[ali@ornek.com](mailto:ali@ornek.com)` şeklinde kaydedilirse aynı e-posta görünür adreste ve `mailto:` hedefinde **iki kez** bulunduğu için kural puanı **20** olur (yine LOW / ALLOW). **10 puanlık örnek**, yukarıdaki gibi **düz metin e-posta** ile yeniden üretilmiştir.

Bu örneği ve global önemleri tekrar üretmek için:

```bash
python -m src.compare
```

Sonuç özeti `output/karsilastirma_sonuclari.json` dosyasında `supplemental_example` alanında saklanır; hassas e-posta metni JSON çıktısına yazılmaz.

## 7. Yorum ve sınırlılıklar

1. **Eşit başarı:** Mevcut sentetik test örneklerinde Random Forest, Rule-Based yönteminden daha iyi bir sonuç ortaya koymamıştır; iki yöntem aynı tahminleri üretmiştir.
2. **Sentetik örneklerin benzerliği:** Etiketler veri üretim senaryolarına dayanır. Kural motorunun kullandığı kalıplarla sentetik etiketleme mantığı arasında yapısal benzerlik bulunması sonuçları kolaylaştırmış olabilir.
3. **Genelleme belirsizliği:** Gerçek yazışmalar, farklı biçimlerde yazılmış iletişim bilgileri, OCR hataları, alışılmadık kart benzeri numaralar veya yeni gizlilik ifadeleri bu test kümesinde yeterince temsil edilmiyor olabilir.
4. **İkili sınıflandırma sınırlaması:** `REVIEW` ve `QUARANTINE` farklı operasyonel kararlardır; her ikisini `SENSITIVE` olarak değerlendirmek aralarındaki operasyonel farkı yansıtmaz.
5. **Tek test ayrımı:** Farklı rastgele tohumlarla yapılan tekrarlı grup ayrımları, daha çeşitli veri senaryoları ve bağımsız gerçek dünya testleri gelecekteki değerlendirmeyi güçlendirir.
6. **Güvenlik:** Model tahmini veya Luhn doğrulaması tek başına hukuki/operasyonel bir veri hassasiyeti garantisi değildir. Nihai DLP işlemleri insan incelemesi ve kurum politikalarıyla uyumlu değerlendirilmelidir.

## 8. Tekrar üretilebilirlik ve çıktı dosyaları

Projenin kök klasöründe bağımlılıklar kurulduktan sonra:

```bash
python -m pytest
python -m src.ml_model
python -m src.compare
```

Oluşan yerel çıktılar:

- `models/dlp_random_forest.joblib` — Repoya eklenmiş, API tarafından varsayılan olarak yüklenen Random Forest modeli.
- `output/ml_egitim_sonuclari.json` — ML eğitim/test özeti.
- `output/karsilastirma_sonuclari.json` — İki yöntemin karşılaştırma özeti.

`models/dlp_random_forest.joblib` **Git'e eklenir**; `.gitignore` değiştirilmemiştir. `output/` altındaki JSON raporları yerel çıktıdır ve normalde Git'e girmez. Model `python -m src.ml_model` ile yeniden üretilebilir. `joblib` dosyaları yalnızca güvenilir kaynaklardan yüklenmelidir; kullanılan scikit-learn sürümünün uyumlu olması önemlidir.

## 9. Sonuç

650 sentetik doküman içeren veri setindeki 140 dokümanlık şablon-ayrık test kümesinde Rule-Based ve Random Forest yöntemleri **aynı sonuçları** üretmiş ve tüm test örneklerini doğru sınıflandırmıştır. Bu çalışma iki yöntemin aynı test koşullarında karşılaştırılabildiğini göstermektedir; **%100 başarı gerçek dünya için bir performans garantisi veya ML yönteminin üstünlüğüne ilişkin kanıt değildir**.

**Ek değerlendirme:** 140 örnekte farklı tahmin yoktur; ayrı oluşturulmuş toplantı notu örneğinde ise farklı tahmin vardır. Bu sonuç iki farklı değerlendirme kapsamı için raporlanır ve birbirleriyle karıştırılmamalıdır.

**İlgili dosyalar:** `src/compare.py`, `tests/test_compare.py`, `src/ml_model.py`, `tests/test_ml_model.py`, `docs/false_positive_analizi.md`, `docs/risk_politikasi.md`.
