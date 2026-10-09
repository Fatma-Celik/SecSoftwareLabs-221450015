# Week 03 - JSON, Regex, CSV ve Veri Doğrulama (Homework 2)

## 🎯 Ödevin Amacı
JSONL formatındaki yapılandırılmış verileri okumak, hatalı satırlara karşı hata yönetimi (Exception Handling) uygulamak, belirli koşulları sağlayan olayları filtrelemek, Düzenli İfadeler (Regex) ile veri doğrulama yapmak ve temizlenmiş veriyi CSV formatında dışa aktarmaktır.

## 📁 Kullanılan Veri Seti
Çalışmada, ana dizinde bulunan `datasets/events.jsonl` veri seti kullanılmıştır. Bu dosya, her satırı bağımsız bir JSON nesnesi içeren "JSON Lines" formatındadır. Test amacıyla veri setine kasıtlı olarak hatalı bir JSON satırı (`THIS IS NOT JSON`) ve hatalı bir IP adresi (`MERHABA`) eklenerek programın dayanıklılığı test edilmiştir.

## 🚀 Programın Nasıl Çalıştırılacağı
Terminal veya Git Bash üzerinden projenin ana dizininde iken şu komut çalıştırılmalıdır:

```bash
python week03/week03_regex_json.py
```

## ⚙️ Programın Ne Yaptığı
1. **Veri Okuma:** `events.jsonl` dosyasını satır satır okur.
2. **Hata Yönetimi (Try/Except):** Bozuk formattaki (`THIS IS NOT JSON` vb.) satırları yakalar, programı çökertmeden "Geçersiz JSON" uyarısı vererek o satırı atlar (`json.JSONDecodeError`).
3. **Filtreleme:** Yalnızca `status` değeri `FAILED` olan olayları (events) tespit eder.
4. **Veri Doğrulama (Regex):** Filtrelenen olayların `src_ip` adreslerinin standart IPv4 formatına (`^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$`) tam olarak uyup uymadığını kontrol eder.
5. **Dışa Aktarma (CSV):** Tüm kontrollerden geçen verileri, `timestamp`, `event_id`, `src_ip`, `user`, `status` başlıklarıyla `failed_events.csv` dosyasına yazar (`csv.DictWriter`).

## 📊 Örnek Çıktı
**Terminal Çıktısı:**

```text
Geçersiz JSON satırı atlandı.
Geçersiz IP: MERHABA
Total events: 35
Failed events: 16
CSV oluşturuldu: failed_events.csv
```