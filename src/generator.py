from __future__ import annotations

import argparse
import csv
import io
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

from faker import Faker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "documents"
DEFAULT_LABELS_PATH = PROJECT_ROOT / "data" / "labels.csv"

FILE_TYPES = ("txt", "csv", "json")

# Senaryo adı -> etiket. Etiketler models.ScanResult.ml_prediction ile aynı.
SCENARIOS = {
    "temiz": "Safe",          # hassas veri yok
    "kisisel": "Sensitive",   # isim + e-posta + telefon
    "finansal": "Sensitive",  # kart numarası (Luhn geçerli)
    "gizli": "Sensitive",     # SECRET / CONFIDENTIAL / INTERNAL etiketi
    "yaniltici": "Safe",      # hassas gibi görünen ama olmayan değerler
}

LABEL_COLUMNS = [
    "filename",
    "file_type",
    "scenario",
    "label",
    "email_count",
    "phone_count",
    "card_count",
    "keyword_count",
]

EMAIL_DOMAINS = ("ornekmail.com", "posta.com.tr", "sirket.com.tr", "kurum.org.tr")
SECRET_KEYWORDS = ("SECRET", "CONFIDENTIAL", "INTERNAL")
# Gizlilik kelimesine benzeyen ama kural tarafından yakalanmaması gereken kelimeler.
LOOKALIKE_WORDS = ("secretariat", "internally", "confidentiality-free")

TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


@dataclass
class GeneratedDocument:
    """Diske yazılmadan önceki doküman içeriği."""

    scenario: str
    title: str
    rows: list[dict[str, str]]
    notes: list[str] = field(default_factory=list)
    email_count: int = 0
    phone_count: int = 0
    card_count: int = 0
    keyword_count: int = 0

    @property
    def label(self) -> str:
        return SCENARIOS[self.scenario]


# --------------------------------------------------------------------------
# Hassas değer üreticileri
# --------------------------------------------------------------------------

def luhn_check_digit(partial: str) -> int:
    """Luhn kontrol basamağını hesaplar (partial: kontrol basamağı hariç)."""
    total = 0
    for index, char in enumerate(reversed(partial)):
        digit = int(char)
        if index % 2 == 0:  # kontrol basamağı eklenince bunlar çift konuma geçer
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - total % 10) % 10


def passes_luhn(digits: str) -> bool:
    return luhn_check_digit(digits[:-1]) == int(digits[-1])


def make_card_number(rng: random.Random) -> str:
    """Luhn kontrolünü geçen 16 haneli sahte kart numarası üretir."""
    prefix = rng.choice(("4", "51", "52", "53", "54", "55"))
    body = prefix + "".join(str(rng.randint(0, 9)) for _ in range(15 - len(prefix)))
    digits = body + str(luhn_check_digit(body))
    if len(set(digits)) == 1:  # kuralın elediği anlamsız sayı; pratikte olmaz
        return make_card_number(rng)

    style = rng.choice(("plain", "space", "dash"))
    if style == "plain":
        return digits
    sep = " " if style == "space" else "-"
    return sep.join(digits[i:i + 4] for i in range(0, 16, 4))


def make_invalid_card_like(rng: random.Random) -> str:
    """16 haneli ama Luhn kontrolünden geçmeyen sayı (ör. sipariş numarası)."""
    body = "".join(str(rng.randint(0, 9)) for _ in range(15))
    good = luhn_check_digit(body)
    bad = (good + rng.randint(1, 9)) % 10
    return body + str(bad)


def make_phone(rng: random.Random) -> str:
    """Kuralın tanıdığı biçimlerden birinde Türkiye cep telefonu üretir."""
    area = f"5{rng.randint(0, 5)}{rng.randint(0, 9)}"
    a = f"{rng.randint(100, 999)}"
    b = f"{rng.randint(0, 99):02d}"
    c = f"{rng.randint(0, 99):02d}"
    style = rng.choice(("0 space", "+90", "parens", "plain", "dash"))
    if style == "0 space":
        return f"0{area} {a} {b} {c}"
    if style == "+90":
        return f"+90 {area} {a} {b} {c}"
    if style == "parens":
        return f"0 ({area}) {a} {b} {c}"
    if style == "dash":
        return f"0{area}-{a}-{b}-{c}"
    return f"0{area}{a}{b}{c}"


