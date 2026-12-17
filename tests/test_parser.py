import csv
from pathlib import Path

import pytest

from src.models import Document
from src.generator import CORRUPT_SAMPLES, write_corrupt_samples
from src.parser import (
    ContentMismatchError,
    EmptyFileError,
    FileEncodingError,
    InvalidCsvError,
    InvalidJsonError,
    ParseError,
    UnsupportedFileTypeError,
    parse_bytes,
    parse_directory,
    parse_file,
)
from src.rules import scan_document
from src.scoring import assess_document

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
UPLOAD_PREFIX = "yuklenen_"


def test_txt_okunur(tmp_path):
    path = tmp_path / "not.txt"
    path.write_text("Merhaba dünya\nİkinci satır", encoding="utf-8")
    doc = parse_file(path)
    assert isinstance(doc, Document)
    assert doc.filename == "not.txt"
    assert doc.file_type == "txt"
    assert doc.text == "Merhaba dünya\nİkinci satır"
    assert doc.size == path.stat().st_size


def test_windows_satir_sonlari():
    assert parse_bytes("a.txt", b"bir\r\niki\rkuc").text == "bir\niki\nkuc"
    assert parse_bytes("a.csv", b"x,y\r\n1,2\r\n").text == "x | y\nx: 1 | y: 2"


def test_buyuk_harf_uzanti():
    assert parse_bytes("RAPOR.TXT", b"abc").file_type == "txt"


def test_bom_temizlenir():
    doc = parse_bytes("a.txt", "﻿Merhaba".encode("utf-8"))
    assert doc.text == "Merhaba"


def test_windows_turkce_kodlama():
    doc = parse_bytes("a.txt", "Şirket içi yazışma".encode("cp1254"))
    assert doc.text == "Şirket içi yazışma"


def test_csv_metne_cevrilir():
    data = 'ad,eposta,not\nAyşe,ayse@posta.com.tr,"virgül, içeren not"\n'.encode("utf-8")
    doc = parse_bytes("liste.csv", data)
    assert doc.file_type == "csv"
    assert "ad: Ayşe" in doc.text
    assert "eposta: ayse@posta.com.tr" in doc.text
    assert "not: virgül, içeren not" in doc.text


def test_csv_bos_satirlar_atlanir():
    doc = parse_bytes("a.csv", b"x,y\n\n1,2\n\n")
    assert doc.text == "x | y\nx: 1 | y: 2"


def test_json_duzlestirilir():
    data = '{"baslik": "Rapor", "kayitlar": [{"ad": "Ali", "aktif": true}], "bos": null}'
    doc = parse_bytes("a.json", data.encode("utf-8"))
    assert doc.text.splitlines() == ["baslik: Rapor", "kayitlar[0].ad: Ali", "kayitlar[0].aktif: true"]


def test_json_liste_kok():
    doc = parse_bytes("a.json", b'["a", 5]')
    assert doc.text.splitlines() == ["[0]: a", "[1]: 5"]


@pytest.mark.parametrize(
    "filename, data, error, code",
    [
        ("a.pdf", b"%PDF-1.4", UnsupportedFileTypeError, "UNSUPPORTED_TYPE"),
        ("uzantisiz", b"metin", UnsupportedFileTypeError, "UNSUPPORTED_TYPE"),
        ("bos.txt", b"", EmptyFileError, "EMPTY_FILE"),
        ("bosluk.txt", b"   \n\t ", EmptyFileError, "EMPTY_FILE"),
        ("ikili.txt", b"abc\x00\x01\x02", FileEncodingError, "ENCODING_ERROR"),
        ("bozuk.txt", b"\x81\x8d\x8e\x8f", FileEncodingError, "ENCODING_ERROR"),
        ("eksik.json", b'{"ad": "Ali"', InvalidJsonError, "INVALID_JSON"),
        ("virgul.json", b'{"ad": "Ali",}', InvalidJsonError, "INVALID_JSON"),
        ("sutun.csv", b"a,b,c\n1,2\n", InvalidCsvError, "INVALID_CSV"),
        ("tirnak.csv", b'a,b\n"acik tirnak,2\n', InvalidCsvError, "INVALID_CSV"),
        ("baslik.csv", b"a,,c\n1,2,3\n", InvalidCsvError, "INVALID_CSV"),
        ("resim.txt", b"\x89PNG\r\n\x1a\n\x00\x00", ContentMismatchError, "CONTENT_MISMATCH"),
        ("belge.json", b"%PDF-1.7 ...", ContentMismatchError, "CONTENT_MISMATCH"),
        ("tablo.csv", b"PK\x03\x04abc", ContentMismatchError, "CONTENT_MISMATCH"),
        ("veri.csv", b'{"ad": "Ali"}', ContentMismatchError, "CONTENT_MISMATCH"),
        ("liste.csv", b'[1, 2, 3]', ContentMismatchError, "CONTENT_MISMATCH"),
    ],
)
def test_bozuk_dosyalar(filename, data, error, code):
    with pytest.raises(error) as info:
        parse_bytes(filename, data)
    assert info.value.code == code
    assert info.value.filename == filename
    assert info.value.reason


