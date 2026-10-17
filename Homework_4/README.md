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
Projenin ana dizininde veya `homework4` klasörünün içindeyken terminal üzerinden şu komut çalıştırılır:

```bash
python Homework_4/main.py