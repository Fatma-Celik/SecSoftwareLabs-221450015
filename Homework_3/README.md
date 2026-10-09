# Homework 3 - Mini Security Event API

## 🎯 Ödevin Amacı
Bu ödevin amacı; HTTP protokolü, REST API mimarisi, JSON veri formatı, HTTP durum kodları (status codes) ve hata yönetimi kavramlarını uygulamalı olarak öğrenmektir. Projede sadece dışarıdan veri çekmekle kalınmamış, hem veriyi sunan (`server.py`) hem de bu veriyi tüketip analiz eden (`client.py`) iki farklı uygulama geliştirilerek Client-Server (İstemci-Sunucu) iletişiminin temelleri atılmıştır.

## 🚀 Uygulamaların Çalıştırılması

Sistem iki bileşenden oluştuğu için iki ayrı terminal sekmesi kullanılmalıdır.

**1. Sunucunun (Server) Başlatılması:**
İlk terminalde aşağıdaki komut çalıştırılarak Flask sunucusu ayağa kaldırılır ve terminal açık bırakılır:
```bash
python server.py
```

**2. İstemcinin (Client) Başlatılması:**
İkinci bir terminal açılarak veri çekme, analiz ve CSV oluşturma işlemleri için istemci çalıştırılır:
```bash
python client.py
```

## 🔗 Kullanılan Endpointler
Server uygulaması (http://127.0.0.1:5000) üzerinden aşağıdaki REST API endpointleri desteklenmektedir:
* `GET /api/events` : Sistemdeki tüm güvenlik olaylarını (8 adet) JSON formatında döndürür.
* `GET /api/events/high` : Sadece "severity" (önem) derecesi yüksek (high) olan olayları filtreleyip döndürür.
* `GET /api/summary` : Sistemdeki olayların (low, medium, high) istatistiksel özetini döndürür.

## 🧪 Test Edilen Senaryolar ve Sonuçları

Geliştirilen sistemin hata toleransını ölçmek için 3 farklı senaryo test edilmiştir:

### Test 1: Normal Çalışma (Başarılı)
Sunucu açıkken Client çalıştırıldığında veriler başarıyla çekilir, hesaplamalar yapılır ve `high_events.csv` dosyası oluşturulur.
![Test 1 - Normal Çalışma](Test1.png)

### Test 2: Sunucu Kapalı İken (Connection Error)
Sunucu kapalı durumdayken Client çalıştırıldığında programın kontrolsüz çökmesi engellenmiş, kullanıcıya anlamlı bir bağlantı hatası döndürülmüştür.
![Test 2 - Bağlantı Hatası](Test2.png)

### Test 3: Yanlış Endpoint (HTTP 404 Error)
Client üzerinden var olmayan bir endpoint (örneğin `/api/events/heloow`) çağrıldığında sistem bu durumu yakalamış ve `404 Not Found` hatasını terminale yansıtmıştır.
![Test 3 - 404 Hatası](Test3.png)

## ✅ Teslim Kontrol Listesi Durumu
- [x] `homework3` klasörü oluşturuldu.
- [x] `server.py` ve `client.py` çalışıyor.
- [x] En az 8 güvenlik olayı (low, medium, high severity ile) bulunuyor.
- [x] İstenen tüm endpointler oluşturuldu ve çalışıyor.
- [x] Geçersiz endpoint için 404 yönetimi yapıldı.
- [x] Client analizleri (toplam olay, dağılım, filtreleme) yapıyor.
- [x] `high_events.csv` başarıyla oluşturuluyor.
- [x] API Timeout özelliği ve kapsamlı Hata Yönetimi (Try/Except) eklendi.