def test_tum_hatalar_parseerror():
    for cls in (UnsupportedFileTypeError, EmptyFileError, FileEncodingError,
                InvalidCsvError, InvalidJsonError, ContentMismatchError):
        assert issubclass(cls, ParseError)


def test_olmayan_dosya(tmp_path):
    with pytest.raises(ParseError):
        parse_file(tmp_path / "yok.txt")


def test_hata_mesaji_hassas_veri_icermez():
    with pytest.raises(InvalidJsonError) as info:
        parse_bytes("a.json", b'{"kart": "4111111111111111"')
    assert "4111111111111111" not in str(info.value)


def test_klasor_bozuk_dosyada_durmaz(tmp_path):
    (tmp_path / "iyi.txt").write_text("merhaba", encoding="utf-8")
    (tmp_path / "iyi.json").write_text('{"a": 1}', encoding="utf-8")
    (tmp_path / "bozuk.json").write_text('{"a": ', encoding="utf-8")
    (tmp_path / "resim.png").write_bytes(b"\x89PNG")
    (tmp_path / ".gitkeep").write_text("")

    docs, errors = parse_directory(tmp_path)
    assert sorted(d.filename for d in docs) == ["iyi.json", "iyi.txt"]
    assert sorted(e.code for e in errors) == ["INVALID_JSON", "UNSUPPORTED_TYPE"]


def test_bozuk_ornek_dosyalarin_hepsi_reddedilir(tmp_path):
    write_corrupt_samples(tmp_path)
    docs, errors = parse_directory(tmp_path)
    assert docs == []
    assert sorted(e.filename for e in errors) == sorted(CORRUPT_SAMPLES)
    codes = {e.filename: e.code for e in errors}
    assert codes["bozuk_json.json"] == "INVALID_JSON"
    assert codes["bozuk_kodlama.txt"] == "ENCODING_ERROR"
    assert codes["uzanti_uyumsuz.txt"] == "CONTENT_MISMATCH"
    assert codes["json_icerikli.csv"] == "CONTENT_MISMATCH"


@pytest.mark.parametrize("filename, data", [
    ("toplanti.txt", "Toplantı notları\n\nkonu: Bütçe | karar: Onaylandı | tarih: 2026-03-14\n"),
    ("stok.csv", "urun,stok,fiyat,tarih\nKalem Seti,120,45.50,2026-05-01\n"),
    ("etkinlik.json", '{"baslik": "Etkinlik", "kayitlar": [{"sehir": "Ankara", "kontenjan": 40}]}'),
])
def test_normal_dokuman_uctan_uca(tmp_path, filename, data):
    """Hassas veri içermeyen doküman: okunur -> bulgu yok -> skor 0, LOW, ALLOW."""
    path = tmp_path / filename
    path.write_text(data, encoding="utf-8")
    doc = parse_file(path)
    assert doc.text
    assert scan_document(doc) == []

    result = assess_document(doc)
    assert result.findings == []
    assert result.risk_score == 0
    assert result.risk_level == "LOW"
    assert result.decision == "ALLOW"


@pytest.mark.skipif(
    not (DATA_DIR / "labels.csv").exists(),
    reason="data/labels.csv yok; önce python -m src.generator çalıştırın",
)
def test_uretilen_dokumanlar_okunur_ve_kurallarla_uyusur():
    with (DATA_DIR / "labels.csv").open(encoding="utf-8") as f:
        labels = list(csv.DictReader(f))

    docs, errors = parse_directory(DATA_DIR / "documents")
    docs = [d for d in docs if not d.filename.startswith(UPLOAD_PREFIX)]
    errors = [e for e in errors if not e.filename.startswith(UPLOAD_PREFIX)]
    assert errors == []
    assert len(docs) == len(labels)

    by_name = {d.filename: d for d in docs}
    for row in labels:
        found = {f.finding_type: f.finding_count for f in scan_document(by_name[row["filename"]])}
        assert found.get("EMAIL", 0) == int(row["email_count"]), row["filename"]
        assert found.get("PHONE", 0) == int(row["phone_count"]), row["filename"]
        assert found.get("CARD_LIKE", 0) == int(row["card_count"]), row["filename"]
        assert found.get("SECRET_KEYWORD", 0) == int(row["keyword_count"]), row["filename"]