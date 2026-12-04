# DLP ve Güvenli Doküman Risk Analizörü — Risk Puanlama Politikası

**İş paketi:** 7 — Risk Skoru ve Karar Mekanizması  
**Sorumlu modül:** `src/scoring.py`  
**İlgili testler:** `tests/test_scoring.py`  
**Durum:** İlk sürüm / ekip tarafından gözden geçirilecek

## 1. Amaç ve kapsam

Bu politika, doküman taramasında elde edilen `Finding` bulgularından **0 ile 100 arasında açıklanabilir ve tekrarlanabilir bir risk puanı** üretir. Puanın ardından bir risk seviyesi (`LOW`, `MEDIUM`, `HIGH`) ve bir işlem kararı (`ALLOW`, `REVIEW`, `QUARANTINE`) belirlenir.

Bu dosyada belirtilen ağırlıklar ve eşikler, geliştirme ekibinin **başlangıç tasarımıdır**; ödev metninde zorunlu tutulan veya istatistiksel olarak doğrulanmış değerler olarak sunulmamaktadır. Son entegrasyondan önce ekipçe onaylanmalı ve test verileri üzerinden değerlendirilmeleri sürdürülmelidir.

## 2. Girdi ve çıktı sözleşmesi

`src/rules.py`, belge metninden bulguları çıkarır. Her bulgu, `src/models.py` içindeki `Finding` veri yapısını kullanır. Risk hesabı özellikle aşağıdaki alanlara dayanır:

- `finding_type`: Bulgu türü (`EMAIL`, `PHONE`, `CARD_LIKE`, `SECRET_KEYWORD`).
- `finding_count`: O türden tespit edilen bulgu sayısı; **pozitif tam sayı** olmalıdır.

`calculate_risk(findings)` fonksiyonu `risk_score`, `risk_level`, `decision` ve `decision_reason` alanlarını üretir. `assess_document(document)` ise taramayı ve risk hesabını birleştirerek `ScanResult` döndürür. `ml_prediction` alanı bu aşamada `None` durumundadır; makine öğrenmesi ayrı iş paketinde geliştirilecektir.

## 3. Risk ağırlıkları

| Bulgu türü | Kural ID | Bir bulgu için puan | Gerekçe |
|---|---|---:|---|
| `EMAIL` | `R001` | 10 | Tek başına görece düşük riskli iletişim bilgisi göstergesi |
| `PHONE` | `R002` | 15 | Kişisel iletişim bilgisi göstergesi |
| `CARD_LIKE` | `R003` | 35 | Finansal bilgiye benzeyen veri nedeniyle daha yüksek öncelik |
| `SECRET_KEYWORD` | `R004` | 20 | Gizlilik veya kurumsal hassasiyet sinyali |

> **Önemli:** `CARD_LIKE`, Luhn kontrolünden geçen kart **benzeri** dizilim demektir; gerçek ödeme kartı olduğunu kanıtlamaz. `SECRET_KEYWORD` de yalnızca bir anahtar kelime eşleşmesidir; belge içeriğinin gerçekten gizli olduğunu tek başına kanıtlamaz.

## 4. Puanlama kuralları

1. `finding_type` değerlerine ait bütün `finding_count` sayıları tür bazında toplanır.
2. **Her veri türünden en fazla ilk 3 bulgu** puana katılır. Aynı türde 3'ten fazla bulgu olsa bile o türün puana etkisi artmaz; fakat açıklamada gerçek toplam bulgu sayısı belirtilir.
3. Belge içinde **en az 2 farklı tür** tespit edilmişse toplam puana **15 ek puan** eklenir. İki veya daha fazla tür için bu bonus bir kez uygulanır.
4. Nihai puan **100 ile sınırlandırılır**. Hiç bulgu yoksa puan 0'dır.

Formül:

```text
Ham puan = Σ [ min(türün bulgu sayısı, 3) × tür ağırlığı ]
           + (en az iki farklı tür varsa 15, yoksa 0)
Risk puanı = min(100, ham puan)
```

`calculate_risk()` desteklenmeyen bulgu türlerini ve sıfır, negatif, `bool` veya tam sayı olmayan bulgu sayılarını `ValueError` ile reddeder. Böylece hatalı girdi sessizce işlenmez.

## 5. Risk seviyeleri ve karar eşikleri

| Puan aralığı | Risk seviyesi | DLP kararı | Yorum |
|---|---|---|---|
| 0–29 | `LOW` | `ALLOW` | Başlangıç politikası uyarınca otomatik geçiş |
| 30–69 | `MEDIUM` | `REVIEW` | İnsan incelemesi gerektiren durum |
| 70–100 | `HIGH` | `QUARANTINE` | Karantina işlemi önerilir |

- **30 puan**, `MEDIUM` aralığına dahildir.
- **70 puan**, `HIGH` aralığına dahildir.
- `QUARANTINE` kararı üretmek, dosyanın taşındığı anlamına **gelmez**. Fiziksel karantina işlemi ilgili dosya güvenliği/karantina modülünün sorumluluğundadır.
- `ALLOW`, belgenin mutlak olarak güvenli olduğuna ilişkin bir garanti değildir; yalnızca bu sürümün kurallarına göre verilen karardır.

## 6. Örnek senaryolar

Aşağıdaki senaryolar, `Finding` türleri ve adetleri verilerek **doğrudan `calculate_risk()` üzerinden** hesaplanmıştır.

