# Final Project Software Labs

## Proje Açıklaması

Bu proje final projesi kapsamında geliştirilmektedir.
## Makine Öğrenmesi ve Yöntem Karşılaştırması

Projenin DLP analizinde iki yaklaşım bulunmaktadır:

- **Kural tabanlı analiz:** `src/rules.py` ile hassas veri türlerini tespit eder ve `src/scoring.py` ile 0–100 risk puanı ve `ALLOW`, `REVIEW` veya `QUARANTINE` kararı üretir.
- **Makine öğrenmesi:** `src/features.py` ile belgelerden 16 sayısal özellik çıkarır ve `src/ml_model.py` içindeki Random Forest sınıflandırıcısı ile `SAFE` / `SENSITIVE` tahmini üretir.

### Gereksinimler ve çalıştırma

Projenin kök klasöründe Python sanal ortamınız etkinleştirilmişken:

```bash
pip install -r requirements.txt
python -m pytest
python -m src.ml_model
python -m src.compare
```

`python -m src.ml_model` modeli eğitir; varsayılan olarak `output/dlp_random_forest.joblib` ve `output/ml_egitim_sonuclari.json` dosyalarını üretir.

`python -m src.compare` ise iki yöntemi aynı test belgelerinde karşılaştırır; `output/karsilastirma_sonuclari.json` dosyasını oluşturur. Eğitim/test ayrımında `template_id` gruplaması kullanılır.

### Sentetik veri setindeki sonuçlar

- Toplam **650** sentetik doküman; eğitimde **510**, testte **140** doküman.
- Her iki yöntem için Accuracy, Precision, Recall ve F1-score: **%100**.
- Aynı test kümesinde yöntemler arasında farklı tahmin sayısı: **0**.
- Testlerde **148 başarılı test** doğrulandı.

Bu sonuçlar yalnızca mevcut sentetik veri seti için geçerlidir; gerçek dünya performansını kanıtlamaz. Karşılaştırmada kural tabanlı `ALLOW` kararı `SAFE`, `REVIEW` ve `QUARANTINE` kararları `SENSITIVE` olarak eşlenir.

Detaylı yöntem, karışıklık matrisleri, sınırlılıklar ve yorumlar: [Model Karşılaştırma Raporu](docs/model_karsilastirma_raporu.md).
