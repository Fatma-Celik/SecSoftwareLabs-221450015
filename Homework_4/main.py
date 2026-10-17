import json
import csv
from pathlib import Path
from normalizer import normalize
from detector import detect_attack

DATA_PATH = Path(__file__).parent / "test_requests.json"
CSV_OUT = Path(__file__).parent / "alerts.csv"

def main():
    total_requests = 0
    allowed_count = 0
    blocked_count = 0
    
    attack_stats = {
        "SQL_INJECTION": 0,
        "XSS": 0,
        "PATH_TRAVERSAL": 0
    }
    
    alerts_to_write = []

    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            requests_data = json.load(f)
    except FileNotFoundError:
        print(f"Hata: {DATA_PATH} dosyası bulunamadı.")
        return
    except json.JSONDecodeError:
        print("Hata: test_requests.json geçerli bir JSON formatında değil.")
        return

    for req in requests_data:
        if not isinstance(req, dict):
            continue
            
        src_ip = req.get("src_ip", "UNKNOWN_IP")
        method = req.get("method", "GET")
        url = req.get("url")

        if not url:
            total_requests += 1
            allowed_count += 1 
            continue

        total_requests += 1

        normalized_url = normalize(url)
        attack_type, severity = detect_attack(normalized_url)

        if attack_type != "NONE":
            action = "BLOCK"
            blocked_count += 1
            if attack_type in attack_stats:
                attack_stats[attack_type] += 1

            alerts_to_write.append({
                "src_ip": src_ip,
                "method": method,
                "url": url,
                "attack": attack_type,
                "severity": severity,
                "action": action
            })
        else:
            action = "ALLOW"
            allowed_count += 1

        print(f"IP      : {src_ip}")
        print(f"URL     : {url}")
        print(f"Attack  : {attack_type}")
        print(f"Severity: {severity}")
        print(f"Action  : {action}")
        print("-" * 40)

    basliklar = ["src_ip", "method", "url", "attack", "severity", "action"]
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=basliklar)
        writer.writeheader()
        writer.writerows(alerts_to_write)

    print("=" * 30)
    print("WAF ANALİZ İSTATİSTİKLERİ")
    print("=" * 30)
    print(f"Toplam Request : {total_requests}")
    print(f"Allowed        : {allowed_count}")
    print(f"Blocked        : {blocked_count}\n")
    print(f"SQL Injection  : {attack_stats['SQL_INJECTION']}")
    print(f"XSS            : {attack_stats['XSS']}")
    print(f"Path Traversal : {attack_stats['PATH_TRAVERSAL']}")
    print("=" * 30)
    print(f"Uyarılar {CSV_OUT.name} dosyasına kaydedildi.")

if __name__ == "__main__":
    main()