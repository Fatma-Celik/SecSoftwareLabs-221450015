"""Is Paketi 10: Random Forest egitimi ve veri sizintisi kontrolleri."""

import csv
import json
from pathlib import Path

import pytest

from src.features import FEATURE_NAMES
from src.ml_model import (
    LABELS,
    load_labeled_documents,
    load_model,
    predict_document,
    save_training_result,
    split_by_template,
    train_and_evaluate,
)
from src.models import Document

ROOT = Path(__file__).resolve().parents[1]
LABELS_PATH = ROOT / "data" / "labels.csv"
DOCUMENTS_DIR = ROOT / "data" / "documents"


@pytest.fixture(scope="module")
def trained():
    return train_and_evaluate(LABELS_PATH, DOCUMENTS_DIR, n_estimators=40)


def make_labels(tmp_path, rows, header=("filename", "label", "template_id", "scenario_type")):
    path = tmp_path / "labels.csv"
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def test_etiketler_dosya_adlariyla_eslesiyor():
    documents, labels, groups = load_labeled_documents(LABELS_PATH, DOCUMENTS_DIR)
    assert len(documents) == len(labels) == len(groups) == 650
    assert len({d.filename for d in documents}) == 650
    assert set(labels) == set(LABELS)
    assert len(set(groups)) >= 2  # Yeni veri sablonlari eklenebilir.
    assert labels.count("SAFE") == labels.count("SENSITIVE") == 325


def test_sablon_bazli_ayrim_sizma_yapmiyor(trained):
    assert not set(trained.train_template_ids) & set(trained.test_template_ids)
    assert trained.train_size + trained.test_size == 650
    assert trained.train_size > trained.test_size > 0


def test_test_verisinde_iki_sinif_da_var(trained):
    assert set(trained.test_labels) == set(LABELS)
    assert set(trained.test_predictions) <= set(LABELS)
    assert len(trained.test_filenames) == len(trained.test_labels) == trained.test_size


def test_metrikler_beklenen_aralikta(trained):
    assert set(trained.metrics) == {"accuracy", "precision", "recall", "f1"}
    assert all(0 <= metric <= 1 for metric in trained.metrics.values())
    assert len(trained.confusion_matrix) == 2
    assert all(len(row) == 2 for row in trained.confusion_matrix)
    assert sum(map(sum, trained.confusion_matrix)) == trained.test_size


def test_egitimde_sutun_sizmasi_yok(trained):
    assert tuple(trained.model.feature_names_in_) == FEATURE_NAMES
    assert not any(name in FEATURE_NAMES for name in ("filename", "label", "template_id", "scenario_type"))


def test_yeni_belge_tahmin_uretir(trained):
    text = "Bu dokuman CONFIDENTIAL bilgileri icerir."
    doc = Document("ornek.txt", "txt", text, len(text.encode("utf-8")))
    assert predict_document(trained.model, doc) in LABELS


def test_kaydet_yukle_tahmin_degisiklik_yok(tmp_path, trained):
    model_path = tmp_path / "output" / "model.joblib"
    report_path = tmp_path / "output" / "metrics.json"
    save_training_result(trained, model_path, report_path)
    assert model_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["positive_label"] == "SENSITIVE"
    assert report["train_size"] + report["test_size"] == 650
    assert report["metrics"] == trained.metrics
    assert not set(report["train_template_ids"]) & set(report["test_template_ids"])
    text = "Normal toplantı notları"
    doc = Document("test.txt", "txt", text, len(text.encode("utf-8")))
    assert predict_document(load_model(model_path), doc) == predict_document(trained.model, doc)


def test_aynim_seed_ayni_ayrim():
    labels = ["SAFE", "SAFE", "SAFE", "SENSITIVE", "SENSITIVE", "SENSITIVE", "SAFE", "SENSITIVE"]
    groups = ["A", "B", "C", "D", "E", "F", "G", "H"]
    one = split_by_template(labels, groups, test_size=0.5, random_state=9)
    two = split_by_template(labels, groups, test_size=0.5, random_state=9)
    assert one == two
    train, test = one
    assert set(groups[i] for i in train).isdisjoint(groups[i] for i in test)


