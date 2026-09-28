from pathlib import Path

LOG = Path(__file__).parents[1] / "datasets" / "auth.log"

def parse_line(line: str) -> dict:
    # Satırın başındaki/sonundaki boşlukları temizle ve boşluk karakterlerine göre böl
    parts = line.strip().split()
    
    # Geri döneceğimiz sözlük
    parsed_data = {}
    
    # İlk parça her zaman timestamp'tir
    if len(parts) > 0:
        parsed_data["timestamp"] = parts[0]
        
    # Geriye kalan "user=admin", "status=FAILED" gibi parçaları = işaretinden bölüp sözlüğe ekliyoruz
    for part in parts[1:]:
        if "=" in part:
            key, value = part.split("=", 1)
            parsed_data[key] = value
            
    return parsed_data

def main():
    # Sayaçlarımızı tanımlıyoruz
    status_counts = {"SUCCESS": 0, "FAILED": 0}
    failed_ips = {} # Hangi IP'den kaç kez FAILED gelmiş tutacağız

    try:
        # Dosyayı okuma modunda açıyoruz
        with open(LOG, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                
                # İster 2: Boş satırları dikkate almayınız.
                if not line:
                    continue
                
                # İster 3: Satırı ayrıştırıp dict yapısına çeviriyoruz
                data = parse_line(line)
                
                # İster 4: SUCCESS ve FAILED durumlarını sayıyoruz
                status = data.get("status")
                if status in status_counts:
                    status_counts[status] += 1
                    
                # İster 5: FAILED durumundaki IP'leri sayıyoruz
                if status == "FAILED":
                    ip = data.get("src_ip")
                    if ip:
                        # Eğer ip sözlükte varsa değerini 1 artır, yoksa 0 kabul edip 1 ekle
                        failed_ips[ip] = failed_ips.get(ip, 0) + 1
                        
        # İster 6: En fazla başarısız giriş yapan IP'yi buluyoruz
        top_failed_ip = None
        if failed_ips:
            # failed_ips sözlüğündeki value değerlerine göre maksimum olanı (key, value) tuple'ı olarak döndürür
            top_failed_ip = max(failed_ips.items(), key=lambda x: x[1])

        # İster 7: Sonuçları ekrana yazdırıyoruz (Örnek çıktıya birebir uyacak şekilde)
        print(f"Status counts: {status_counts}")
        print(f"Top failed IP: {top_failed_ip}")

    except FileNotFoundError:
        print(f"Hata: Log dosyası bulunamadı. Lütfen '{LOG}' yolunu kontrol edin.")

if __name__ == "__main__":
    main()