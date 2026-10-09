import json
import re
import csv  # DÜZELTME: csv kütüphanesi eklendi
from pathlib import Path

DATA = Path(__file__).parents[1] / "datasets" / "events.jsonl"
CSV_OUT = Path(__file__).parent / "failed_events.csv"  

IP_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")

def main():
    toplam_olay = 0
    gecerli_failed_sayisi = 0
    csv_icin_liste = []

    try: 
        with open(DATA, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue

                try:  
                    veri = json.loads(line)
                    toplam_olay += 1

                    durum = veri.get("status")
                    if durum == "FAILED":
                        ip = veri.get("src_ip", "")
                        if ip and IP_RE.match(ip):
                            gecerli_failed_sayisi += 1
                            csv_icin_liste.append(veri)
                        else:
                            print(f"Geçersiz IP: {ip}")
                            
                except json.JSONDecodeError: 
                    print(f"Geçersiz JSON: {line}")
                    continue

    except FileNotFoundError:
        print(f"Hata: {DATA} dosyası bulunamadı.")
        return

    basliklar = ["timestamp", "event_id", "src_ip", "user", "status"]

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=basliklar, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(csv_icin_liste)  

    print(f"Total events: {toplam_olay}")
    print(f"Failed events: {gecerli_failed_sayisi}")
    print(f"CSV oluşturuldu: failed_events.csv")

if __name__ == "__main__":
    main()