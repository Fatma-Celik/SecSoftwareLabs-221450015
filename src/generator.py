"""Sahte (sentetik) doküman üretici.

Faker ile Türkçe isim, şirket ve şehir üretir; hassas değerleri (e-posta,
telefon, kart benzeri numara, gizlilik kelimesi) kontrollü olarak dokümanlara
koyar. Her dokümanın etiketi üretim sırasında, dokümanı üreten şablona göre
yazılır; DLP kurallarının çıktısından türetilmez.

Beş senaryo tipi (görev dağılımındaki sırayla):
    1. normal     - hiç hassas veri yok                       -> SAFE
    2. tek_tur    - tek bir hassas veri türü                  -> SENSITIVE
    3. coklu_tur  - birden fazla hassas veri türü             -> SENSITIVE
    4. benzer     - hassas veriye benzeyen ama eşleşmeyen     -> SAFE
    5. karisik    - çoğu normal, arada hassas veri            -> SENSITIVE

Her senaryoda 4 şablon vardır (toplam 20). Aynı şablondan gelen dokümanlar
birbirine çok benzer; ML train/test ayrımı template_id'ye göre yapılır.

Kullanım:
    python -m src.generator                 # 650 doküman, seed 42
    python -m src.generator --count 800 --seed 7
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from faker import Faker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "documents"
DEFAULT_LABELS_PATH = PROJECT_ROOT / "data" / "labels.csv"
DEFAULT_CORRUPT_DIR = PROJECT_ROOT / "data" / "bozuk"

FILE_TYPES = ("txt", "csv", "json")
SAFE, SENSITIVE = "SAFE", "SENSITIVE"

SCENARIO_LABELS = {
    "normal": SAFE,
    "tek_tur": SENSITIVE,
    "coklu_tur": SENSITIVE,
    "benzer": SAFE,
    "karisik": SENSITIVE,
}

# İlk dört sütun görev tanımındaki zorunlu sütunlar; geri kalanı test ve
# analiz için yardımcı bilgidir.
LABEL_COLUMNS = [
    "filename",
    "label",
    "template_id",
    "scenario_type",
    "file_type",
    "email_count",
    "phone_count",
    "card_count",
    "keyword_count",
]

EMAIL_DOMAINS = ("ornekmail.com", "posta.com.tr", "sirket.com.tr", "kurum.org.tr")
SECRET_KEYWORDS = ("SECRET", "CONFIDENTIAL", "INTERNAL")
TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

NEUTRAL_NOTES = (
    "Toplantıda haftalık hedefler gözden geçirildi.",
    "Bir sonraki değerlendirme ay sonunda yapılacak.",
    "Raporun güncel hali ekip klasörüne eklendi.",
    "Süreçte gecikme yaşanmadı, planlanan adımlar tamamlandı.",
    "Ekip içi geri bildirimler olumlu yönde.",
    "Stok durumu her hafta güncellenmektedir.",
    "Bütçe kalemleri bir önceki dönemle karşılaştırıldı.",
    "Eğitim programı için katılımcı listesi netleşti.",
    "Ofis taşınma planı ikinci çeyreğe ertelendi.",
    "Yeni tedarik süreci pilot olarak iki şubede deneniyor.",
)


@dataclass
class GeneratedDocument:
    """Diske yazılmadan önceki doküman içeriği."""

    title: str
    rows: list[dict[str, str]]
    notes: list[str] = field(default_factory=list)
    email_count: int = 0
    phone_count: int = 0
    card_count: int = 0
    keyword_count: int = 0


# --------------------------------------------------------------------------
# Hassas ve benzer değer üreticileri
# --------------------------------------------------------------------------

def luhn_check_digit(partial: str) -> int:
    """Luhn kontrol basamağını hesaplar (partial: kontrol basamağı hariç)."""
    total = 0
    for index, char in enumerate(reversed(partial)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - total % 10) % 10


def passes_luhn(digits: str) -> bool:
    return luhn_check_digit(digits[:-1]) == int(digits[-1])


def make_card_number(rng: random.Random) -> str:
    """Luhn kontrolünü geçen 16 haneli sahte kart numarası (gerçek kart değil)."""
    prefix = rng.choice(("4", "51", "52", "53", "54", "55"))
    body = prefix + "".join(str(rng.randint(0, 9)) for _ in range(15 - len(prefix)))
    digits = body + str(luhn_check_digit(body))
    style = rng.choice(("plain", "space", "dash"))
    if style == "plain":
        return digits
    sep = " " if style == "space" else "-"
    return sep.join(digits[i:i + 4] for i in range(0, 16, 4))


def make_invalid_card_like(rng: random.Random) -> str:
    """16 haneli ama Luhn kontrolünden geçmeyen sayı (ör. sipariş numarası)."""
    body = "".join(str(rng.randint(0, 9)) for _ in range(15))
    good = luhn_check_digit(body)
    return body + str((good + rng.randint(1, 9)) % 10)


def make_phone(rng: random.Random) -> str:
    """Kuralın tanıdığı biçimlerden birinde Türkiye cep telefonu."""
    area = f"5{rng.randint(0, 5)}{rng.randint(0, 9)}"
    a, b, c = f"{rng.randint(100, 999)}", f"{rng.randint(0, 99):02d}", f"{rng.randint(0, 99):02d}"
    return rng.choice((
        f"0{area} {a} {b} {c}",
        f"+90 {area} {a} {b} {c}",
        f"0 ({area}) {a} {b} {c}",
        f"0{area}-{a}-{b}-{c}",
        f"0{area}{a}{b}{c}",
    ))


def make_phone_like(rng: random.Random) -> str:
    """Telefona benzeyen ama geçerli alan kodu olmayan numara (6xx-9xx)."""
    return f"0{rng.randint(6, 9)}{rng.randint(10, 99)} {rng.randint(100, 999)} " \
           f"{rng.randint(0, 99):02d} {rng.randint(0, 99):02d}"


def make_email(rng: random.Random, first: str, last: str) -> str:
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


def _notes(rng: random.Random, low: int = 0, high: int = 4) -> list[str]:
    return rng.sample(NEUTRAL_NOTES, k=rng.randint(low, high))


def _person(fake: Faker) -> tuple[str, str]:
    return fake.first_name(), fake.last_name()


# --------------------------------------------------------------------------
# Şablonlar
# --------------------------------------------------------------------------
# Kural: sayılan tüm hassas değerler rows içinde durur, notes yalnızca nötr
# metindir. CSV yalnızca rows'u yazdığı için TXT/CSV/JSON aynı sayımı verir.
# Bir satırdaki tüm sütunlar aynı olmalı (CSV başlığı ilk satırdan alınır).

# ---- 1. normal (SAFE)

def t_n01_stok(fake, rng):
    rows = [{"urun": f"{fake.word().capitalize()} {rng.choice(('Seti', 'Paketi', 'Modeli'))}",
             "sehir": fake.city(), "stok": str(rng.randint(0, 500)),
             "fiyat": make_amount(rng), "tarih": make_date(fake)}
            for _ in range(rng.randint(3, 20))]
    return GeneratedDocument(f"{fake.company()} ürün listesi", rows, _notes(rng))


def t_n02_toplanti(fake, rng):
    rows = [{"konu": rng.choice(("Bütçe", "İşe alım", "Pazarlama", "Eğitim", "Satın alma")),
             "katilimci": fake.name(), "karar": rng.choice(("Onaylandı", "Ertelendi", "İncelenecek")),
             "tarih": make_date(fake)}
            for _ in range(rng.randint(2, 12))]
    return GeneratedDocument("Toplantı notları", rows, _notes(rng, 1, 6))


def t_n03_etkinlik(fake, rng):
    rows = [{"etkinlik": rng.choice(("Seminer", "Atölye", "Panel", "Fuar")),
             "sehir": fake.city(), "kontenjan": str(rng.randint(10, 300)), "tarih": make_date(fake)}
            for _ in range(rng.randint(1, 10))]
    return GeneratedDocument("Etkinlik takvimi", rows, _notes(rng))


def t_n04_gorev(fake, rng):
    rows = [{"gorev": rng.choice(("Rapor hazırlama", "Test", "Tasarım", "Kurulum", "Dokümantasyon")),
             "sorumlu": fake.name(), "durum": rng.choice(("Açık", "Devam ediyor", "Tamamlandı")),
             "bitis": make_date(fake)}
            for _ in range(rng.randint(3, 15))]
    return GeneratedDocument("Proje görev listesi", rows, _notes(rng))


# ---- 2. tek_tur (SENSITIVE): tek bir hassas veri türü

def t_s01_eposta(fake, rng):
    doc = GeneratedDocument("Bülten abone listesi", [], _notes(rng))
    for _ in range(rng.randint(1, 10)):
        first, last = _person(fake)
        doc.rows.append({"ad_soyad": f"{first} {last}", "eposta": make_email(rng, first, last)})
        doc.email_count += 1
    return doc


def t_s02_telefon(fake, rng):
    doc = GeneratedDocument("Telefon rehberi", [], _notes(rng))
    for _ in range(rng.randint(1, 10)):
        doc.rows.append({"ad_soyad": fake.name(), "sehir": fake.city(), "telefon": make_phone(rng)})
        doc.phone_count += 1
    return doc


def t_s03_kart(fake, rng):
    doc = GeneratedDocument("Ödeme kayıtları", [], _notes(rng))
    for _ in range(rng.randint(1, 8)):
        doc.rows.append({"musteri": fake.name(), "kart_no": make_card_number(rng),
                         "tutar": make_amount(rng), "tarih": make_date(fake)})
        doc.card_count += 1
    return doc


def t_s04_gizli(fake, rng):
    doc = GeneratedDocument(f"{fake.company()} iç yazışma", [], _notes(rng))
    for _ in range(rng.randint(1, 5)):
        doc.rows.append({"konu": rng.choice(("Bütçe planı", "Birleşme görüşmesi", "Yol haritası",
                                             "Tedarikçi sözleşmesi")),
                         "sorumlu": fake.name(), "siniflandirma": rng.choice(SECRET_KEYWORDS),
                         "tarih": make_date(fake)})
        doc.keyword_count += 1
    return doc


# ---- 3. coklu_tur (SENSITIVE): birden fazla hassas veri türü

def t_m01_iletisim(fake, rng):
    doc = GeneratedDocument("Müşteri iletişim listesi", [], _notes(rng))
    for _ in range(rng.randint(2, 10)):
        first, last = _person(fake)
        doc.rows.append({"ad_soyad": f"{first} {last}", "eposta": make_email(rng, first, last),
                         "telefon": make_phone(rng)})
        doc.email_count += 1
        doc.phone_count += 1
    return doc


def t_m02_odeme_iletisim(fake, rng):
    doc = GeneratedDocument("Abonelik ödemeleri", [], _notes(rng))
    for _ in range(rng.randint(2, 8)):
        first, last = _person(fake)
        doc.rows.append({"musteri": f"{first} {last}", "eposta": make_email(rng, first, last),
                         "kart_no": make_card_number(rng), "tutar": make_amount(rng)})
        doc.email_count += 1
        doc.card_count += 1
    return doc


def t_m03_personel(fake, rng):
    doc = GeneratedDocument("Personel kayıtları", [], _notes(rng))
    level = rng.choice(SECRET_KEYWORDS)
    for _ in range(rng.randint(2, 8)):
        doc.rows.append({"ad_soyad": fake.name(), "telefon": make_phone(rng),
                         "departman": rng.choice(("İK", "Finans", "Satış", "BT")),
                         "siniflandirma": level})
        doc.phone_count += 1
        doc.keyword_count += 1
    return doc


def t_m04_tam_kayit(fake, rng):
    doc = GeneratedDocument("Müşteri kartı", [], _notes(rng))
    level = rng.choice(SECRET_KEYWORDS)
    for _ in range(rng.randint(1, 5)):
        first, last = _person(fake)
        doc.rows.append({"ad_soyad": f"{first} {last}", "eposta": make_email(rng, first, last),
                         "telefon": make_phone(rng), "kart_no": make_card_number(rng),
                         "siniflandirma": level})
        doc.email_count += 1
        doc.phone_count += 1
        doc.card_count += 1
        doc.keyword_count += 1
    return doc


# ---- 4. benzer (SAFE): hassas veriye benzeyen ama eşleşmemesi gereken

def t_b01_siparis(fake, rng):
    rows = [{"siparis_no": make_invalid_card_like(rng),
             "kargo_takip": "".join(str(rng.randint(0, 9)) for _ in range(12)),
             "tutar": make_amount(rng), "tarih": make_date(fake)}
            for _ in range(rng.randint(2, 15))]
    return GeneratedDocument("Sipariş takip listesi", rows, _notes(rng))


def t_b02_fatura(fake, rng):
    rows = [{"fatura_no": make_invalid_card_like(rng), "firma": fake.company(),
             "dahili_hat": str(rng.randint(1000, 9999)), "vade": make_date(fake),
             "tarih_kodu": make_date(fake).replace("-", "")}
            for _ in range(rng.randint(2, 12))]
    return GeneratedDocument("Fatura listesi", rows, _notes(rng))


def t_b03_kelime(fake, rng):
    # 'internally', 'secretariat', 'confidentiality' gizlilik kelimesi değildir;
    # 'destek@sirket' alan adı uzantısı olmadığı için e-posta değildir.
    rows = [{"birim": rng.choice(("Genel secretariat", "Hukuk", "Destek")),
             "aciklama": rng.choice(("Reviewed internally", "No confidentiality clause",
                                     "Secretariat approval pending")),
             "iletisim": f"destek@{rng.choice(('sirket', 'kurum', 'ofis'))}",
             "tarih": make_date(fake)}
            for _ in range(rng.randint(2, 10))]
    return GeneratedDocument("Birim yazışma özeti", rows, _notes(rng))


def t_b04_teknik(fake, rng):
    rows = [{"cihaz": rng.choice(("Yazıcı", "Sunucu", "Modem", "Kamera")),
             "ip": f"192.168.{rng.randint(0, 255)}.{rng.randint(1, 254)}",
             "surum": f"v{rng.randint(1, 9)}.{rng.randint(0, 20)}.{rng.randint(0, 9)}",
             "referans_kodu": make_phone_like(rng), "seri_no": str(rng.randint(10**9, 10**10 - 1))}
            for _ in range(rng.randint(2, 15))]
    return GeneratedDocument("Cihaz envanteri", rows, _notes(rng))


# ---- 5. karisik (SENSITIVE): çoğu satır normal, bir-iki satırda hassas veri

def t_k01_destek(fake, rng):
    doc = GeneratedDocument("Destek talepleri", [], _notes(rng, 2, 6))
    n = rng.randint(5, 20)
    hits = set(rng.sample(range(n), k=rng.randint(1, 2)))
    for i in range(n):
        note = ""
        if i in hits:
            first, last = _person(fake)
            note = f"Geri dönüş için {make_email(rng, first, last)} adresine yazılacak"
            doc.email_count += 1
        doc.rows.append({"talep": rng.choice(("Şifre sıfırlama", "Fatura sorusu", "Kurulum")),
                         "durum": rng.choice(("Açık", "Kapalı")), "not": note,
                         "tarih": make_date(fake)})
    return doc


def t_k02_iade(fake, rng):
    doc = GeneratedDocument("İade işlemleri", [], _notes(rng, 2, 6))
    n = rng.randint(5, 20)
    hits = set(rng.sample(range(n), k=rng.randint(1, 2)))
    for i in range(n):
        note = ""
        if i in hits:
            note = f"İade {make_card_number(rng)} numaralı karta yapıldı"
            doc.card_count += 1
        doc.rows.append({"urun": fake.word().capitalize(), "tutar": make_amount(rng),
                         "aciklama": note, "tarih": make_date(fake)})
    return doc


def t_k03_proje(fake, rng):
    doc = GeneratedDocument("Proje durum raporu", [], _notes(rng, 2, 6))
    n = rng.randint(5, 20)
    hit = rng.randrange(n)
    for i in range(n):
        note = ""
        if i == hit:
            note = f"Bu madde {rng.choice(SECRET_KEYWORDS)} olarak işaretlendi"
            doc.keyword_count += 1
        doc.rows.append({"gorev": rng.choice(("Analiz", "Geliştirme", "Test", "Yayın")),
                         "sorumlu": fake.name(), "aciklama": note, "bitis": make_date(fake)})
    return doc


def t_k04_etkinlik(fake, rng):
    doc = GeneratedDocument("Etkinlik katılım listesi", [], _notes(rng, 2, 6))
    n = rng.randint(5, 20)
    hits = set(rng.sample(range(n), k=rng.randint(1, 2)))
    for i in range(n):
        note = ""
        if i in hits:
            note = f"Ulaşım için {make_phone(rng)} aranacak"
            doc.phone_count += 1
        doc.rows.append({"katilimci": fake.name(), "sehir": fake.city(), "not": note,
                         "tarih": make_date(fake)})
    return doc


Template = Callable[[Faker, random.Random], GeneratedDocument]

TEMPLATES: dict[str, list[tuple[str, Template]]] = {
    "normal": [("T01", t_n01_stok), ("T02", t_n02_toplanti), ("T03", t_n03_etkinlik),
               ("T04", t_n04_gorev)],
    "tek_tur": [("T05", t_s01_eposta), ("T06", t_s02_telefon), ("T07", t_s03_kart),
                ("T08", t_s04_gizli)],
    "coklu_tur": [("T09", t_m01_iletisim), ("T10", t_m02_odeme_iletisim), ("T11", t_m03_personel),
                  ("T12", t_m04_tam_kayit)],
    "benzer": [("T13", t_b01_siparis), ("T14", t_b02_fatura), ("T15", t_b03_kelime),
               ("T16", t_b04_teknik)],
    "karisik": [("T17", t_k01_destek), ("T18", t_k02_iade), ("T19", t_k03_proje),
                ("T20", t_k04_etkinlik)],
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
# Senaryo dağılımı
# --------------------------------------------------------------------------

def scenario_plan(count: int) -> list[str]:
    """Senaryo listesini SAFE/SENSITIVE yarı yarıya olacak şekilde hazırlar.

    SAFE yarısı normal ve benzer arasında, SENSITIVE yarısı tek_tur,
    coklu_tur ve karisik arasında eşit bölünür.
    """
    def split(total: int, names: list[str]) -> list[str]:
        base, extra = divmod(total, len(names))
        return [n for i, n in enumerate(names) for _ in range(base + (1 if i < extra else 0))]

    safe = count // 2
    return split(safe, ["normal", "benzer"]) + split(count - safe, ["tek_tur", "coklu_tur", "karisik"])


# --------------------------------------------------------------------------
# Bozuk örnek dosyalar
# --------------------------------------------------------------------------

CORRUPT_SAMPLES: dict[str, bytes] = {
    # kapanmayan süslü parantez
    "bozuk_json.json": '{"baslik": "Rapor", "kayitlar": [{"ad": "Ali"}]'.encode("utf-8"),
    # fazladan virgül
    "fazla_virgul.json": b'{"ad": "Ali", "sehir": "Ankara",}',
    # UTF-8 ya da cp1254 olarak çözülemeyen baytlar
    "bozuk_kodlama.txt": b"Rapor \x81\x8d\x8e\x8f\x90 sonu",
    # uzantısı .txt ama içerik PNG resmi
    "uzanti_uyumsuz.txt": b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
    # uzantısı .csv ama içerik JSON
    "json_icerikli.csv": b'{"ad": "Ali", "sehir": "Ankara"}',
    # satırlarda farklı sütun sayısı
    "sutun_hatali.csv": "ad,sehir,tarih\nAli,Ankara\n".encode("utf-8"),
    # boş dosya
    "bos.txt": b"",
}


def write_corrupt_samples(directory: Path = DEFAULT_CORRUPT_DIR) -> list[Path]:
    """Okuyucunun kontrollü reddetmesi gereken bozuk örnek dosyaları yazar."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, data in CORRUPT_SAMPLES.items():
        path = directory / name
        path.write_bytes(data)
        paths.append(path)
    return paths


