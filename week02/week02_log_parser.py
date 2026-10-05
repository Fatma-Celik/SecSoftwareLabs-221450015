from pathlib import Path

LOG = Path(__file__).parents[1] / "datasets" / "auth.log"


def parse_line(line: str) -> dict:
    parca = line.strip().split()

    bolunmus_veri = {}
    if parca:
        bolunmus_veri["timestamp"] = parca[0]

    for paramparca in parca[1:]:
        if "=" in paramparca:
            key, value = paramparca.split("=", 1)
            bolunmus_veri[key] = value

    return bolunmus_veri


def main():
    verileri_sayalim = {"SUCCESS": 0, "FAILED": 0}
    hatalı_ip_sayisi = {}

    try:
        with open(LOG, "r", encoding="utf-8") as file:
            for raw_line in file:
                line = raw_line.strip()
                if not line:
                    continue

                veri = parse_line(line)
                durum = veri.get("status")

                if durum in verileri_sayalim:
                    verileri_sayalim[durum] += 1

                if durum == "FAILED":
                    ip = veri.get("src_ip")
                    if ip:
                        hatalı_ip_sayisi[ip] = hatalı_ip_sayisi.get(ip, 0) + 1

    except FileNotFoundError:
        print(f"Log Dosyası Bulunamadı: {LOG}")
        return

    en_cok_hatali_ip = None
    if hatalı_ip_sayisi:
        en_cok_hatali_ip = max(hatalı_ip_sayisi.items(), key=lambda x: x[1])[0]

    print(f"BAŞARILI: {verileri_sayalim['SUCCESS']}")
    print(f"HATALI: {verileri_sayalim['FAILED']}")
    print(f"En Çok Hatalı IP: {en_cok_hatali_ip}")


if __name__ == "__main__":
    main()