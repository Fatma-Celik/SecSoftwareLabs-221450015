# Homework 4 - Mini Web Application Firewall (WAF)

## 🎯 Projenin Amacı
Bu ödevin amacı; HTTP isteklerini analiz eden, URL kodlu (URL encoded) saldırıları çözen, girdileri normalize eden ve imza tabanlı (signature-based) kurallarla SQL Injection, XSS ve Path Traversal gibi web saldırılarını tespit edip engelleyen basit bir **Güvenlik Duvarı (WAF)** mantığı geliştirmektir.

## 📂 Dosya Yapısı ve Görevleri
* **`main.py`** : JSON isteklerini okuyan, WAF motorunu çalıştıran, `ALLOW/BLOCK` kararlarını veren ve sonuçları `alerts.csv` dosyasına raporlayan ana betiktir.
* **`normalizer.py`** : Gelen URL verilerini `unquote` ile çözer, küçük harfe çevirir ve gereksiz boşlukları temizleyerek standart hale getirir.
* **`detector.py`** : Normalleştirilmiş girdileri imza kurallarıyla karşılaştırarak saldırı türünü ve önem derecesini (`HIGH`, `MEDIUM`) belirler.
* **`signatures.py`** : SQL Injection, XSS ve Path Traversal saldırıları için yasaklı imza kalıplarını barındırır.
* **`test_requests.json`** : Normal istekler, saldırı senaryoları ve false-positive adayı içeren test veri setidir.
* **`alerts.csv`** : Sadece saldırı tespit edilen ve engellenen (`BLOCK`) isteklerin kaydedildiği rapor dosyasıdır.

## 🚀 Programın Çalıştırılması
Projenin ana dizininde veya `Homework_4` klasörünün içindeyken terminal üzerinden şu komut çalıştırılır:
`python Homework_4/main.py`

## ⚙️ Detection Mantığı (Akış)
HTTP Request -> URL Decode -> Normalization -> Signature Engine -> Attack Detection -> Severity -> ALLOW / BLOCK

## 🛡️ Kullanılan Signature'lar (İmzalar)
* **SQL_INJECTION (Severity: HIGH)** : `"or 1=1"`, `"union select"`, `"or '1'='1"`, `"admin' --"`, `"drop table"`
* **XSS (Severity: HIGH)** : `"<script"`, `"javascript:"`, `"onload="`, `"onerror="`
* **PATH_TRAVERSAL (Severity: MEDIUM)** : `"../"`, `"..\\"`, `"/etc/passwd"`, `"..%2f"`

## 🧪 Test Senaryoları ve Sonuçları
1. **Test 1 (Normal Request):** `/products?id=15` -> `ALLOW` (Saldırı yok)
2. **Test 2 (SQL Injection):** `/products?id=1' OR 1=1--` -> `BLOCK / SQL_INJECTION` (`HIGH`)
3. **Test 3 (Encoded SQL Injection):** `/products?id=1%27%20OR%201%3D1--` -> `BLOCK / SQL_INJECTION` (Yakalama başarılı)
4. **Test 4 (XSS):** `/search?q=<script>alert(1)</script>` -> `BLOCK / XSS` (`HIGH`)
5. **Test 5 (Path Traversal):** `/download?file=../../etc/passwd` -> `BLOCK / PATH_TRAVERSAL` (`MEDIUM`)

## 🔍 False Positive (Yanlış Pozitif) Analizi
* **Hangi request false-positive oluşturdu?** `/search?q=SQL UNION SELECT tutorial`
* **Hangi signature bu requesti yakaladı?** `signatures.py` içerisindeki `"union select"` imzası.
* **Kuralı tamamen kaldırmadan false-positive nasıl azaltılabilir?** Arama kelimelerinin parametre bağlamı (context) incelenebilir; örneğin sadece SQL anahtar kelimesi geçmesi yerine başında/sonunda boşluk veya SQL sentaks karakterleri (tırnak, eşittir işareti vb.) aranarak geliştirme yapılabilir.