| Senaryo | Hesap | Risk puanı | Seviye | Karar |
|---|---|---:|---|---|
| Bulgu yok | 0 | 0 | LOW | ALLOW |
| 1 e-posta | 1×10 | 10 | LOW | ALLOW |
| 1 telefon | 1×15 | 15 | LOW | ALLOW |
| 1 kart benzeri sayı | 1×35 | 35 | MEDIUM | REVIEW |
| 1 gizlilik kelimesi | 1×20 | 20 | LOW | ALLOW |
| 1 e-posta + 1 telefon | 10+15+15 bonus | 40 | MEDIUM | REVIEW |
| 1 kart benzeri sayı + 1 gizlilik kelimesi | 35+20+15 bonus | 70 | HIGH | QUARANTINE |
| 2 e-posta | 2×10 | 20 | LOW | ALLOW |
| 3 e-posta | 3×10 | 30 | MEDIUM | REVIEW |
| 20 kart benzeri bulgu | min(20,3)×35 = 105; 100'e sınırla | 100 | HIGH | QUARANTINE |

Bu tablo, politikanın davranışını açıklar; sistemin gerçek dünyadaki yanlış alarm oranını veya doğruluğunu ölçmez.

## 7. Karar gerekçesinin açıklanabilirliği

`decision_reason` alanında her bulgu türünün toplam sayısı, puana katılan sayısı, ağırlığı, varsa farklı tür bonusu ve nihai skor belirtilir. Örneğin:

```text
EMAIL: 1 bulgu (puana katilan 1 x 10 = 10); PHONE: 1 bulgu
(puana katilan 1 x 15 = 15); birden fazla veri turu: +15.
Nihai skor: 40/100.
```

Açıklamada e-posta adresinin, telefon numarasının veya kart benzeri sayının **ham değeri bulunmaz**. Böylece sonuç raporu hassas veri kopyalamaz. Bununla birlikte dosya adı gibi diğer alanların güvenli gösterimi, sistemi tüketen bileşenler tarafından ayrıca ele alınmalıdır.

## 8. Modüller arası iş bölümü ve entegrasyon

| Bileşen | Görev | İlgili dosya |
|---|---|---|
| Hassas veri tespit kuralları | Bulguları oluşturmak | `src/rules.py` |
| Risk puanlama ve karar motoru | Bulgulardan skor, seviye, karar üretmek | `src/scoring.py` |
| Ortak veri modelleri | `Document`, `Finding`, `ScanResult` | `src/models.py` |
| API ve karantina | DLP kararını kullanmak; gerektiğinde dosya işlemi yapmak | Ekipte Fatma'nın modülleri |
| Makine öğrenmesi | ML tahmini üretmek | `src/features.py`, `src/ml_model.py` (sonraki aşama) |

API entegrasyonunda kullanılacak çağrı:

```python
from src.scoring import assess_document

result = assess_document(document)
# result.decision: ALLOW / REVIEW / QUARANTINE
# result.risk_score: 0-100
```

Bu aşamada `assess_document()` dosyayı karantinaya taşımaz, API sunucusu başlatmaz ve ML tahmini yapmaz.

## 9. Testler ve doğrulama

`tests/test_scoring.py` içinde aşağıdaki davranışlar test edilmektedir:

- Boş bulgu listesinde `0 / LOW / ALLOW` sonucu.
- Tek e-posta ve e-posta + telefon örnekleri.
- Kart benzeri sayı + gizlilik kelimesi ile `70 / HIGH / QUARANTINE` kararı.
- Tür bazında üç bulgu sınırı ve genel 100 puan sınırı.
- Aynı türden ayrı `Finding` girdilerinin birleştirilmesi.
- Bulgu sırası değişse bile aynı risk sonucunun üretilmesi.
- Geçersiz tür ve sayılarda hata verilmesi.
- Bir sentetik `Document` için `ScanResult` oluşturulması ve hassas değerlerin `decision_reason` alanına eklenmemesi.

Projenin kök klasöründe test komutu:

```bash
python -m pytest
```

Bu rapor oluşturulmadan önce kullanıcının Windows ortamında bildirdiği son test sonucu: **40 test başarılı** (`28` önceki test + `12` risk puanlama testi). Rapora ek kod değişikliği yapılmadığı için test sayısının aynı kalması beklenmektedir; entegrasyon sonrasında yeniden çalıştırılmalıdır.

## 10. Sınırlılıklar ve sonraki iyileştirmeler

- Ağırlıklar ve 30/70 eşikleri başlangıç varsayımlarıdır; gerçek kullanım için etiketli belgelerle değerlendirme yapılmalıdır.
- Regex ve anahtar kelime kuralları yanlış pozitif veya yanlış negatif üretebilir.
- Bir kart benzeri sayının Luhn'dan geçmesi, gerçek kart olduğu anlamına gelmez.
- Her türden en fazla üç bulguyu puanlamak, çok yüksek tekrar sayılarının etkisini sınırlar; bu tasarım kararı farklı veri setlerinde tekrar gözden geçirilmelidir.
- `LOW / ALLOW` sonucu, belgenin her türlü hassas bilgiden arındırılmış olduğunu garanti etmez.
- ML sonucu bu sürümde puana katılmaz. ML ile birlikte karar üretimi ayrı bir tasarım ve test gerektirir.
- Nihai kullanımda risk eşikleri, karantina uygulaması ve API sözleşmesi ekip tarafından birlikte onaylanmalıdır.

---

**Sonuç:** İş Paketi 7 kapsamında geliştirilen risk motoru, dört bulgu türünü ağırlıklandırarak üst sınırı 100 olan açıklanabilir bir skor ve üç seviyeli DLP kararı üretir. Bu rapor, kodun mevcut kurallarını ve sınırlılıklarını belgelendirir.
