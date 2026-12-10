# İş Paketi 6 — Yanlış Pozitif (False Positive) Analizi

**Proje:** DLP ve Güvenli Doküman Risk Analizörü  
**Sorumlu:** Tahir  
**İlgili modüller:** `src/rules.py`, `tests/test_rules.py`  
**Kural:** `R003` — `CARD_LIKE` (kart benzeri sayı tespiti)

## 1. Amaç

Bu çalışmanın amacı, dokümanlarda bulunan uzun sayı dizilerinin doğrudan ödeme kartı benzeri bulgu olarak işaretlenmesinden kaynaklanabilecek **yanlış pozitifleri** azaltmaktır. Bir sipariş veya referans numarası, uzunluğu nedeniyle kart numarasına benzeyebilir. Bu nedenle kural tamamen kaldırılmamış; **sayı biçimi + Luhn kontrolü** ile iyileştirilmiştir.

**Yanlış pozitif:** Hassas kabul edilmemesi gereken bir değerin, tespit sistemi tarafından yanlışlıkla hassas bulgu olarak işaretlenmesidir.

## 2. İyileştirme öncesi ve sonrası yöntem

### Önce: Biçime dayalı aday bulma

`CARD_CANDIDATE_PATTERN` ifadesi 13–19 basamaklı kesintisiz sayı dizilerini ve dörderli gruplar hâlindeki 16 basamaklı sayı biçimlerini aday olarak belirler. **Aday bulunması, tek başına `CARD_LIKE` bulgusu üretilmesi için yeterli değildir.**

### Sonra: Luhn ile doğrulama

`passes_luhn()` fonksiyonu sayıdaki boşluk ve tireler çıkarıldıktan sonra 13–19 haneli ASCII rakamlardan oluşma koşulunu, tüm rakamların aynı olmamasını ve Luhn kontrol toplamını denetler. Kontrolü geçen adaylar `detect_card_like()` tarafından `CARD_LIKE` bulgusu olarak sayılır; geçmeyenler bulguya eklenmez.

Karşılaştırma için `analyze_card_candidates()` fonksiyonu kullanılır:

- `candidate_count`: Regex ile bulunan bütün adaylar
- `accepted_count`: Luhn kontrolünü geçen adaylar
- `rejected_count`: Luhn kontrolünde elenen adaylar

Bu fonksiyon ham numaraları döndürmez; yalnızca sayıları raporlar.

## 3. Test örnekleri ve karşılaştırma

Aşağıdaki değerler **yalnızca sentetik test verileridir**; gerçek ödeme kartı bilgisi kullanılmamıştır.

| Test senaryosu | Regex adayı (önce) | Luhn sonrası bulgu | Elenen aday | Açıklama |
|---|---:|---:|---:|---|
| Sipariş no: `1234567890123456` | 1 | 0 | 1 | Uzunluk benzerliğine rağmen Luhn doğrulamasından geçmez. |
| Sentetik örnek: `9999123400000000` | 1 | 1 | 0 | Luhn doğrulamasını geçen yapay örnek tespit edilmeye devam eder. |
| Sipariş no + sentetik örnek | 2 | 1 | 1 | Yalnızca Luhn kontrolünü geçen örnek bulguya eklenir. |
| Tekrarlı sayı: `0000000000000000` | 1 | 0 | 1 | Tamamı aynı basamaktan oluşan sayı elenir. |

**Sonuç:** Bu dört kontrollü senaryoda toplam **5 adayın 2'si bulgu olarak kabul edilmiş, 3'ü elenmiştir.** Bu sayılar tüm veri setini temsil eden bir başarı oranı değildir; yalnızca gösterilen sentetik örneklerin sonuçlarıdır.

## 4. İyileştirmenin doğru tespiti bozmaması

`tests/test_rules.py` içinde Luhn doğrulamasından geçen sentetik örneğin hâlâ `CARD_LIKE` olarak bulunduğu test edilmiştir. Ayrıca normal sipariş numarasının bulgu üretmediği ve karma metinde yalnızca uygun adayın sayıldığı doğrulanmıştır.

İlgili otomatik testler:

- `test_siparis_numarasinda_luhn_once_sonra_farki`
- `test_iyilestirme_kart_benzeri_sentetik_ornegi_korur`
- `test_birden_cok_aday_icin_oncesi_sonrasi_sayilari`
- `test_luhn_gecmeyen_aday_bulgu_degil_ama_maskelenir`

**Doğrulama komutu:** `python -m pytest`  
**Doğrulanan sonuç:** `28 passed` (2 ortak model testi ve 26 tespit/test senaryosu; kullanıcının geliştirme ortamında da bu sonuç alınmıştır).

## 5. Maskeleme ile tespit arasındaki fark

`detect_card_like()` yalnızca Luhn kontrolünü geçen adaylar için bulgu üretir. Buna karşılık `mask_sensitive_text()` daha ihtiyatlı davranır: uzun sayı bir kart bulgusu olarak kabul edilmese bile, gösterim amacıyla metindeki kart biçimindeki sayı **maskelenebilir**.

Örnek: `1234567890123456` için kart bulgusu sayısı **0**, maskelenmiş gösterim ise `**** **** **** 3456` olur. Bu davranış bilinçlidir; maskeleme uygulanması, sayının ödeme kartı olduğunun kanıtı değildir. Ham değerler API çıktısına veya loglara aktarılmamalıdır.

## 6. Sınırlılıklar ve sonraki adımlar

1. **Luhn geçmesi, numaranın gerçek, aktif veya ödeme kartına ait olduğunu kanıtlamaz.** Bazı kart dışı sayılar da matematiksel kontrolden geçebilir.
2. Bazı kart benzeri sayılar farklı biçimlerde yazıldığında mevcut Regex tarafından yakalanmayabilir.
3. Bu değerlendirme sınırlı sayıda sentetik örneğe dayanır. Daha geniş, dengeli ve bağımsız test verisiyle yanlış pozitif ve yanlış negatifler ayrıca ölçülmelidir.
4. Nihai risk puanı ve `ALLOW` / `REVIEW` / `QUARANTINE` kararları sonraki iş paketinde (`src/scoring.py`) ele alınacaktır.

## 7. Sonuç

`R003` kuralı kaldırılmadan iyileştirilmiştir. Uzun sayı dizilerini doğrudan kart benzeri kabul etmenin doğurabileceği yanlış pozitif örneği gösterilmiş; Luhn kontrolünün bu örneği elediği, buna karşılık kontrollü sentetik pozitif örneği tespit etmeye devam ettiği testlerle doğrulanmıştır. Bu sonuçlar yalnızca kullanılan sentetik test örnekleri ve tanımlanan DLP politikası kapsamında yorumlanmalıdır.
