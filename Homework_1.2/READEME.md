# Week 02 - Log Parser (Homework 1)

## 🎯 Ödevin Amacı
Sistem kimlik doğrulama loglarını (`auth.log`) okuyarak verileri Python Sözlük (Dictionary) formatına dönüştürmek, başarılı ve başarısız giriş denemelerini istatistiksel olarak saymak ve sistemde en çok başarısız giriş yapan şüpheli IP adresini tespit etmektir.

## 📁 Kullanılan Veri Seti
Projeye dahil olan `datasets/auth.log` dosyası kullanılmıştır. Dosya, her satırında tarih, kullanıcı, IP ve durum (SUCCESS/FAILED) bilgileri barındıran standart bir sistem günlüğüdür.

## 🚀 Programın Nasıl Çalıştırılacağı
Terminal üzerinden projenin bulunduğu dizinde şu komut çalıştırılır:

```bash
python week02/week02_log_parser.py
```

## ⚙️ Programın Ne Yaptığı
1. **Dosya Okuma:** `auth.log` dosyasını satır satır okur ve boş satırları otomatik atlar.
2. **Ayrıştırma (Parsing):** `.split()` metodu ile metin satırlarını anahtar-değer (key-value) çiftlerine ayırır.
3. **Filtreleme ve Sayım:** `SUCCESS` ve `FAILED` durumlarını ayrı ayrı sayar.
4. **Analiz:** `FAILED` statüsüne sahip IP'leri bir sözlükte tutar ve en çok başarısız deneme yapan IP adresini bulur.

## 📊 Örnek Çıktı

```text
BAŞARILI: 25
HATALI: 12
En Çok Hatalı IP: 192.168.1.25
```