# --------------------------------------------------------------------------
# Ana akış
# --------------------------------------------------------------------------

def generate_dataset(
    count: int = 650,
    seed: int = 42,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    labels_path: Path = DEFAULT_LABELS_PATH,
) -> list[dict[str, str | int]]:
    """count adet doküman üretir, diske yazar ve etiket satırlarını döndürür."""
    if count < 5:
        raise ValueError("count en az 5 olmalı (her senaryodan en az bir doküman)")

    output_dir = Path(output_dir)
    labels_path = Path(labels_path)
    if output_dir.exists() and not output_dir.is_dir():
        raise NotADirectoryError(f"{output_dir} bir klasör değil, dosya. Silip tekrar çalıştırın.")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Önceki üretimden kalan dosyaları temizle (yalnızca bizim uzantılarımız).
    for old in output_dir.iterdir():
        if old.is_file() and old.suffix.lstrip(".") in FILE_TYPES:
            old.unlink()

    Faker.seed(seed)
    fake = Faker("tr_TR")
    fake.seed_instance(seed)
    rng = random.Random(seed)

    plan = scenario_plan(count)
    rng.shuffle(plan)

    labels: list[dict[str, str | int]] = []
    for index, scenario in enumerate(plan):
        template_id, build = rng.choice(TEMPLATES[scenario])
        file_type = FILE_TYPES[index % len(FILE_TYPES)]
        doc = build(fake, rng)

        filename = f"dokuman_{index:04d}.{file_type}"
        # newline="\n": Windows'ta da \r\n yazılmasın; dosyalar her sistemde aynı olsun.
        (output_dir / filename).write_text(render(doc, file_type), encoding="utf-8", newline="\n")

        labels.append({
            "filename": filename,
            "label": SCENARIO_LABELS[scenario],
            "template_id": template_id,
            "scenario_type": scenario,
            "file_type": file_type,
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
    corrupt = write_corrupt_samples()
    sensitive = sum(1 for row in labels if row["label"] == SENSITIVE)
    print(f"{len(labels)} doküman üretildi: {sensitive} SENSITIVE, {len(labels) - sensitive} SAFE")
    print(f"Dokümanlar:      {DEFAULT_OUTPUT_DIR}")
    print(f"Etiketler:       {DEFAULT_LABELS_PATH}")
    print(f"Bozuk örnekler:  {DEFAULT_CORRUPT_DIR} ({len(corrupt)} dosya)")


if __name__ == "__main__":
    main()