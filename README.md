# 🛡️ Secure Software Development Labs

Bu repository, **Güvenli Yazılım Geliştirme (Secure Software Development)** laboratuvar dersi kapsamında hafta hafta geliştirilen projeleri, ödevleri ve laboratuvar çalışmalarını içermektedir.

Kapsam; veri ayrıştırma (parsing), düzenli ifadeler (regex), veri doğrulama, REST API iletişimi, imza tabanlı WAF mantığı ve makine öğrenmesi ile ağ trafiğinde saldırı tespiti üzerine inşa edilmiştir.

## 📂 Haftalık Çalışmalar ve Klasör Yapısı

| Klasör / Hafta | Konu Başlığı | Kullanılan Teknolojiler | Durum |
| :--- | :--- | :--- | :---: |
| **`Homework_1.1` & `Homework_1.2`** | Ortam Kurulumu & Log Parser (HW-1) | Python, File I/O, Data Structures (Dict) | ✅ Tamamlandı |
| **`Homework_2`** | JSON İşleme, Regex IP Doğrulama & CSV Dışa Aktarma | Python (`json`, `re`, `csv`), Exception Handling | ✅ Tamamlandı |
| **`Homework_3`** | Mini Security Event API (Client-Server Haberleşmesi) | Python (`flask`, `requests`, `csv`), REST API, HTTP Status Codes | ✅ Tamamlandı |
| **`Homework_4`** | Mini Web Application Firewall (WAF) & Saldırı Tespiti | Python (`urllib`, `json`, `csv`), Normalization, Signature Engine | ✅ Tamamlandı |
| **`Homework_5`** | CyberGuard ML: Decision Tree & Random Forest ile Saldırı Tahmini | Python (`scikit-learn`, `streamlit`, `pandas`, `plotly`), Pipeline, Pytest | ✅ Tamamlandı |
| **`datasets`** | Projelerde kullanılan ortak veri setleri (`auth.log`, `events.jsonl` vb.) | - | 📦 Veri Deposu |

---

<details>
<summary><b>🤖 Homework_5 — CyberGuard Makine Öğrenmesi (Random Forest & Hiperparametre Deneyleri) Detayları</b></summary>

<br>

### 🎯 Çalışmanın Amacı
UNSW-NB15 veri seti (`175.341` eğitim, `82.332` test kaydı) üzerinde veri sızıntısını (`id`, `label`, `attack_cat`) önleyen bir `scikit-learn` Pipeline kurarak ağ trafiğini **Normal (0)** ve **Saldırı (1)** olarak sınıflandırmak; mevcut **Decision Tree** yapısına ek olarak **Random Forest** algoritmasını ve `max_depth` / `random_state` parametre kontrollerini Streamlit arayüzüne entegre etmektir.

### 🚀 Çalıştırma
```bash
cd Homework_5
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 📊 Deney Sonuçları Karşılaştırma Tablosu

| Deney | Algoritma | `max_depth` | `random_state` | Accuracy | Precision | Recall | F1-Score | TN | FP | FN | TP |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Deney 1** | Decision Tree | 10 | 42 | 0.8430 | 0.7864 | 0.9814 | 0.8732 | 24,919 | 12,081 | 845 | 44,487 |
| **Deney 2** | Random Forest | 10 | 42 | 0.8201 | 0.7548 | 0.9974 | 0.8593 | 22,309 | 14,691 | 118 | 45,214 |
| **Deney 3** | Random Forest | 5 | 42 | 0.8095 | 0.7430 | 1.0000 | 0.8525 | 21,318 | 15,682 | 1 | 45,331 |
| **Deney 4** | Random Forest | 20 | 42 | **0.8664** | **0.8101** | 0.9891 | **0.8907** | **26,491** | **10,509** | 494 | 44,838 |
| **Deney 5** | Random Forest | 10 | 4 | 0.8174 | 0.7517 | 0.9981 | 0.8575 | 22,052 | 14,948 | 85 | 45,247 |
| **Deney 6** | Random Forest | 10 | 359 | 0.8148 | 0.7488 | 0.9986 | 0.8559 | 21,816 | 15,184 | 64 | 45,268 |

### 🔍 Deney Yorumları
* **Decision Tree vs. Random Forest (`max_depth=10`):** Random Forest, kaçırılan saldırı sayısını (False Negative) `845`'ten `118`'e düşürerek Recall değerini `0.9974`'e çıkarmış, ancak yanlış alarm (False Positive) sayısında artış görülmüştür.
* **`max_depth` Etkisi (5 ➔ 10 ➔ 20):** Derinlik `5` iken model fazla sığ kaldığı için yüksek yanlış alarm (`15,682` FP) üretmiştir. Derinlik `20`'ye çıkarıldığında hem Accuracy (`0.8664`) hem F1-Score (`0.8907`) en iyi seviyesine ulaşmış, yanlış alarmlar `10,509`'a düşmüştür.
* **`random_state` Etkisi (42, 4, 359):** Farklı rastgelelik tohumlarında metrikler yalnızca binde birkaç oranında değişmiş (`Accuracy: 0.8148 - 0.8201`), bu da Random Forest modelinin kararlılığını doğrulamıştır.

<details>
<summary><b>📸 Deney Ekran Görüntülerini Göster / Gizle</b></summary>

<br>

**Deney 1 — Decision Tree (`max_depth=10`, `random_state=42`)**

![Decision Tree depth 10](<Homework_5/image/Decision Tree depth 10.png>)

**Deney 2 — Random Forest (`max_depth=10`, `random_state=42`)**

![Random Forest depth 10 rs 42](<Homework_5/image/Random Forest depth 10 rs 42.png>)

**Deney 3 — Random Forest (`max_depth=5`, `random_state=42`)**

![Random Forest depth 5](<Homework_5/image/Random Forest depth 5.png>)

**Deney 4 — Random Forest (`max_depth=20`, `random_state=42`)**

![Random Forest depth 20](<Homework_5/image/Random Forest depth 20.png>)

**Deney 5 — Random Forest (`max_depth=10`, `random_state=4`)**

![Random Forest depth 10 rs 4](<Homework_5/image/Random Forest depth 10 rs 4.png>)

**Deney 6 — Random Forest (`max_depth=10`, `random_state=359`)**

![Random Forest depth 10 rs 359](<Homework_5/image/Random Forest depth 10 rs 359.png>)
</details>
</details>

---
*Geliştirici: Fatma Çelik | Öğrenci No: 221450015*