def make_email(fake: Faker, rng: random.Random, first: str, last: str) -> str:
    # Önce Türkçe harfleri dönüştür, sonra küçült: "İ".lower() ASCII değildir.
    raw = f"{first}.{last}".translate(TR_ASCII).lower()
    local = "".join(ch for ch in raw if ch.isascii() and (ch.isalnum() or ch == "."))
    if rng.random() < 0.4:
        local += str(rng.randint(1, 99))
    return f"{local}@{rng.choice(EMAIL_DOMAINS)}"


def make_date(fake: Faker) -> str:
    return fake.date_between(start_date="-1y", end_date="today").isoformat()


def make_amount(rng: random.Random) -> str:
    return f"{rng.randint(50, 25000)}.{rng.randint(0, 99):02d}"


# --------------------------------------------------------------------------
# Senaryolar
# --------------------------------------------------------------------------
# Kural: tüm hassas (ve yanıltıcı) değerler rows içinde durur. notes yalnızca
# nötr metindir. Böylece CSV (sadece rows) ile TXT/JSON aynı sayımları verir.

NEUTRAL_NOTES = (
    "Toplantıda haftalık hedefler gözden geçirildi.",
    "Bir sonraki değerlendirme ay sonunda yapılacak.",
    "Raporun güncel hali ekip klasörüne eklendi.",
    "Süreçte gecikme yaşanmadı, planlanan adımlar tamamlandı.",
    "Ekip içi geri bildirimler olumlu yönde.",
    "Stok durumu her hafta güncellenmektedir.",
)


def _notes(rng: random.Random) -> list[str]:
    return rng.sample(NEUTRAL_NOTES, k=rng.randint(1, 3))


def scenario_temiz(fake: Faker, rng: random.Random) -> GeneratedDocument:
    rows = [
        {
            "urun": fake.word().capitalize() + " " + rng.choice(("Seti", "Paketi", "Modeli")),
            "sehir": fake.city(),
            "stok": str(rng.randint(0, 500)),
            "fiyat": make_amount(rng),
            "tarih": make_date(fake),
        }
        for _ in range(rng.randint(3, 8))
    ]
    return GeneratedDocument("temiz", f"{fake.company()} ürün listesi", rows, _notes(rng))


def scenario_kisisel(fake: Faker, rng: random.Random) -> GeneratedDocument:
    doc = GeneratedDocument("kisisel", "Müşteri iletişim listesi", [], _notes(rng))
    for _ in range(rng.randint(2, 6)):
        first, last = fake.first_name(), fake.last_name()
        row = {"ad_soyad": f"{first} {last}", "sehir": fake.city(), "eposta": "", "telefon": ""}
        if rng.random() < 0.8:
            row["eposta"] = make_email(fake, rng, first, last)
            doc.email_count += 1
        if rng.random() < 0.8 or not row["eposta"]:
            row["telefon"] = make_phone(rng)
            doc.phone_count += 1
        doc.rows.append(row)
    return doc


def scenario_finansal(fake: Faker, rng: random.Random) -> GeneratedDocument:
    doc = GeneratedDocument("finansal", "Ödeme kayıtları", [], _notes(rng))
    for _ in range(rng.randint(2, 6)):
        doc.rows.append({
            "musteri": fake.name(),
            "kart_no": make_card_number(rng),
            "tutar": make_amount(rng),
            "tarih": make_date(fake),
        })
        doc.card_count += 1
    return doc


def scenario_gizli(fake: Faker, rng: random.Random) -> GeneratedDocument:
    doc = GeneratedDocument("gizli", f"{fake.company()} iç yazışma", [], _notes(rng))
    for _ in range(rng.randint(1, 4)):
        doc.rows.append({
            "konu": rng.choice(("Bütçe planı", "Birleşme görüşmesi", "Yeni ürün yol haritası",
                                "Personel değerlendirmesi", "Tedarikçi sözleşmesi")),
            "sorumlu": fake.name(),
            "siniflandirma": rng.choice(SECRET_KEYWORDS),
            "tarih": make_date(fake),
        })
        doc.keyword_count += 1
    return doc


