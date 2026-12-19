import csv
import json
import random
from collections import Counter
from pathlib import Path

import pytest

from src.generator import (
    CORRUPT_SAMPLES,
    FALSE_POSITIVE_TEMPLATES,
    FILE_TYPES,
    LABEL_COLUMNS,
    SCENARIO_LABELS,
    TEMPLATES,
    generate_dataset,
    luhn_check_digit,
    make_card_number,
    make_invalid_card_like,
    passes_luhn,
    scenario_plan,
    write_corrupt_samples,
)
from src.models import Document
from src.rules import scan_document

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUIRED_COLUMNS = ["filename", "label", "template_id", "scenario_type"]


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp("data")
    docs_dir = root / "documents"
    labels_path = root / "labels.csv"
    labels = generate_dataset(count=300, seed=1, output_dir=docs_dir, labels_path=labels_path)
    return docs_dir, labels_path, labels


def _scan(docs_dir, row):
    text = (docs_dir / row["filename"]).read_text(encoding="utf-8")
    doc = Document(row["filename"], row["file_type"], text, len(text.encode("utf-8")))
    return {f.finding_type: f.finding_count for f in scan_document(doc)}


def test_dosya_sayisi_ve_zorunlu_sutunlar(dataset):
    docs_dir, labels_path, labels = dataset
    assert len(labels) == 300
    assert len(list(docs_dir.iterdir())) == 300

    with labels_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 300
    assert list(rows[0].keys()) == LABEL_COLUMNS
    assert LABEL_COLUMNS[:4] == REQUIRED_COLUMNS


def test_bes_senaryo_ve_etiket_dengesi(dataset):
    _, _, labels = dataset
    assert {r["scenario_type"] for r in labels} == set(SCENARIO_LABELS)
    assert Counter(r["label"] for r in labels) == {"SAFE": 150, "SENSITIVE": 150}


def test_etiket_senaryodan_gelir(dataset):
    _, _, labels = dataset
    for row in labels:
        assert row["label"] == SCENARIO_LABELS[row["scenario_type"]]


def test_template_id_tek_senaryoya_ait(dataset):
    _, _, labels = dataset
    owner = {}
    for row in labels:
        assert owner.setdefault(row["template_id"], row["scenario_type"]) == row["scenario_type"]
    per_scenario = Counter(owner.values())
    assert all(n >= 2 for n in per_scenario.values())


def test_dosya_turleri_dengeli(dataset):
    _, _, labels = dataset
    assert Counter(r["file_type"] for r in labels) == {t: 100 for t in FILE_TYPES}


def test_json_dosyalari_gecerli(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        if row["file_type"] == "json":
            json.loads((docs_dir / row["filename"]).read_text(encoding="utf-8"))


def test_kurallar_uretilen_sayimlarla_ayni(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        found = _scan(docs_dir, row)
        assert found.get("EMAIL", 0) == row["email_count"], row["filename"]
        assert found.get("PHONE", 0) == row["phone_count"], row["filename"]
        assert found.get("CARD_LIKE", 0) == row["card_count"], row["filename"]
        assert found.get("SECRET_KEYWORD", 0) == row["keyword_count"], row["filename"]


def test_safe_dokumanlarda_bulgu_yok(dataset):
    docs_dir, _, labels = dataset
    for row in labels:
        if row["label"] == "SAFE" and not row["false_positive"]:
            assert _scan(docs_dir, row) == {}, row["filename"]


def test_yanlis_pozitif_dokumanlar_kurallarca_yakalanir(dataset):
    docs_dir, _, labels = dataset
    fp = [r for r in labels if r["false_positive"]]
    assert fp, "veri setinde yanlış pozitif doküman yok"
    for row in fp:
        assert row["label"] == "SAFE"
        assert row["scenario_type"] == "benzer"
        assert row["template_id"] in FALSE_POSITIVE_TEMPLATES
        assert _scan(docs_dir, row) != {}, row["filename"]


def test_senaryo_icerikleri_tanima_uyar(dataset):
    _, _, labels = dataset
    for row in labels:
        types = sum(row[k] > 0 for k in ("email_count", "phone_count", "card_count", "keyword_count"))
        if row["false_positive"]:
            assert types >= 1, row["filename"]
        elif row["scenario_type"] in ("normal", "benzer"):
            assert types == 0, row["filename"]
        elif row["scenario_type"] == "tek_tur":
            assert types == 1, row["filename"]
        elif row["scenario_type"] == "coklu_tur":
            assert types >= 2, row["filename"]
        else:
            assert types >= 1, row["filename"]


def test_ayni_seed_ayni_veri(tmp_path):
    a = generate_dataset(20, seed=5, output_dir=tmp_path / "a", labels_path=tmp_path / "a.csv")
    b = generate_dataset(20, seed=5, output_dir=tmp_path / "b", labels_path=tmp_path / "b.csv")
    assert a == b
    for row in a:
        assert (tmp_path / "a" / row["filename"]).read_text(encoding="utf-8") == \
               (tmp_path / "b" / row["filename"]).read_text(encoding="utf-8")


@pytest.mark.parametrize("count", [5, 7, 600, 651])
def test_senaryo_plani_yari_yariya(count):
    plan = scenario_plan(count)
    assert len(plan) == count
    safe = sum(SCENARIO_LABELS[s] == "SAFE" for s in plan)
    assert safe == count // 2
    assert set(plan) == set(SCENARIO_LABELS)


def test_luhn_yardimcilari():
    assert passes_luhn("4111111111111111")
    assert luhn_check_digit("411111111111111") == 1
    rng = random.Random(0)
    for _ in range(200):
        digits = make_card_number(rng).replace(" ", "").replace("-", "")
        assert len(digits) == 16 and passes_luhn(digits)
        assert not passes_luhn(make_invalid_card_like(rng))


def test_bozuk_ornekler_yazilir(tmp_path):
    paths = write_corrupt_samples(tmp_path)
    assert sorted(p.name for p in paths) == sorted(CORRUPT_SAMPLES)


def test_cikti_yolu_dosya_ise_hata(tmp_path):
    bad = tmp_path / "documents"
    bad.write_text("")
    with pytest.raises(NotADirectoryError):
        generate_dataset(5, output_dir=bad, labels_path=tmp_path / "l.csv")


def test_sablon_sayisi():
    assert sum(len(v) for v in TEMPLATES.values()) == 23


@pytest.mark.skipif(
    not (DATA_DIR / "labels.csv").exists(),
    reason="data/labels.csv yok; önce python -m src.generator çalıştırın",
)
def test_repodaki_veri_seti_600_ustu_ve_bes_senaryo():
    with (DATA_DIR / "labels.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) > 600
    assert {r["scenario_type"] for r in rows} == set(SCENARIO_LABELS)
    for row in rows:
        assert (DATA_DIR / "documents" / row["filename"]).is_file(), row["filename"]