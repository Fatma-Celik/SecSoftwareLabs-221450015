# İş Paketi 11 — Kural Tabanlı Sistem ve Random Forest Karşılaştırma Raporu

## 1. Amaç ve güncelleme

Bu rapor, DLP Doküman Risk Analizörü'nün kural tabanlı (Rule-Based) yöntemini ve Random Forest sınıflandırıcısını **aynı test belgeleri** üzerinde karşılaştırır. Zuhal'ın güncel sentetik veri setiyle yeniden eğitim yapılmış ve eski 140 örneklik değerlendirme yerine yeni **142 örneklik** test ayrımının sonuçları raporlanmıştır. Eski %100 ML başarı sonucu artık güncel değildir.

Değerlendirme, sentetik belge üretecinin oluşturduğu örnekler ve seçilen DLP karar eşlemesiyle sınırlıdır; gerçek dünya performansına ilişkin bir garanti değildir.

## 2. Veri seti ve deney düzeni

| Özellik | Değer |
|---|---|
| Toplam sentetik belge | 650 |
| SAFE / SENSITIVE dağılımı | 325 / 325 |
| Şablon (`template_id`) sayısı | 23 |
| Eğitim belgeleri | 508 |
| Test belgeleri | 142 |
| Test kümesinde SAFE | 54 |
| Test kümesinde SENSITIVE | 88 |
| Eğitim/test ayırma yöntemi | GroupShuffleSplit, `template_id` gruplaması |
| Model | RandomForestClassifier |
| Ağaç sayısı | 100 |
| Rastgele tohum (`random_state`) | 42 |
| Pozitif sınıf | SENSITIVE |

`src/ml_model.py`, `data/labels.csv` etiketlerini dosya adına göre dokümanlarla eşler, `src/parser.py` üzerinden dosyaları açar, `src/features.py` ile 16 sayısal özellik üretir. **Etiket, dosya adı, şablon ve senaryo tipi modele özellik olarak verilmez.** Aynı `template_id` eğitim ve testte birlikte bulunmaz. Şablon gruplarının farklı büyüklükleri nedeniyle test kümesi tam olarak %20 olmak zorunda değildir.

Kural tabanlı motor `src/rules.py` ve `src/scoring.py` ile çalışır. İkili metrik hesaplamak için `ALLOW → SAFE`, `REVIEW → SENSITIVE`, `QUARANTINE → SENSITIVE` eşlemesi kullanılır. Bu eşleme, REVIEW ve QUARANTINE kararlarının operasyonel anlamda aynı olduğu iddiası değildir.

## 3. Güncel başarı metrikleri

| Metrik | Rule-Based | Random Forest |
|---|---:|---:|
| Accuracy | 1.0000 (%100) | 0.9296 (%92,96) |
| Precision (SENSITIVE) | 1.0000 (%100) | 1.0000 (%100) |
| Recall (SENSITIVE) | 1.0000 (%100) | 0.8864 (%88,64) |
| F1-score (SENSITIVE) | 1.0000 (%100) | 0.9398 (%93,98) |

**Karışıklık matrisi sırası:** Gerçek satırlar ve tahmin sütunları `[SAFE, SENSITIVE]`.

**Kural tabanlı sistem:**

| Gerçek / Tahmin | SAFE | SENSITIVE |
|---|---:|---:|
| SAFE | 54 | 0 |
| SENSITIVE | 0 | 88 |

**Random Forest:**

| Gerçek / Tahmin | SAFE | SENSITIVE |
|---|---:|---:|
| SAFE | 54 | 0 |
| SENSITIVE | 10 | 78 |

Model 142 test belgesinden 132'sini doğru sınıflandırdı; **10 SENSITIVE belgeyi SAFE olarak kaçırdı** (false negative). Test kümesinde ML için yanlış pozitif sıfır olduğu için Precision %100'dür, ancak Recall %100 değildir.

## 4. Kural tabanlı kararlar ve farklı tahminler

| Kural kararı | Test belgesi |
|---|---:|
| ALLOW | 54 |
| REVIEW | 18 |
| QUARANTINE | 70 |
| **Toplam** | **142** |

Kural tabanlı ve ML sistemlerinin **aynı 142 test belgesinde farklı tahmin verdiği belge sayısı 10**. Bu değerlendirmede kural tabanlı yöntem tüm test etiketlerini doğru eşlediği için 10 farklılık da ML'nin SENSITIVE belgeleri SAFE diye sınıflandırmasına karşılık gelir.