def scenario_yaniltici(fake: Faker, rng: random.Random) -> GeneratedDocument:
    """Hassas veri yok, ama kuralları yanıltabilecek değerler var.

    - Luhn'dan geçmeyen 16 haneli sipariş numarası (kart değil)
    - 12 haneli kargo takip numarası (kart için çok kısa)
    - 4 haneli dahili hat (telefon değil)
    - 'secretariat', 'internally' gibi benzer kelimeler
    """
    rows = [
        {
            "siparis_no": make_invalid_card_like(rng),
            "kargo_takip": "".join(str(rng.randint(0, 9)) for _ in range(12)),
            "dahili_hat": str(rng.randint(1000, 9999)),
            "aciklama": f"Reviewed {rng.choice(LOOKALIKE_WORDS)} by {fake.company()}",
            "tarih": make_date(fake),
        }
        for _ in range(rng.randint(2, 6))
    ]
    return GeneratedDocument("yaniltici", "Sipariş takip listesi", rows, _notes(rng))


SCENARIO_BUILDERS = {
    "temiz": scenario_temiz,
    "kisisel": scenario_kisisel,
    "finansal": scenario_finansal,
    "gizli": scenario_gizli,
    "yaniltici": scenario_yaniltici,
}


# --------------------------------------------------------------------------
# Dosya biçimleri
# --------------------------------------------------------------------------

def render(doc: GeneratedDocument, file_type: str) -> str:
    if file_type == "txt":
        lines = [doc.title, "", *doc.notes, ""]
        for row in doc.rows:
            lines.append(" | ".join(f"{k}: {v}" for k, v in row.items() if v))
        return "\n".join(lines) + "\n"

    if file_type == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(doc.rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(doc.rows)
        return buffer.getvalue()

    if file_type == "json":
        payload = {"baslik": doc.title, "notlar": doc.notes, "kayitlar": doc.rows}
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"

    raise ValueError(f"Bilinmeyen dosya türü: {file_type}")


# --------------------------------------------------------------------------
# Ana akış
# --------------------------------------------------------------------------

def generate_dataset(
    count: int = 650,
    seed: int = 42,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    labels_path: Path = DEFAULT_LABELS_PATH,
) -> list[dict[str, str | int]]:
    """count adet doküman üretir, diske yazar ve etiket satırlarını döndürür.

    Senaryolar ve dosya türleri sırayla dağıtılır; böylece her senaryodan
    ve her türden yaklaşık eşit sayıda doküman olur.
    """
    if count < 1:
        raise ValueError("count en az 1 olmalı")

    output_dir = Path(output_dir)
    labels_path = Path(labels_path)
    if output_dir.exists() and not output_dir.is_dir():
        raise NotADirectoryError(
            f"{output_dir} bir klasör değil, dosya. Silip tekrar çalıştırın."
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    # Önceki üretimden kalan dosyaları temizle (yalnızca bizim uzantılarımız).
    for old in output_dir.iterdir():
        if old.is_file() and old.suffix.lstrip(".") in FILE_TYPES:
            old.unlink()

    fake = Faker("tr_TR")
    fake.seed_instance(seed)
    rng = random.Random(seed)

    scenario_names = list(SCENARIOS)
    labels: list[dict[str, str | int]] = []

    for index in range(count):
        scenario = scenario_names[index % len(scenario_names)]
        file_type = FILE_TYPES[(index // len(scenario_names)) % len(FILE_TYPES)]
        doc = SCENARIO_BUILDERS[scenario](fake, rng)

        filename = f"{scenario}_{index:04d}.{file_type}"
        (output_dir / filename).write_text(render(doc, file_type), encoding="utf-8")

        labels.append({
            "filename": filename,
            "file_type": file_type,
            "scenario": scenario,
            "label": doc.label,
            "email_count": doc.email_count,
            "phone_count": doc.phone_count,
            "card_count": doc.card_count,
            "keyword_count": doc.keyword_count,
        })

    labels_path.parent.mkdir(parents=True, exist_ok=True)
    with labels_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LABEL_COLUMNS)
        writer.writeheader()
        writer.writerows(labels)

    return labels


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik DLP test dokümanları üretir.")
    parser.add_argument("--count", type=int, default=650, help="doküman sayısı (varsayılan 650)")
    parser.add_argument("--seed", type=int, default=42, help="tekrarlanabilirlik için seed")
    args = parser.parse_args()

    labels = generate_dataset(count=args.count, seed=args.seed)
    sensitive = sum(1 for row in labels if row["label"] == "Sensitive")
    print(f"{len(labels)} doküman üretildi: {sensitive} Sensitive, {len(labels) - sensitive} Safe")
    print(f"Dokümanlar: {DEFAULT_OUTPUT_DIR}")
    print(f"Etiketler:  {DEFAULT_LABELS_PATH}")


if __name__ == "__main__":
    main()
