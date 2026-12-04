import csv
import json

import pytest

from src.generator import (
    FILE_TYPES,
    LABEL_COLUMNS,
    SCENARIOS,
    generate_dataset,
    luhn_check_digit,
    make_card_number,
    make_invalid_card_like,
    passes_luhn,
)
from src.models import Document
from src.rules import scan_document

import random


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp("data")
    docs_dir = root / "documents"
    labels_path = root / "labels.csv"
    labels = generate_dataset(count=150, seed=1, output_dir=docs_dir, labels_path=labels_path)
    return docs_dir, labels_path, labels


def _counts(findings):
    return {f.finding_type: f.finding_count for f in findings}


def test_dosya_sayisi_ve_labels_csv(dataset):
    docs_dir, labels_path, labels = dataset
    assert len(labels) == 150
    assert len(list(docs_dir.iterdir())) == 150

    with labels_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 150
    assert list(rows[0].keys()) == LABEL_COLUMNS


def test_senaryo_ve_tur_dagilimi_dengeli(dataset):
    _, _, labels = dataset
    for scenario in SCENARIOS:
        assert sum(r["scenario"] == scenario for r in labels) == 30
    for file_type in FILE_TYPES:
        assert sum(r["file_type"] == file_type for r in labels) == 50


def test_etiketler_safe_veya_sensitive(dataset):
    _, _, labels = dataset
    assert {r["label"] for r in labels} == {"Safe", "Sensitive"}


def test_json_dosyalari_gecerli(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        if row["file_type"] == "json":
            json.loads((docs_dir / row["filename"]).read_text(encoding="utf-8"))


def test_kurallar_uretilen_sayimlarla_ayni(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        text = (docs_dir / row["filename"]).read_text(encoding="utf-8")
        doc = Document(row["filename"], row["file_type"], text, len(text.encode("utf-8")))
        found = _counts(scan_document(doc))
        assert found.get("EMAIL", 0) == row["email_count"], row["filename"]
        assert found.get("PHONE", 0) == row["phone_count"], row["filename"]
        assert found.get("CARD_LIKE", 0) == row["card_count"], row["filename"]
        assert found.get("SECRET_KEYWORD", 0) == row["keyword_count"], row["filename"]


def test_safe_dokumanlarda_bulgu_yok(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        if row["label"] == "Safe":
            text = (docs_dir / row["filename"]).read_text(encoding="utf-8")
            doc = Document(row["filename"], row["file_type"], text, len(text))
            assert scan_document(doc) == [], row["filename"]


def test_ayni_seed_ayni_veri(tmp_path):
    a = generate_dataset(20, seed=5, output_dir=tmp_path / "a", labels_path=tmp_path / "a.csv")
    b = generate_dataset(20, seed=5, output_dir=tmp_path / "b", labels_path=tmp_path / "b.csv")
    assert a == b
    for row in a:
        assert (tmp_path / "a" / row["filename"]).read_text(encoding="utf-8") == \
               (tmp_path / "b" / row["filename"]).read_text(encoding="utf-8")


def test_luhn_yardimcilari():
    assert passes_luhn("4111111111111111")
    assert luhn_check_digit("411111111111111") == 1
    rng = random.Random(0)
    for _ in range(200):
        digits = make_card_number(rng).replace(" ", "").replace("-", "")
        assert len(digits) == 16 and passes_luhn(digits)
        assert not passes_luhn(make_invalid_card_like(rng))


def test_cikti_yolu_dosya_ise_hata(tmp_path):
    bad = tmp_path / "documents"
    bad.write_text("")
    with pytest.raises(NotADirectoryError):
        generate_dataset(5, output_dir=bad, labels_path=tmp_path / "l.csv")