Kural başarısının yüksek olması sentetik örneklerin etiketlenme ve üretilme mantığıyla ilişkili olabilir; modelin gerçek koşullarda da kural sisteminden daha kötü olduğu sonucu çıkarılamaz.

## 5. Test kümesi dışındaki ek farklı karar örneği

**Sentetik belge içeriği:** `Toplantı notları. İletişim: ali@ornek.com`

| Çıktı | Sonuç |
|---|---|
| Kural puanı | 10 / 100 |
| Kural risk seviyesi | LOW |
| Kural kararı | ALLOW → SAFE |
| Random Forest | SENSITIVE |
| E-posta bulunmayan alternatif metin | ML: SAFE |

Bu örnek **142 test belgesine eklenmez**, metriklere ve 10 farklı tahmin sayısına dahil edilmez. Markdown bağlantısı (`[ali@ornek.com](mailto:ali@ornek.com)`) kullanılırsa e-posta dizgesi iki kez geçeceğinden kural skoru farklı olur; 10 puanlık örnekte düz metin kullanılmıştır.

**Modelin genel Feature Importance değerlerinden ilk beş:**

| Özellik | Önem değeri |
|---|---:|
| finding_type_count | %38,27 |
| keyword_count | %10,67 |
| phone_count | %9,92 |
| digit_ratio | %8,08 |
| email_count | %7,87 |

Ek örnekte `email_count=1`, `finding_type_count=1` değerleri gözlenir. Bunlar modelin SENSITIVE tahminine katkıda bulunmuş olabilir. Ancak scikit-learn `feature_importances_` **modelin genel bölünme önemini** ölçer, tek bir tahminin kesin nedenini veya nedenselliği göstermez. E-postayı çıkarmak metin uzunluğu gibi diğer sayısal girdileri de değiştirdiği için bu karşılaştırma izole bir nedensellik testi değildir.

## 6. Sınırlılıklar ve güvenilirlik

1. Belgeler **sentetiktir**; SAFE ve SENSITIVE kalıpları veri üretim mantığından öğreniliyor olabilir.
2. Testte `template_id` grupları ayrılmıştır; bu, aynı şablondan gelen dokümanların iki kümeye dağılmasını engeller fakat tüm olası veri sızıntılarını veya dağılım benzerliklerini dışlamaz.
3. Ayrım tek bir `random_state=42` değerine bağlıdır. Tekrarlı grup ayrımları, bağımsız belgeler ve farklı biçimler üzerinde ayrıca sınama önerilir.
4. Kural tabanlı yöntem, belirlenen politika uyarınca ikili SAFE/SENSITIVE etiketiyle karşılaştırılmaktadır; REVIEW kararı kesin bir hassasiyet teşhisi değildir.
5. Modelin **10 false negative** üretmesi, hassas bilgi kaçırma riski açısından ayrıca ele alınmalıdır. Yüksek Precision tek başına yeterli güvenlik göstergesi değildir.
6. Eğitilen modelin `models/dlp_random_forest.joblib` dosyasının yeniden oluşturulması, API tarafından eski sürümün kullanılmaması açısından gereklidir. `joblib` içeriği yalnızca güvenilir kaynaklardan yüklenmelidir; kullanılan scikit-learn sürümü önemlidir.

## 7. Tekrar üretme

Proje kök dizininde:

```bash
python -m pip install -r requirements.txt
python -m src.ml_model
python -m src.compare
python -m pytest
```

Çıktılar:

- `models/dlp_random_forest.joblib` — yeni veriyle yeniden eğitilmiş model; Git'e alınır.
- `output/ml_egitim_sonuclari.json` — eğitimin metrik raporu; `.gitignore` kapsamında yerel çıktıdır.
- `output/karsilastirma_sonuclari.json` — ortak test kümesi ve ek örneğin sayısal özetleri; `.gitignore` kapsamında yerel çıktıdır.

## 8. Sonuç

Zuhal'ın güncel **650 sentetik dokümanı** ile 508/142 şablon bazlı eğitim/test ayrımında **Rule-Based Accuracy %100**, **Random Forest Accuracy %92,96** bulunmuştur. Random Forest, 88 hassas test belgesinden 10'unu kaçırdığı için Recall %88,64 olmuştur. İki yöntemin aynı test kümesindeki **farklı tahmin sayısı 10** olarak ölçülmüştür.

Bu sonuçlar önceki sürümdeki %100/%100 ve sıfır farklı tahmin bulgusunun yerini alır. Gerçek ortamlarda başarıyı göstermek için daha geniş ve bağımsız doğrulama gereklidir.