def test_eksik_sutun_uyarisi(tmp_path):
    labels_path = make_labels(tmp_path, [], header=("filename", "label"))
    with pytest.raises(ValueError, match="Eksik"):
        load_labeled_documents(labels_path, tmp_path)


def test_tekrar_eden_dosya_adi_reddedilir(tmp_path):
    labels_path = make_labels(tmp_path, [
        ("a.txt", "SAFE", "T01", "normal"),
        ("a.txt", "SENSITIVE", "T02", "tek_tur"),
    ])
    with pytest.raises(ValueError, match="tekrarlanan"):
        load_labeled_documents(labels_path, tmp_path)


def test_gecersiz_etiket_reddedilir(tmp_path):
    labels_path = make_labels(tmp_path, [("a.txt", "UNKNOWN", "T01", "normal")])
    with pytest.raises(ValueError, match="Gecersiz belge etiketi"):
        load_labeled_documents(labels_path, tmp_path)


def test_dosya_yolu_ile_klasor_disina_cikamaz(tmp_path):
    labels_path = make_labels(tmp_path, [("../outside.txt", "SAFE", "T01", "normal")])
    with pytest.raises(ValueError, match="Gecersiz dosya adi"):
        load_labeled_documents(labels_path, tmp_path)


def test_eksik_dosya_hatasi(tmp_path):
    labels_path = make_labels(tmp_path, [("not_found.txt", "SAFE", "T01", "normal")])
    with pytest.raises(FileNotFoundError, match="not_found.txt"):
        load_labeled_documents(labels_path, tmp_path)


def test_bos_template_id_reddedilir(tmp_path):
    labels_path = make_labels(tmp_path, [("a.txt", "SAFE", "", "normal")])
    with pytest.raises(ValueError, match="template_id"):
        load_labeled_documents(labels_path, tmp_path)


@pytest.mark.parametrize("ratio", [0.0, 1.0, -0.3, 1.5])
def test_gecersiz_test_orani(ratio):
    with pytest.raises(ValueError, match="test_size"):
        split_by_template(["SAFE", "SENSITIVE", "SAFE", "SENSITIVE"], ["A", "B", "C", "D"], test_size=ratio)


def test_yetersiz_sablon_sayisi():
    with pytest.raises(ValueError, match="iki farkli"):
        split_by_template(["SAFE", "SENSITIVE", "SAFE", "SENSITIVE"], ["A"] * 4)


def test_tek_sinif_olamaz():
    with pytest.raises(ValueError, match="hem SAFE hem SENSITIVE"):
        split_by_template(["SAFE"] * 4, ["A", "B", "C", "D"])


def test_egitim_agac_sayisi_dogrulamasi():
    with pytest.raises(ValueError, match="n_estimators"):
        train_and_evaluate(LABELS_PATH, DOCUMENTS_DIR, n_estimators=0)


def test_yalniz_bir_sinif_gelen_test_kumesi_uyarilir():
    labels = ["SAFE"] * 6 + ["SENSITIVE"] * 2
    groups = ["A"] * 6 + ["B"] * 2
    with pytest.raises(ValueError, match="iki sinif da bulunmuyor"):
        split_by_template(labels, groups, test_size=0.5, random_state=42)


def test_default_model_yolu_models_klasorunde():
    from src.ml_model import DEFAULT_MODEL_PATH, PROJECT_ROOT

    assert DEFAULT_MODEL_PATH == PROJECT_ROOT / "models" / "dlp_random_forest.joblib"
    assert DEFAULT_MODEL_PATH.is_file()


def test_repodaki_model_api_tarafindan_yuklenebilir():
    from src.ml_model import load_model

    text = "Toplantı notları. İletişim: ali@ornek.com"
    document = Document("ornek.txt", "txt", text, len(text.encode("utf-8")))
    model = load_model()
    assert predict_document(model, document) == "SENSITIVE"
