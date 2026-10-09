import requests
import csv
from pathlib import Path

CSV_OUT = Path(__file__).parent / "high_events.csv"
API_URL = "http://127.0.0.1:5000/api/events" #Test 1 için bu URL Kullandım.
#API_URL = "http://127.0.0.1:5000/api/events/heloow" #Test 3 için bu URL Kullandım.

def main():
    try:
        response = requests.get(API_URL, timeout=5)
        
        response.raise_for_status()

        events = response.json()
        
        print("API bağlantısı başarılı.")

        toplam_olay = len(events)
        print(f"Toplam olay: {toplam_olay}\n")
        
        low_count = sum(1 for e in events if e.get("severity") == "low")
        medium_count = sum(1 for e in events if e.get("severity") == "medium")
        high_count = sum(1 for e in events if e.get("severity") == "high")
        
        print("Severity dağılımı:")
        print(f"LOW    : {low_count}")
        print(f"MEDIUM : {medium_count}")
        print(f"HIGH   : {high_count}\n")
        
        high_events = [e for e in events if e.get("severity") == "high"]
        
        print("HIGH SEVERITY EVENTS")
        for e in high_events:
            print(f"ID: {e['id']}")
            print(f"Type: {e['type']}\n")
            
        basliklar = ["id", "severity", "type"]
        with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=basliklar)
            writer.writeheader()
            writer.writerows(high_events)

    except requests.exceptions.HTTPError as e:

        print(f"HTTP hatası: {response.status_code}")
        
    except requests.exceptions.ConnectionError:

        print("API sunucusuna bağlanılamadı. Lütfen sunucunun açık olduğundan emin olun.")
        
    except requests.exceptions.Timeout:
        print("İstek zaman aşımına uğradı (Timeout).")
        
    except Exception as e:
        print(f"Beklenmeyen bir hata oluştu: {e}")

if __name__ == "__main__":
    main()